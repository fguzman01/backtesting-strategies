"""SCALP_1H: la señal de tendencia de btc-signal-web sobre velas de 1 hora (puerto, paso 1/3 de #179).

Port de `evaluateScalp5m` (`src/lib/strategy/scalp5mEngine.ts`, rama `dev`, commit d270de3) corriendo
sobre velas de 1h, con el contexto que le arma `runner.ts` por cierres de vela. La copia de referencia
está en `tests/referencia/btc_signal_web_scalp_1h/` y su transcripción ejecutable en
`tests/referencia/scalp_1h_ref.py` (el test compara vela a vela).

Reglas (todas con datos hasta el cierre de la vela `t`; la operación se abre en `t+1`):

- Ventana: las últimas 300 velas de 1h (EMA, RSI y ADX dependen de dónde arranca la serie, y el bot
  recibe 300). Las primeras 299 velas no dan señal.
- Gate de 4h: LARGO si el cierre de la última vela de 4h CERRADA antes de la vela `t` está sobre su
  EMA200 y su ADX14 ≥ 15; CORTO si está debajo. Las velas de 4h se arman con las de 1h (bloques UTC
  completos), así que `df` tiene que traer ≥ ~34 días de historia para que la EMA200 de 4h exista.
- Régimen semanal (precio contra EMA20/EMA50 semanales, con la semana en formación): alineado +8,
  contrario −8. Ver el aviso sobre `detectRegimeWeekly` en `tests/referencia/scalp_1h_ref.py`.
- LARGO: cierre > EMA20 > EMA50, RSI14 ∈ [35, 65]. CORTO: cierre < EMA20 < EMA50, RSI14 ∈ [35, 65] y
  sin rebote > 0.8% en las últimas 3 velas. Entrada = swing (40 velas) roto, stop = el swing opuesto,
  con riesgo entre 0.50% y 1.50% del precio de entrada.
- Puntaje base 60, +10 ADX 4h ≥ 25, +5 RSI óptimo (35–40 largo, 60–65 corto), +5 ADX14 de la serie
  principal subiendo, +10 si la vela ya cruzó el nivel con volumen ≥ 1.2× el promedio de las 20
  anteriores; tope 85. Una señal que todavía espera el cruce suma +10 al abrir (replay.ts) y tiene que
  llegar a `min_puntaje` (70).

Gestión de la posición del bot, para armar la `Config` del motor: TP1 a 1.5 R con cierre del 100%
(`tp1_r=1.5, tp1_cierre=1.0`) y timeout de 480 min = 8 velas (`timeout_velas=8`). Este paso NO modela
la entrada al cruce del nivel (es el paso 2/3): la operación entra en la apertura de `t+1` como en
las demás estrategias, y `riesgo` es la distancia entrada→stop de la señal.

Parámetros apagados por defecto:
- `lados`: "ambos" (o "corto" / "largo").
- `regimen_btc`: False. Con True sólo hay señales cuando el retorno de BTC a 30 días (cierre diario
  anterior contra el de 30 días antes, ≤ −10%) es bajista; exige `btc_1h`, una Serie de cierres de
  BTCUSDT de 1h. Es la regla de la idea 44; este paso sólo la deja disponible.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

VENTANA = 300
MIN_PUNTAJE = 70
TP1_R = 1.5
TIMEOUT_VELAS = 8  # 480 min en velas de 1h
BONO_AL_DISPARO = 10
UMBRAL_REGIMEN_BTC = -0.10
_LOTE = 3000


def _ema_serie(valores: np.ndarray, n: int) -> np.ndarray:
    """EMA con semilla SMA en la vela n−1 (la de `indicators/math.ts`); NaN antes."""
    out = np.full(len(valores), np.nan)
    if len(valores) < n:
        return out
    k = 2 / (n + 1)
    prev = 0.0
    for v in valores[:n]:
        prev += v
    prev /= n
    out[n - 1] = prev
    for i in range(n, len(valores)):
        prev = valores[i] * k + prev * (1 - k)
        out[i] = prev
    return out


def _adx_wilder(h: np.ndarray, bj: np.ndarray, c: np.ndarray, p: int = 14) -> np.ndarray:
    """ADX de Wilder sobre ventanas: arreglos de forma (m, n); devuelve (m, n) con NaN al principio."""
    m, n = c.shape
    out = np.full((m, n), np.nan)
    if n <= p:
        return out
    tr = np.maximum.reduce([h[:, 1:] - bj[:, 1:], np.abs(h[:, 1:] - c[:, :-1]), np.abs(bj[:, 1:] - c[:, :-1])])
    arriba = h[:, 1:] - h[:, :-1]
    abajo = bj[:, :-1] - bj[:, 1:]
    mas = np.where((arriba > abajo) & (arriba > 0), arriba, 0.0)
    menos = np.where((abajo > arriba) & (abajo > 0), abajo, 0.0)
    # Índices de tr/mas/menos van desplazados 1 respecto de la serie: k ↔ vela k+1.
    s_tr = np.zeros(m)
    s_m = np.zeros(m)
    s_n = np.zeros(m)
    for k in range(p):
        s_tr += tr[:, k]
        s_m += mas[:, k]
        s_n += menos[:, k]
    dx = np.full((m, n), np.nan)

    def _dx(a, b, d):
        with np.errstate(divide="ignore", invalid="ignore"):
            pdi = 100 * (b / a)
            mdi = 100 * (d / a)
            s = pdi + mdi
            r = 100 * (np.abs(pdi - mdi) / s)
        return np.where(a == 0, 0.0, np.where(s == 0, 0.0, r))

    dx[:, p] = _dx(s_tr, s_m, s_n)
    for i in range(p + 1, n):
        s_tr = s_tr - (s_tr / p) + tr[:, i - 1]
        s_m = s_m - (s_m / p) + mas[:, i - 1]
        s_n = s_n - (s_n / p) + menos[:, i - 1]
        dx[:, i] = _dx(s_tr, s_m, s_n)
    ini = 2 * p - 1
    if n <= ini:
        return out
    suma = np.zeros(m)
    for i in range(p, ini):
        suma += dx[:, i]
    out[:, ini] = suma / p
    for i in range(ini + 1, n):
        out[:, i] = (out[:, i - 1] * (p - 1) + dx[:, i]) / p
    return out


def _ema_ultima(c: np.ndarray, n: int) -> np.ndarray:
    """EMA(n) de la última columna de cada ventana (misma recursión que `_ema_serie`)."""
    k = 2 / (n + 1)
    prev = np.zeros(c.shape[0])
    for j in range(n):
        prev += c[:, j]
    prev /= n
    for i in range(n, c.shape[1]):
        prev = c[:, i] * k + prev * (1 - k)
    return prev


def _rsi_ultimo(c: np.ndarray, p: int = 14) -> np.ndarray:
    cambios = c[:, 1:] - c[:, :-1]
    g = np.where(cambios > 0, cambios, 0.0)
    q = np.where(cambios < 0, np.abs(cambios), 0.0)
    pg = np.zeros(c.shape[0])
    pq = np.zeros(c.shape[0])
    for j in range(p):
        pg += g[:, j]
        pq += q[:, j]
    pg /= p
    pq /= p
    for i in range(p, cambios.shape[1]):
        pg = (pg * (p - 1) + g[:, i]) / p
        pq = (pq * (p - 1) + q[:, i]) / p
    with np.errstate(divide="ignore", invalid="ignore"):
        rs = pg / pq
        r = 100 - (100 / (1 + rs))
    return np.where(pq == 0, 100.0, np.where(pg == 0, 0.0, r))


def _ultimo_swing(x: np.ndarray, alto: bool) -> np.ndarray:
    """Precio del último swing (1 vela a cada lado, estricto) en las últimas 40 velas; NaN si no hay."""
    r = x[:, -40:]
    centro = r[:, 1:-1]
    cond = (centro > r[:, :-2]) & (centro > r[:, 2:]) if alto else (centro < r[:, :-2]) & (centro < r[:, 2:])
    hay = cond.any(axis=1)
    pos = cond.shape[1] - 1 - np.argmax(cond[:, ::-1], axis=1)
    precio = centro[np.arange(len(r)), pos]
    return np.where(hay, precio, np.nan)


def _puntos(adx4, sube, alineado, contrario, rsi_optimo, disparada):
    """Puntaje del motor: base 60, régimen ±8, ADX 4h ≥ 25 +10, RSI óptimo +5, ADX subiendo +5, disparo +10."""
    s = 60 + np.where(alineado, 8, np.where(contrario, -8, 0))
    s = s + np.where(adx4 >= 25, 10, 0) + np.where(rsi_optimo, 5, 0) + np.where(sube, 5, 0)
    s = s + np.where(disparada, 10, 0)
    return np.clip(s, 40, 85)


def _contexto(df: pd.DataFrame) -> pd.DataFrame:
    """Por cada vela de 1h: ADX14 y EMA200 de la última vela de 4h cerrada ANTES de su bloque de 4h, su
    cierre, y el régimen semanal (+1 BULL, −1 BEAR, 0 NEUTRAL) con la semana en formación."""
    idx = df.index
    h4 = (
        df.assign(_b=idx.floor("4h"))
        .groupby("_b")
        .agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
             n=("close", "size"))
    )
    h4 = h4[h4["n"] == 4]
    cerr = h4["close"].to_numpy(float)
    adx4 = np.full(len(h4), np.nan)
    if len(h4):
        adx4 = _adx_wilder(h4["high"].to_numpy(float)[None, :], h4["low"].to_numpy(float)[None, :], cerr[None, :])[0]
    ema4 = _ema_serie(cerr, 200)
    # última vela de 4h con inicio < inicio del bloque de la vela t (el bloque en curso no cuenta)
    pos = h4.index.searchsorted(idx.floor("4h"), side="left") - 1
    ok = pos >= 0
    p = np.where(ok, pos, 0)
    ctx = pd.DataFrame(index=idx)
    ctx["adx4h"] = np.where(ok, adx4[p] if len(h4) else np.nan, np.nan)
    ctx["ema200_4h"] = np.where(ok, ema4[p] if len(h4) else np.nan, np.nan)
    ctx["cierre4h"] = np.where(ok, cerr[p] if len(h4) else np.nan, np.nan)

    lunes = pd.Timestamp("1970-01-05", tz="UTC")
    sem = (idx - lunes) // pd.Timedelta(days=7)
    cierre_sem = df["close"].groupby(sem).last()
    e20, e50 = _ema_serie(cierre_sem.to_numpy(float), 20), _ema_serie(cierre_sem.to_numpy(float), 50)
    ps = cierre_sem.index.searchsorted(np.asarray(sem), side="left") - 1
    oks = ps >= 0
    q = np.where(oks, ps, 0)
    a, b = np.where(oks, e20[q], np.nan), np.where(oks, e50[q], np.nan)
    precio = df["close"].to_numpy(float)
    k20, k50 = 2 / 21, 2 / 51
    s20, s50 = k20 * precio + (1 - k20) * a, k50 * precio + (1 - k50) * b
    bull = (precio > s20) & (s20 > s50)
    bear = (precio < s20) & (s20 < s50)
    ctx["regimen"] = np.where(bull, 1, np.where(bear, -1, 0))
    return ctx


def _regimen_btc_bajista(idx: pd.DatetimeIndex, btc_1h: pd.Series) -> np.ndarray:
    """True en las velas cuyo día abre con BTC a ≤ −10% en 30 días: cierre diario del día anterior contra el
    de 30 días antes de ése. Usa sólo días cerrados, así que no mira el futuro."""
    diario = btc_1h.groupby(btc_1h.index.floor("1D")).last()
    ret = diario.shift(1) / diario.shift(31) - 1
    dia = idx.floor("1D")
    return (ret.reindex(dia).to_numpy(float) <= UMBRAL_REGIMEN_BTC)


def senales(
    df: pd.DataFrame, min_puntaje: int = MIN_PUNTAJE, lados: str = "ambos",
    regimen_btc: bool = False, btc_1h: pd.Series | None = None,
) -> pd.DataFrame:
    if lados not in ("ambos", "largo", "corto"):
        raise ValueError("lados tiene que ser 'ambos', 'largo' o 'corto'")
    if regimen_btc and btc_1h is None:
        raise ValueError("regimen_btc=True necesita btc_1h (cierres de BTCUSDT en 1h)")
    n = len(df)
    ctx = _contexto(df)
    AP, H, BJ, C, V = (df[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    direccion = np.zeros(n, dtype=int)
    riesgo = np.full(n, np.nan)
    puntaje = np.zeros(n)
    disparada = np.zeros(n, dtype=int)
    nivel_entrada = np.full(n, np.nan)
    nivel_stop = np.full(n, np.nan)

    a4, e4, c4, reg = (ctx[k].to_numpy(float) for k in ("adx4h", "ema200_4h", "cierre4h", "regimen"))
    if n >= VENTANA:
        for ini in range(0, n - VENTANA + 1, _LOTE):
            fin = min(ini + _LOTE, n - VENTANA + 1)
            sl = slice(ini, fin)
            o, h, bj, c, v = (sliding_window_view(x, VENTANA)[sl] for x in (AP, H, BJ, C, V))
            filas = np.arange(ini + VENTANA - 1, fin + VENTANA - 1)  # índice de la vela de decisión
            adx4, ema4, cie4, rg = a4[filas], e4[filas], c4[filas], reg[filas]
            e20, e50, rsi14 = _ema_ultima(c, 20), _ema_ultima(c, 50), _rsi_ultimo(c)
            adx5 = _adx_wilder(h, bj, c)
            sube = adx5[:, -1] > adx5[:, -2]  # con NaN es False, como en JS
            sw_alto, sw_bajo = _ultimo_swing(h, True), _ultimo_swing(bj, False)
            ult = c[:, -1]
            # volumen: media de las 20 velas anteriores a la última, sumada en orden como `reduce`
            suma = np.zeros(len(c))
            for j in range(-21, -1):
                suma += v[:, j]
            vol_ok = v[:, -1] >= (suma / 20) * 1.2
            valido = ~(np.isnan(e20) | np.isnan(e50) | np.isnan(rsi14) | np.isnan(sw_alto) | np.isnan(sw_bajo))
            valido &= ~(np.isnan(adx4) | np.isnan(ema4))
            rsi_ok = (rsi14 >= 35) & (rsi14 <= 65)

            with np.errstate(divide="ignore", invalid="ignore"):
                # LARGO
                riesgo_l = sw_alto - sw_bajo
                pct_l = riesgo_l / sw_alto
                ok_l = (valido & (cie4 > ema4) & (adx4 >= 15) & (ult > e20) & (e20 > e50) & rsi_ok
                        & (riesgo_l > 0) & (pct_l >= 0.005) & (pct_l <= 0.015))
                disp_l = (ult >= sw_alto) & vol_ok
                sc_l = _puntos(adx4, sube, rg == 1, rg == -1, (rsi14 >= 35) & (rsi14 <= 40), disp_l)
                # CORTO
                riesgo_c = sw_alto - sw_bajo
                pct_c = riesgo_c / sw_bajo
                rebote = ((np.max(h[:, -3:], axis=1) - o[:, -3]) / o[:, -3]) * 100
                ok_c = (valido & (cie4 < ema4) & (adx4 >= 15) & (ult < e20) & (e20 < e50) & ~(rebote > 0.8)
                        & rsi_ok & (riesgo_c > 0) & (pct_c >= 0.005) & (pct_c <= 0.015))
                disp_c = (ult <= sw_bajo) & vol_ok
                sc_c = _puntos(adx4, sube, rg == -1, rg == 1, (rsi14 >= 60) & (rsi14 <= 65), disp_c)

            ok_l &= lados != "corto"
            ok_c &= lados != "largo"
            elige_l = ok_l & (~ok_c | (sc_l >= sc_c))  # empate: el LARGO, como el sort estable del bot
            elige_c = ok_c & ~elige_l
            sc = np.where(elige_l, sc_l, sc_c)
            disp = np.where(elige_l, disp_l, disp_c)
            al_abrir = np.where(disp, sc, np.minimum(sc + BONO_AL_DISPARO, 85))
            pasa = (elige_l | elige_c) & (al_abrir >= min_puntaje)
            dire = np.where(elige_l, 1, -1)
            dest = filas
            direccion[dest] = np.where(pasa, dire, 0)
            puntaje[dest] = np.where(pasa, sc, 0)
            disparada[dest] = np.where(pasa, disp.astype(int), 0)
            riesgo[dest] = np.where(pasa, np.where(elige_l, riesgo_l, riesgo_c), np.nan)
            nivel_entrada[dest] = np.where(pasa, np.where(elige_l, sw_alto, sw_bajo), np.nan)
            nivel_stop[dest] = np.where(pasa, np.where(elige_l, sw_bajo, sw_alto), np.nan)

    if regimen_btc:
        direccion = np.where(_regimen_btc_bajista(df.index, btc_1h), direccion, 0)
        riesgo = np.where(direccion != 0, riesgo, np.nan)

    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = riesgo
    out["puntaje"] = puntaje
    out["disparada"] = disparada
    out["nivel_entrada"] = nivel_entrada
    out["nivel_stop"] = nivel_stop
    return out
