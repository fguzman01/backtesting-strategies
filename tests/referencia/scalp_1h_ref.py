"""Oráculo de prueba: transcripción escalar, línea por línea, de la lógica de SCALP_1H de btc-signal-web.

Fuente (copiada sin cambios en `tests/referencia/btc_signal_web_scalp_1h/`, rama `dev`, commit d270de3):
- `src/lib/strategy/scalp5mEngine.ts` → `evaluateScalp5m` (puntaje, puertas, riesgo, disparo por volumen),
- `src/lib/strategy/swings.ts`, `src/lib/indicators/{math,rsi,adx}.ts` → swings, EMA, RSI y ADX de Wilder,
- `src/lib/backtest/runner.ts` → camino por cierres: ventana de 300 velas, contexto de 4h con la última vela
  de 4h CERRADA antes de la vela de decisión, régimen semanal con la semana en formación, y
  `trendParaScalp` con la variante `normal`,
- `src/lib/backtest/replay.ts` → puntaje al abrir: una señal WAITING suma el bono de 10 (tope 85) y tiene que
  llegar a `MIN_SCORE` (70, `SCALP_1H_THRESHOLDS.minScoreForPaperBot`).

No usa numpy ni pandas a propósito: es el cálculo ingenuo, vela por vela, contra el que se compara la
versión vectorizada de `bt.strategies.scalp_1h`. No se usa en producción.

LO QUE NO ESTÁ EN LA COPIA: `detectRegimeWeekly` (`rules.ts`) no se copió. El comentario de
`regimenSemanalComoElBot` en `runner.ts` lo describe («precio contra EMA20 y EMA50 semanales, con NEUTRAL
cuando no están alineadas»), y acá se implementa así: BULL si precio > EMA20 > EMA50, BEAR si
precio < EMA20 < EMA50, NEUTRAL en cualquier otro caso. Si `rules.ts` difiere (p. ej. desigualdades no
estrictas), la paridad del régimen (±8 puntos) hay que revisarla; el PR lo avisa.

Velas: tuplas `(t_ms, open, high, low, close, volume)`, `t_ms` = apertura de la vela.
"""

from __future__ import annotations

import math

HORA = 3_600_000
CUATRO_H = 4 * HORA
SEMANA = 7 * 24 * HORA
LUNES = 4 * 24 * HORA  # 1970-01-05 00:00 UTC: las velas semanales de Binance abren los lunes

VENTANA = 300  # velas de la serie principal que el motor recibe (VENTANA.SCALP_1H.principal)
MIN_SCORE = 70
BONO_AL_DISPARO = 10
TP1_MULT_R = 1.5
MIN_RISK_PCT = 0.0050
MAX_RISK_PCT = 0.015


# ── indicadores (math.ts, rsi.ts, adx.ts) ─────────────────────────────────────────────────────────
def ema(valores, periodo):
    n = len(valores)
    if n < periodo:
        return [math.nan] * n
    k = 2 / (periodo + 1)
    out = [math.nan] * (periodo - 1)
    semilla = 0.0
    for v in valores[:periodo]:
        semilla += v
    semilla /= periodo
    out.append(semilla)
    previa = semilla
    for i in range(periodo, n):
        actual = valores[i] * k + previa * (1 - k)
        out.append(actual)
        previa = actual
    return out


def rsi(valores, periodo=14):
    n = len(valores)
    if n < periodo + 1:
        return [math.nan] * n
    cambios = [valores[i] - valores[i - 1] for i in range(1, n)]
    ganancias = [c if c > 0 else 0 for c in cambios]
    perdidas = [abs(c) if c < 0 else 0 for c in cambios]
    out = [math.nan]
    prom_g = prom_p = 0.0
    for i in range(periodo):
        prom_g += ganancias[i]
        prom_p += perdidas[i]
    prom_g /= periodo
    prom_p /= periodo
    out += [math.nan] * (periodo - 1)

    def valor(g, p):
        if p == 0:
            return 100
        if g == 0:
            return 0
        return 100 - (100 / (1 + g / p))

    out.append(valor(prom_g, prom_p))
    for i in range(periodo, len(cambios)):
        prom_g = (prom_g * (periodo - 1) + ganancias[i]) / periodo
        prom_p = (prom_p * (periodo - 1) + perdidas[i]) / periodo
        out.append(valor(prom_g, prom_p))
    return out


def adx(altos, bajos, cierres, periodo=14):
    n = len(cierres)
    tr, mas, menos = [math.nan], [math.nan], [math.nan]
    for i in range(1, n):
        tr.append(max(altos[i] - bajos[i], abs(altos[i] - cierres[i - 1]), abs(bajos[i] - cierres[i - 1])))
        arriba = altos[i] - altos[i - 1]
        abajo = bajos[i - 1] - bajos[i]
        if arriba > abajo and arriba > 0:
            mas.append(arriba)
            menos.append(0)
        elif abajo > arriba and abajo > 0:
            mas.append(0)
            menos.append(abajo)
        else:
            mas.append(0)
            menos.append(0)
    salida = [math.nan] * n
    if n <= periodo:
        return salida
    s_tr, s_mas, s_menos = [math.nan] * n, [math.nan] * n, [math.nan] * n
    a = b = c = 0.0
    for i in range(1, periodo + 1):
        a += tr[i]
        b += mas[i]
        c += menos[i]
    s_tr[periodo], s_mas[periodo], s_menos[periodo] = a, b, c
    for i in range(periodo + 1, n):
        s_tr[i] = s_tr[i - 1] - (s_tr[i - 1] / periodo) + tr[i]
        s_mas[i] = s_mas[i - 1] - (s_mas[i - 1] / periodo) + mas[i]
        s_menos[i] = s_menos[i - 1] - (s_menos[i - 1] / periodo) + menos[i]
    dx = [math.nan] * n
    for i in range(periodo, n):
        if s_tr[i] == 0:
            dx[i] = 0
        else:
            pdi = 100 * (s_mas[i] / s_tr[i])
            mdi = 100 * (s_menos[i] / s_tr[i])
            dx[i] = 0 if pdi + mdi == 0 else 100 * (abs(pdi - mdi) / (pdi + mdi))
    inicio = periodo + periodo - 1
    if n <= inicio:
        return salida
    suma = 0.0
    for i in range(periodo, inicio):
        suma += dx[i]
    salida[inicio] = suma / periodo
    for i in range(inicio + 1, n):
        salida[i] = (salida[i - 1] * (periodo - 1) + dx[i]) / periodo
    return salida


def ultimo_swing_alto(velas, lookback=40):
    """Precio del último swing high (estricto a cada lado, 1 vela) en las últimas `lookback` velas."""
    r = velas[max(0, len(velas) - lookback):]
    ultimo = None
    for i in range(1, len(r) - 1):
        if r[i][2] > r[i - 1][2] and r[i][2] > r[i + 1][2]:
            ultimo = r[i][2]
    return ultimo


def ultimo_swing_bajo(velas, lookback=40):
    r = velas[max(0, len(velas) - lookback):]
    ultimo = None
    for i in range(1, len(r) - 1):
        if r[i][3] < r[i - 1][3] and r[i][3] < r[i + 1][3]:
            ultimo = r[i][3]
    return ultimo


# ── el motor (scalp5mEngine.ts → evaluateScalp5m) ─────────────────────────────────────────────────
def evaluar_scalp(ventana, regimen, adx4h, sobre_ema200, bajo_ema200, tp1_mult_r=TP1_MULT_R):
    """Mejor candidato del motor para esta ventana, o None. `regimen` ∈ BULL | BEAR | NEUTRAL.

    Devuelve dict con direccion (+1/−1), score (el del motor), disparada (bool), entrada, stop, riesgo.
    """
    if len(ventana) < 60:
        return None
    cierres = [v[4] for v in ventana]
    altos = [v[2] for v in ventana]
    bajos = [v[3] for v in ventana]
    ema20, ema50, rsi14 = ema(cierres, 20)[-1], ema(cierres, 50)[-1], rsi(cierres, 14)[-1]
    if math.isnan(ema20) or math.isnan(ema50) or math.isnan(rsi14):
        return None
    ultimo_cierre = cierres[-1]
    sw_alto = ultimo_swing_alto(ventana, 40)
    sw_bajo = ultimo_swing_bajo(ventana, 40)
    if sw_alto is None or sw_bajo is None:
        return None

    adx_serie = adx(altos, bajos, cierres, 14)
    adx_sube = len(adx_serie) >= 2 and adx_serie[-1] > adx_serie[-2]  # con NaN la comparación es falsa

    def disparada(en_el_nivel):
        if not en_el_nivel:
            return False
        ventana_vol = [v[5] for v in ventana[-21:-1]]
        suma = 0.0
        for x in ventana_vol:
            suma += x
        prom = suma / len(ventana_vol)
        return not (ventana[-1][5] < prom * 1.2)

    def puntaje(alineado, contrario, rsi_optimo, disp):
        s = 60
        if alineado:
            s += 8
        elif contrario:
            s -= 8
        if adx4h >= 25:
            s += 10
        if rsi_optimo:
            s += 5
        if adx_sube:
            s += 5
        if disp:
            s += 10
        return min(max(s, 40), 85)

    candidatos = []

    # LARGO
    if sobre_ema200 and adx4h >= 15:
        if ultimo_cierre > ema20 and ema20 > ema50 and 35 <= rsi14 <= 65:
            entrada, stop = sw_alto, sw_bajo
            riesgo = entrada - stop
            if riesgo > 0 and riesgo / entrada >= MIN_RISK_PCT and riesgo / entrada <= MAX_RISK_PCT:
                disp = disparada(ultimo_cierre >= entrada)
                candidatos.append({
                    "direccion": 1,
                    "score": puntaje(regimen == "BULL", regimen == "BEAR", 35 <= rsi14 <= 40, disp),
                    "disparada": disp, "entrada": entrada, "stop": stop, "riesgo": riesgo,
                    "tp1": entrada + tp1_mult_r * riesgo,
                })

    # CORTO
    if bajo_ema200 and adx4h >= 15:
        if ultimo_cierre < ema20 and ema20 < ema50:
            ult3 = ventana[-3:]
            rebote = ((max(v[2] for v in ult3) - ult3[0][1]) / ult3[0][1]) * 100
            if not (rebote > 0.8) and 35 <= rsi14 <= 65:
                entrada, stop = sw_bajo, sw_alto
                riesgo = stop - entrada
                if riesgo > 0 and riesgo / entrada >= MIN_RISK_PCT and riesgo / entrada <= MAX_RISK_PCT:
                    disp = disparada(ultimo_cierre <= entrada)
                    candidatos.append({
                        "direccion": -1,
                        "score": puntaje(regimen == "BEAR", regimen == "BULL", 60 <= rsi14 <= 65, disp),
                        "disparada": disp, "entrada": entrada, "stop": stop, "riesgo": riesgo,
                        "tp1": entrada - tp1_mult_r * riesgo,
                    })

    if not candidatos:
        return None
    candidatos.sort(key=lambda c: -c["score"])  # estable: ante un empate queda el LARGO, como en JS
    return candidatos[0]


def puntaje_al_abrir(candidato):
    """replay.ts: una señal en espera suma el bono del disparo (tope 85)."""
    if candidato["disparada"]:
        return candidato["score"]
    return min(candidato["score"] + BONO_AL_DISPARO, 85)


# ── contexto de 4h y semanal (runner.ts, camino por cierres) ──────────────────────────────────────
def agregar(velas, ms, completas):
    """Agrupa velas de 1h en bloques de `ms` alineados a la época. `completas`: sólo bloques con todas sus
    velas (los de 4h necesitan high/low; los semanales sólo usan el cierre)."""
    por_bloque = {}
    for v in velas:
        por_bloque.setdefault((v[0] - (LUNES if ms == SEMANA else 0)) // ms, []).append(v)
    out = []
    for k in sorted(por_bloque):
        g = por_bloque[k]
        if completas and len(g) < ms // HORA:
            continue
        out.append((
            k * ms + (LUNES if ms == SEMANA else 0), g[0][1], max(x[2] for x in g), min(x[3] for x in g),
            g[-1][4], sum(x[5] for x in g),
        ))
    return out


def contexto_4h(h4):
    """(ADX14, EMA200) de cada vela de 4h, con las series completas."""
    return adx([v[2] for v in h4], [v[3] for v in h4], [v[4] for v in h4], 14), ema([v[4] for v in h4], 200)


def regimen_semanal(e20, e50, precio):
    """Ver el aviso de arriba: `detectRegimeWeekly` no está en la copia."""
    if math.isnan(e20) or math.isnan(e50):
        return "NEUTRAL"
    k20, k50 = 2 / 21, 2 / 51
    a = k20 * precio + (1 - k20) * e20
    b = k50 * precio + (1 - k50) * e50
    if precio > a and a > b:
        return "BULL"
    if precio < a and a < b:
        return "BEAR"
    return "NEUTRAL"


def senales_ref(velas, min_score=MIN_SCORE, tp1_mult_r=TP1_MULT_R):
    """Una entrada por vela: None o el candidato (con `puntaje_al_abrir`) que pasa el puntaje mínimo.

    Las primeras VENTANA−1 velas no se evalúan (el motor recibe siempre 300 velas, como en vivo).
    """
    h4 = agregar(velas, CUATRO_H, completas=True)
    w1 = agregar(velas, SEMANA, completas=False)
    adx4, ema4 = contexto_4h(h4)
    cierres_w = [v[4] for v in w1]
    e20w, e50w = ema(cierres_w, 20), ema(cierres_w, 50)
    t4 = [v[0] for v in h4]
    tw = [v[0] for v in w1]

    def ultimo_antes(tiempos, limite):
        """Índice de la última vela cuyo inicio es < `limite` (el bloque en curso no cuenta)."""
        r = -1
        for i, t in enumerate(tiempos):
            if t < limite:
                r = i
            else:
                break
        return r

    out = []
    for i, v in enumerate(velas):
        if i < VENTANA - 1:
            out.append(None)
            continue
        j = ultimo_antes(t4, (v[0] // CUATRO_H) * CUATRO_H)
        k = ultimo_antes(tw, ((v[0] - LUNES) // SEMANA) * SEMANA + LUNES)
        if j < 0 or math.isnan(adx4[j]) or math.isnan(ema4[j]):
            out.append(None)
            continue
        regimen = regimen_semanal(e20w[k], e50w[k], v[4]) if k >= 0 else "NEUTRAL"
        precio4h = h4[j][4]
        c = evaluar_scalp(velas[i - VENTANA + 1: i + 1], regimen, adx4[j], precio4h > ema4[j], precio4h < ema4[j],
                          tp1_mult_r)
        if c is None:
            out.append(None)
            continue
        c["puntaje_al_abrir"] = puntaje_al_abrir(c)
        out.append(c if c["puntaje_al_abrir"] >= min_score else None)
    return out
