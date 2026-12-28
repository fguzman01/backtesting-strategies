"""Simulador por barras.

Contrato con las estrategias (`bt.strategies`): `senales(df, **params)` devuelve un DataFrame con el
mismo índice que `df` y estas columnas, calculadas SÓLO con datos hasta el cierre de cada vela:

- `direccion`: +1 largo, −1 corto, 0 nada. Se ejecuta en la APERTURA de la vela siguiente.
- `stop`: precio del stop; o bien
- `riesgo`: distancia del stop medida desde la entrada REAL (stop = entrada − dirección × riesgo).
  Si están las dos, manda `riesgo`.
- `objetivo` (opcional): precio objetivo. Si falta y `Config.objetivo_r` está, se usa
  entrada ± objetivo_r × riesgo.
- `salida` (opcional, bool): cerrar la posición abierta en la apertura de la vela siguiente
  (salidas por regla, p. ej. el canal corto de Donchian). Si la salida depende del lado, usar
  `salida_largo` / `salida_corto`, que mandan sobre `salida` para su lado.
- `trailing` (opcional): distancia del trailing stop en precio (p. ej. 3 × ATR). Al cierre de cada
  vela con la posición abierta, el stop pasa a `mejor precio DESDE LA ENTRADA − dirección × trailing`
  si eso lo acerca; rige desde la vela siguiente. Nunca se aleja.

Gestión de la posición en `Config` (como el bot real; todo apagado por defecto):

- `breakeven_r`: cuando el precio llegó a entrada + breakeven_r × riesgo, el stop pasa a la entrada
  (desde la vela siguiente).
- `tp1_r` + `tp1_cierre`: en entrada + tp1_r × riesgo se cierra la fracción `tp1_cierre`; el resto
  sigue con el stop en breakeven (desde la vela siguiente) hacia el `objetivo`, el trailing, la regla
  o el timeout. Con `tp1_cierre = 1` es simplemente un objetivo.

Una posición a la vez. Dos modelos de llenado para lo que no se sabe dentro de una vela
(ver 02-DOCS/reglas-de-medicion.md): `conservador` (el adverso primero, el que se reporta) y
`optimista`. El deslizamiento mueve sólo el precio de entrada; NO filtra operaciones (la confusión
compuerta/llenado sesgó a btc-signal-web hasta el 2026-10-11). Todo ajuste del stop (trailing,
breakeven) se decide con la vela cerrada y rige desde la siguiente: dentro de una vela no se sabe en
qué orden pasaron el máximo y el mínimo.

Modo `intrabar` (opcional, `simular(..., intrabar=velas_1m)`): cuando stop y objetivo/TP1 caen en la
misma vela de la estrategia, el orden lo deciden las velas de 1m de esa ventana en vez del modelo
de llenado (que sólo rige dentro de una vela de 1m). Sin 1m en la ventana cae al supuesto por vela.
Sin el parámetro, los resultados son idénticos a antes.

Entrada al cruce (opcional, `Config.entrada_cruce=True`; como el bot de btc-signal-web, #185): la
señal trae `nivel_entrada` (el nivel del plan) y la entrada ocurre DENTRO de la vela siguiente, en la
primera vela de 1m que toca el nivel, al PEOR entre el nivel y la apertura de esa vela de 1m (si ya
estaba más allá, lo mejor que había era la apertura). Necesita `intrabar=velas_1m`; sin 1m en la
ventana, o sin `nivel_entrada`, cae al supuesto de siempre (apertura de `t+1`). Si el nivel no se toca
en esa vela, no hay trade (`NO_ENTRA`, no cuenta). `puertas`: 1 = todo espera el cruce; 2 = la señal
que nace disparada (su cierre en `t` ya está más allá del nivel) entra al mercado en la apertura de
`t+1` (puerta 1 del bot) y el resto espera el cruce (puerta 2). `max_desliz_r`: no abre si el llenado
queda a más de eso del nivel, en R del plan (0.6 en el bot; en R del plan = distancia nivel–stop).
Simplificaciones respecto del bot: sin los parámetros de abajo no hay confirmación de ruptura ni
deslizamiento extra medido, y la señal se evalúa al CIERRE de cada vela de la estrategia (el bot la
evalúa cada 2 minutos sobre la vela en formación). Por defecto la espera dura una sola vela de la estrategia.

Espera del cruce como el bot (opcional, `Config.espera_velas = N > 0`, #186 paso 3; sólo con
`entrada_cruce`, `intrabar` y `nivel_entrada`): la señal que espera el cruce vive N velas (9 en el bot,
`VELAS_HASTA_VENCER`) desde el cierre de la vela que la emitió y entra en la primera vela de 1m que toca
el nivel, aunque sea varias velas después (modelo de `replayConEspera` de btc-signal-web). Si el mismo
setup (entrada a menos de 0.5 %, misma dirección) vuelve a salir, se extiende el vencimiento y no se
crea otra espera; otro nivel reemplaza a la anterior; hay una espera por dirección (largo y corto
conviven). La posición abierta se valida AL DISPARAR: si el disparo cae con una posición abierta, la
señal se abandona. Las señales que nacen disparadas con `puertas=2` no esperan. El motor no modela el
cooldown tras el cierre salvo con `cooldown_por_motivo`. Apagado (0) por defecto: nada de
esto corre y los resultados son idénticos a antes. Tras entrar sólo cuenta lo que pasa DESPUÉS de
la vela de 1m de entrada (la resolución arranca después de la vela del disparo, como en el bot).
Con `entrada_cruce=False` (por defecto) nada de esto corre y los resultados son idénticos a antes.

Cooldown por motivo (opcional, `Config.cooldown_por_motivo`, #186 paso 4; `COOLDOWN_POR_MOTIVO_MIN` y la
tolerancia de zona de `replay.ts`): tras cerrar por SL el bot no abre otra en la MISMA dirección con el
nivel de entrada a ±0.5 % del anterior durante 30 min; tras SL después de TP1, 20 min; tras TIMEOUT, 30
min. Se valida AL DISPARAR (el instante de entrada, o la apertura de `t+1` si no hay cruce) y la señal
bloqueada se abandona (no deja trade). Una dirección contraria u otra zona de precio entra igual.

Confirmación de ruptura y deslizamiento extra (opcional, `Config.confirmacion_ruptura_r` y
`deslizamiento_extra_r`, #186 paso 4; sólo con `entrada_cruce` e `intrabar`; `outcome.ts`): tras el
cruce del nivel del plan, la operación sólo existe si el precio supera el nivel por `confirmacion_ruptura_r`
× el riesgo del plan ANTES del stop (en la misma vela de 1m manda el stop con el llenado conservador) y
antes del timeout (`timeout_velas` desde el cruce); si no, `NO_CONFIRMADA` (no cuenta; el token queda
ocupado hasta que falla). Se llena en nivel + confirmación + `deslizamiento_extra_r` × el riesgo
resultante (al peor entre eso y la apertura de la vela de 1m de la confirmación). El stop y el TP1
quedan en los niveles del PLAN (el objetivo queda más cerca, el stop más lejos), no se recalculan
desde la entrada real. Las señales que nacen disparadas con `puertas=2` no pasan por esto (puerta 1).

Funding (futuros perpetuos): se le cobra al trade la suma de las tasas con instante en
(apertura, cierre], con signo según la dirección. El instante del cierre sigue esta convención,
la misma de btc-signal-web: salida a la apertura de una vela → esa apertura; stop/objetivo dentro
de la vela → mitad de la vela; salida al cierre → fin de la vela.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

MOTIVOS_RESUELTOS = frozenset({"SL", "TP", "TIMEOUT", "SALIDA", "FIN"})


def es_resuelto(motivo: str) -> bool:
    """`TP1+SL`, `TP1+TP`, ...: una salida parcial seguida de la final cuenta por la final."""
    return motivo.split("+")[-1] in MOTIVOS_RESUELTOS


@dataclass(frozen=True)
class Config:
    fee_pct_por_lado: float = 0.0005
    deslizamiento_pct: float = 0.0
    timeout_velas: int | None = None
    objetivo_r: float | None = None
    # Una posición abierta al terminar los datos se cierra al último cierre (motivo FIN) y cuenta.
    # Si es False queda SIN_RESOLVER y no cuenta (lo que hace el motor TS de btc-signal-web).
    cerrar_al_final: bool = False
    breakeven_r: float | None = None
    tp1_r: float | None = None
    tp1_cierre: float = 1.0
    # Entrada al cruce con velas de 1m (ver el docstring del módulo). Apagado por defecto.
    entrada_cruce: bool = False
    puertas: int = 1
    max_desliz_r: float | None = None
    # Espera del cruce hasta N velas de la estrategia, como el bot (ver el docstring). 0 = una sola vela.
    espera_velas: int = 0
    # Cooldown por motivo de cierre, confirmación de ruptura y deslizamiento extra, como el bot
    # (ver el docstring). Apagados por defecto.
    cooldown_por_motivo: bool = False
    confirmacion_ruptura_r: float = 0.0
    deslizamiento_extra_r: float = 0.0

    def como_dict(self) -> dict:
        """Lo que se registra en la bitácora. Los campos de la entrada al cruce sólo aparecen si se
        usan: la config de las corridas de siempre queda idéntica."""
        d = asdict(self)
        if not self.entrada_cruce:
            for k in ("entrada_cruce", "puertas", "max_desliz_r"):
                d.pop(k)
        if not (self.entrada_cruce and self.espera_velas):
            d.pop("espera_velas")
        for k in ("cooldown_por_motivo", "confirmacion_ruptura_r", "deslizamiento_extra_r"):
            if not d[k]:
                d.pop(k)
        return d


@dataclass
class Trade:
    direccion: int
    senal_en: str
    abierto_en: str
    cerrado_en: str | None
    entrada: float
    stop: float
    objetivo: float | None
    salida: float | None
    motivo: str  # SL | TP | TIMEOUT | SALIDA | FIN | TP1+<final> | SIN_RESOLVER | STOP_INVALIDO | NO_ENTRA
    r_bruto: float
    fee_r: float
    r_neto: float
    mae_r: float
    velas: int
    funding_r: float = 0.0

    @property
    def resuelto(self) -> bool:
        return es_resuelto(self.motivo)


def _col(sen: pd.DataFrame, nombre: str, defecto) -> np.ndarray:
    if nombre in sen:
        return sen[nombre].to_numpy()
    return np.full(len(sen), defecto)


class _Funding:
    """Suma de tasas de funding con instante en (a, b], en ms."""

    def __init__(self, serie: pd.Series | None):
        self.ts = None
        if serie is None or len(serie) == 0:
            return
        s = serie.sort_index()
        idx = pd.DatetimeIndex(s.index)
        idx = idx.tz_localize("UTC") if idx.tz is None else idx.tz_convert("UTC")
        self.ts = idx.as_unit("ms").asi8
        self.acum = np.concatenate([[0.0], np.cumsum(s.to_numpy(dtype=float))])

    def entre(self, a_ms: int, b_ms: int) -> float:
        if self.ts is None:
            return 0.0
        hasta = self.acum[np.searchsorted(self.ts, b_ms, "right")]
        return float(hasta - self.acum[np.searchsorted(self.ts, a_ms, "right")])


class _Intrabar:
    """Velas de 1m para decidir el orden cuando stop y objetivo caen en la misma vela de la estrategia."""

    def __init__(self, m1: pd.DataFrame):
        faltan = {"open", "high", "low", "close"} - set(m1.columns)
        if faltan:
            raise ValueError(f"intrabar: faltan columnas {sorted(faltan)}")
        m1 = m1.sort_index()
        self.ts = pd.DatetimeIndex(m1.index).as_unit("ms").asi8
        self.o = m1["open"].to_numpy(dtype=float)
        self.h = m1["high"].to_numpy(dtype=float)
        self.lo = m1["low"].to_numpy(dtype=float)

    def cruce(self, a_ms, b_ms, d, nivel):
        """Primera vela de 1m en [a, b) que toca `nivel` (un largo lo toca si high >= nivel; un corto,
        si low <= nivel). Devuelve (índice, precio de llenado, ms de su fin) o None.
        Llenado = el PEOR entre el nivel y la apertura de esa vela de 1m."""
        i0, i1 = np.searchsorted(self.ts, [a_ms, b_ms], "left")
        for m in range(i0, i1):
            if (self.h[m] >= nivel) if d > 0 else (self.lo[m] <= nivel):
                llenado = max(nivel, self.o[m]) if d > 0 else min(nivel, self.o[m])
                fin = self.ts[m + 1] if m + 1 < len(self.ts) else self.ts[m] + 60_000
                return m, float(llenado), int(min(fin, self.ts[m] + 60_000))
        return None

    def primer_toque(self, a_ms, b_ms, d, nivel):
        """Instante (ms) de inicio de la primera vela de 1m en [a, b) que toca `nivel`, o None."""
        i0, i1 = np.searchsorted(self.ts, [a_ms, b_ms], "left")
        if i0 == i1:
            return None
        toca = (self.h[i0:i1] >= nivel) if d > 0 else (self.lo[i0:i1] <= nivel)
        if not toca.any():
            return None
        return int(self.ts[i0 + int(np.argmax(toca))])

    def confirmar(self, m, d, nivel_conf, stop, limite_ms, adverso_primero):
        """Confirmación de ruptura (outcome.ts): desde la vela de 1m siguiente a `m` (la del cruce).
        Devuelve (índice de la vela que confirma, None) o (None, ms de la vela donde falló).
        Falla si el stop llega antes (en la misma vela manda el stop con el llenado conservador), o al
        llegar a `limite_ms`, o si se acaban las velas."""
        t0, fallo = self.ts[m], self.ts[m]
        for k in range(m + 1, len(self.ts)):
            fallo = int(self.ts[k])
            toca_stop = (self.lo[k] <= stop) if d > 0 else (self.h[k] >= stop)
            toca_conf = (self.h[k] >= nivel_conf) if d > 0 else (self.lo[k] <= nivel_conf)
            if toca_conf and not (toca_stop and adverso_primero):
                return k, None
            if toca_stop or self.ts[k] - t0 >= limite_ms:
                break
        return None, fallo

    def ventana_vacia(self, a_ms, b_ms):
        i0, i1 = np.searchsorted(self.ts, [a_ms, b_ms], "left")
        return i0 == i1

    def extremos_desde(self, m, b_ms):
        """(máximo, mínimo) de las velas de 1m desde el índice m+1 hasta b (exclusivo); None si no hay."""
        i1 = np.searchsorted(self.ts, b_ms, "left")
        if m + 1 >= i1:
            return None
        return float(self.h[m + 1 : i1].max()), float(self.lo[m + 1 : i1].min())

    def resolver(self, a_ms, b_ms, d, stop, obj, tp1, adverso_primero):
        """Recorre las velas de 1m en [a, b). Devuelve (tp1_tocado, final) con final en SL | TP | None.

        Dentro de una vela de 1m el orden sigue sin conocerse: se aplica el modelo de llenado.
        None = sin datos de 1m en la ventana (el motor cae al supuesto por vela)."""
        i0, i1 = np.searchsorted(self.ts, [a_ms, b_ms], "left")
        if i0 == i1:
            return False, None
        tp1_tocado = False
        for m in range(i0, i1):
            fav, adv = (self.h[m], self.lo[m]) if d > 0 else (self.lo[m], self.h[m])
            st = adv * d <= stop * d
            ob = obj is not None and fav * d >= obj * d
            t1 = tp1 is not None and not tp1_tocado and fav * d >= tp1 * d
            if st and (ob or t1) and not adverso_primero:
                # Favorable primero: gana el objetivo; si sólo hay TP1, se cierra la parte y luego sale el stop.
                return tp1_tocado or t1, ("TP" if ob else "SL")
            if st:
                return tp1_tocado, "SL"
            if ob:
                return tp1_tocado or t1, "TP"
            tp1_tocado = tp1_tocado or t1
        return tp1_tocado, None


MISMO_SETUP_PCT = 0.005  # el bot: misma dirección y entrada a menos de 0.5 % = el mismo setup


def _con_espera(direc, stops, riesgos, objs, niveles, c, t_ms, paso, intra, cfg):
    """Espera del cruce como el bot (`replayConEspera` de btc-signal-web, #186 paso 3).

    Devuelve copias de `direc/stops/riesgos/objs/niveles` y `forzado` (bool): las señales que esperan el
    cruce se reemplazan por una señal «efectiva» ubicada una vela antes de la vela en que el 1m toca el
    nivel, así el bucle de `simular` entra en esa vela como siempre (con la posición abierta validada
    allí, al disparar). Las señales que nacen disparadas con `puertas=2` se dejan como están."""
    n = len(direc)
    d2, s2, r2, o2, n2 = direc.copy(), stops.copy(), riesgos.copy(), objs.copy(), niveles.copy()
    forzado = np.zeros(n, dtype=bool)
    esperan = []
    for i in range(n - 1):
        if direc[i] == 0 or not (math.isfinite(riesgos[i]) or math.isfinite(stops[i])):
            continue
        if not math.isfinite(niveles[i]):
            continue
        if cfg.puertas == 2 and (c[i] - niveles[i]) * direc[i] >= 0:
            continue  # nace disparada: puerta 1, no espera
        esperan.append(i)
    for i in esperan:
        d2[i] = 0  # la original deja de existir; vuelve (o no) como efectiva en la vela del disparo
        s2[i] = r2[i] = o2[i] = n2[i] = np.nan
    ventana = cfg.espera_velas * paso
    vivas: dict[int, dict] = {}  # dirección -> {nivel, cursor, expira, src}
    disparos: dict[int, tuple[int, int]] = {}  # índice efectivo -> (ms del toque, índice de origen)

    def resolver(hasta_ms):
        for d in list(vivas):
            w = vivas[d]
            toque = intra.primer_toque(w["cursor"], min(w["expira"], hasta_ms), d, w["nivel"])
            if toque is not None:
                j = int(np.searchsorted(t_ms, toque, "right")) - 1
                ie = j - 1
                if ie >= w["src"] and (ie not in disparos or toque < disparos[ie][0]):
                    disparos[ie] = (toque, w["src"])
                del vivas[d]
            elif w["expira"] <= hasta_ms:
                del vivas[d]
            else:
                w["cursor"] = hasta_ms

    for i in esperan:
        cierre_ms = int(t_ms[i]) + paso
        resolver(cierre_ms)
        d, nivel = int(direc[i]), float(niveles[i])
        previa = vivas.get(d)
        if previa is not None and abs(nivel - previa["nivel"]) / previa["nivel"] < MISMO_SETUP_PCT:
            previa["expira"] = max(previa["expira"], cierre_ms + ventana)
            continue
        vivas[d] = {"nivel": nivel, "cursor": cierre_ms, "expira": cierre_ms + ventana, "src": i}
    resolver(int(t_ms[-1]) + paso + ventana)
    for ie, (_, src) in disparos.items():
        if direc[ie] != 0 and (cfg.puertas == 2 and (c[ie] - niveles[ie]) * direc[ie] >= 0):
            continue  # en esa vela nace una señal disparada que entra al mercado: manda ella
        d2[ie], s2[ie], r2[ie], o2[ie], n2[ie] = direc[src], stops[src], riesgos[src], objs[src], niveles[src]
        forzado[ie] = True
    return d2, s2, r2, o2, n2, forzado


COOLDOWN_POR_MOTIVO_MIN = {"SL": 30, "TP1+SL": 20, "TIMEOUT": 30}  # replay.ts; SL tras TP1 = «SL_AFTER_TP1»
COOLDOWN_ZONA_PCT = 0.005  # ±0.5 % del nivel de entrada anterior


def _cooldown_min(motivo: str) -> int:
    return COOLDOWN_POR_MOTIVO_MIN.get(motivo, 0)


def _en_cooldown(ultimo, ahora_ms, d, nivel) -> bool:
    """El bot sólo bloquea la MISMA dirección con el nivel a ±0.5 % del cierre anterior."""
    if ultimo is None or ahora_ms >= ultimo[0] or d != ultimo[1]:
        return False
    return ultimo[2] > 0 and nivel > 0 and abs(nivel - ultimo[2]) / ultimo[2] <= COOLDOWN_ZONA_PCT


def simular(
    df: pd.DataFrame, sen: pd.DataFrame, cfg: Config, modelo: str = "conservador",
    funding: pd.Series | None = None, intrabar: pd.DataFrame | None = None,
) -> list[Trade]:
    if modelo not in ("conservador", "optimista"):
        raise ValueError(modelo)
    if not sen.index.equals(df.index):
        raise ValueError("las señales deben tener el mismo índice que las velas")
    if not 0 < cfg.tp1_cierre <= 1:
        raise ValueError("tp1_cierre tiene que estar en (0, 1]")
    if cfg.puertas not in (1, 2):
        raise ValueError("puertas tiene que ser 1 o 2")
    if cfg.confirmacion_ruptura_r < 0 or cfg.deslizamiento_extra_r < 0:
        raise ValueError("confirmacion_ruptura_r y deslizamiento_extra_r no pueden ser negativos")

    o, h, lo, c = (df[k].to_numpy(dtype=float).copy() for k in ("open", "high", "low", "close"))
    t = df.index
    t_ms = pd.DatetimeIndex(t).as_unit("ms").asi8
    paso = int(np.median(np.diff(t_ms))) if len(t) > 1 else 0
    direc = np.nan_to_num(_col(sen, "direccion", 0).astype(float)).astype(int)
    stops = _col(sen, "stop", np.nan).astype(float)
    riesgos = _col(sen, "riesgo", np.nan).astype(float)
    objs = _col(sen, "objetivo", np.nan).astype(float)
    trailings = _col(sen, "trailing", np.nan).astype(float)
    niveles = _col(sen, "nivel_entrada", np.nan).astype(float)
    salida_comun = _col(sen, "salida", False).astype(bool)
    salida_por_lado = {
        1: _col(sen, "salida_largo", False).astype(bool) if "salida_largo" in sen else salida_comun,
        -1: _col(sen, "salida_corto", False).astype(bool) if "salida_corto" in sen else salida_comun,
    }
    fund = _Funding(funding)
    intra = _Intrabar(intrabar) if intrabar is not None else None
    adverso_primero = modelo == "conservador"
    n = len(df)
    forzado = np.zeros(n, dtype=bool)
    if cfg.espera_velas < 0:
        raise ValueError("espera_velas no puede ser negativa")
    if cfg.espera_velas and cfg.entrada_cruce and intra is not None:
        direc, stops, riesgos, objs, niveles, forzado = _con_espera(
            direc, stops, riesgos, objs, niveles, c, t_ms, paso, intra, cfg
        )
    trades: list[Trade] = []
    ultimo_cierre = None  # (hasta_ms, dirección, nivel del plan, motivo) para el cooldown por motivo
    conf_r = cfg.confirmacion_ruptura_r if (cfg.entrada_cruce and intra is not None) else 0.0

    i = 0
    while i < n - 1:
        d = direc[i]
        if d == 0 or not (math.isfinite(riesgos[i]) or math.isfinite(stops[i])):
            i += 1
            continue
        j = i + 1
        entrada = o[j] * (1 + d * cfg.deslizamiento_pct)
        recorte = None
        abre_ms = t_ms[j]  # instante de la entrada, para el funding
        desde_ms = t_ms[j]  # desde cuándo cuenta la vela j para el orden stop/objetivo en 1m
        ref_nivel = niveles[i] if math.isfinite(niveles[i]) else entrada  # el «entry del plan» del cooldown
        stop_plan = None  # con confirmación el stop queda en el del plan, no se mide desde la entrada real
        plan_tp = None  # (nivel, riesgo) del plan para el TP1 con confirmación
        cd_chequeado = False
        if cfg.entrada_cruce and intra is not None and math.isfinite(niveles[i]):
            nivel = niveles[i]
            r_plan = riesgos[i] if math.isfinite(riesgos[i]) else abs(nivel - stops[i])
            nacio_disparada = (c[i] - nivel) * d >= 0 and not forzado[i]  # sólo datos hasta el cierre de la vela t
            if cfg.puertas == 2 and nacio_disparada:
                pass  # puerta 1: al mercado, en la apertura de t+1 (entrada ya calculada)
            else:
                hallado = intra.cruce(t_ms[j], t_ms[j] + paso, d, nivel)
                if hallado is not None:
                    m, entrada, abre_ms = hallado
                    cd_chequeado = True
                    if _en_cooldown(ultimo_cierre, abre_ms - 60_000, d, ref_nivel):
                        i += 1  # señal abandonada al disparar (cooldown por motivo)
                        continue
                    if conf_r > 0:
                        stop_plan = stops[i] if math.isfinite(stops[i]) else nivel - d * r_plan
                        conf_nivel = nivel + d * conf_r * r_plan
                        limite = cfg.timeout_velas * paso if cfg.timeout_velas else float("inf")
                        mc, fallo_ms = intra.confirmar(m, d, conf_nivel, stop_plan, limite, adverso_primero)
                        jc = int(np.searchsorted(t_ms, intra.ts[mc], "right")) - 1 if mc is not None else n
                        if mc is None or jc >= n:
                            ms_fallo = fallo_ms if mc is None else int(t_ms[-1])
                            trades.append(_trade(d, t[i], t[j], None, nivel, stop_plan, None, None,
                                                 "NO_CONFIRMADA", 0, 0, 0, 0))
                            ultimo_cierre = None  # como la referencia: un motivo fuera de la tabla limpia el cooldown
                            # El token sigue ocupado hasta que la confirmación falla (como el bot).
                            i = max(i + 1, int(np.searchsorted(t_ms, ms_fallo, "right")) - 1)
                            continue
                        r_c = abs(conf_nivel - stop_plan)
                        entrada = conf_nivel + d * cfg.deslizamiento_extra_r * r_c
                        entrada = max(entrada, intra.o[mc]) if d > 0 else min(entrada, intra.o[mc])
                        m, j, abre_ms = mc, jc, int(intra.ts[mc]) + 60_000
                        plan_tp = (nivel, r_plan)
                    desde_ms = abre_ms
                    # La vela j sólo cuenta desde después de la vela de 1m de entrada.
                    ext = intra.extremos_desde(m, t_ms[j] + paso)
                    recorte = ext if ext is not None else (entrada, entrada)
                elif intra.ventana_vacia(t_ms[j], t_ms[j] + paso):
                    pass  # sin 1m en la ventana: cae al supuesto de siempre
                else:
                    trades.append(_trade(d, t[i], t[j], None, nivel, nivel, None, None, "NO_ENTRA", 0, 0, 0, 0))
                    ultimo_cierre = None
                    i += 1
                    continue
            if r_plan > 0 and cfg.max_desliz_r and (entrada - nivel) * d / r_plan > cfg.max_desliz_r:
                trades.append(_trade(d, t[i], t[j], None, entrada, nivel, None, None, "NO_ENTRA", 0, 0, 0, 0))
                ultimo_cierre = None
                i += 1
                continue
            if recorte is not None:
                h[j], lo[j] = recorte
        if not cd_chequeado and _en_cooldown(ultimo_cierre, abre_ms, d, ref_nivel):
            i += 1  # señal abandonada al disparar (cooldown por motivo)
            continue
        if stop_plan is not None:
            stop = stop_plan
        else:
            stop = entrada - d * riesgos[i] if math.isfinite(riesgos[i]) else stops[i]
        riesgo = (entrada - stop) * d
        if riesgo <= 0:
            trades.append(_trade(d, t[i], t[j], None, entrada, stop, None, None, "STOP_INVALIDO", 0, 0, 0, 0))
            i += 1
            continue
        obj = objs[i] if math.isfinite(objs[i]) else None
        if obj is None and cfg.objetivo_r:
            obj = entrada + d * cfg.objetivo_r * riesgo
        tp1 = None
        if cfg.tp1_r:
            # Con confirmación el TP1 es el del plan (entry y riesgo del plan), como en outcome.ts.
            base, r_tp = plan_tp if plan_tp is not None else (entrada, riesgo)
            nivel_tp1 = base + d * cfg.tp1_r * r_tp
            if cfg.tp1_cierre >= 1:
                obj = nivel_tp1 if obj is None else (min(obj, nivel_tp1) if d > 0 else max(obj, nivel_tp1))
            else:
                tp1 = nivel_tp1
        fee_r = cfg.fee_pct_por_lado * 2 * entrada / riesgo

        def r_de(precio: float, entrada=entrada, d=d, riesgo=riesgo) -> float:
            return (precio - entrada) * d / riesgo

        salidas = salida_por_lado[d]
        stop_act = stop
        abierta = 1.0  # fracción todavía abierta
        r_parcial = 0.0  # R ya realizado por la parte cerrada en TP1
        tp1_hecho = False
        mejor = peor = entrada
        salida = motivo = None
        momento = 0  # ms del cierre, para el funding
        k = j
        while k < n:
            # Gap: la vela abre ya pasada de un nivel (no aplica a la vela de entrada).
            if k > j:
                if (o[k] - stop_act) * d <= 0:
                    salida, motivo = o[k], "SL"
                elif obj is not None and (o[k] - obj) * d >= 0:
                    salida, motivo = o[k], "TP"
                elif tp1 is not None and not tp1_hecho and (o[k] - tp1) * d >= 0:
                    r_parcial, abierta, tp1_hecho = cfg.tp1_cierre * r_de(o[k]), 1 - cfg.tp1_cierre, True
                if motivo:
                    peor = min(peor, o[k]) if d > 0 else max(peor, o[k])
                    momento = t_ms[k]
                    break
            peor = min(peor, lo[k]) if d > 0 else max(peor, h[k])
            favorable, adverso = (h[k], lo[k]) if d > 0 else (lo[k], h[k])
            toca_stop = adverso * d <= stop_act * d
            toca_obj = obj is not None and favorable * d >= obj * d
            toca_tp1 = tp1 is not None and not tp1_hecho and favorable * d >= tp1 * d
            momento = t_ms[k] + paso // 2
            if intra is not None and toca_stop and (toca_obj or toca_tp1):
                desde = desde_ms if k == j else t_ms[k]
                t1_hit, final = intra.resolver(
                    desde, t_ms[k] + paso, d, stop_act, obj, tp1, adverso_primero
                )
                if final is not None:
                    if t1_hit and toca_tp1:
                        r_parcial, abierta, tp1_hecho = cfg.tp1_cierre * r_de(tp1), 1 - cfg.tp1_cierre, True
                    salida, motivo = (stop_act, "SL") if final == "SL" else (obj, "TP")
                    break
            if toca_stop and (toca_obj or toca_tp1) and adverso_primero:
                salida, motivo = stop_act, "SL"
            elif toca_stop and not (toca_obj or toca_tp1):
                salida, motivo = stop_act, "SL"
            else:
                if toca_tp1:
                    r_parcial, abierta, tp1_hecho = cfg.tp1_cierre * r_de(tp1), 1 - cfg.tp1_cierre, True
                if toca_obj:
                    salida, motivo = obj, "TP"
                elif cfg.timeout_velas and k - j + 1 >= cfg.timeout_velas:
                    salida, motivo, momento = c[k], "TIMEOUT", t_ms[k] + paso
                elif salidas[k] and k + 1 < n:
                    k += 1
                    salida, motivo, momento = o[k], "SALIDA", t_ms[k]
                    peor = min(peor, o[k]) if d > 0 else max(peor, o[k])
            if motivo:
                break
            # Gestión al cierre de la vela; rige desde la siguiente.
            mejor = max(mejor, h[k]) if d > 0 else min(mejor, lo[k])
            nuevo = stop_act
            if tp1_hecho or (cfg.breakeven_r and (mejor - entrada) * d >= cfg.breakeven_r * riesgo):
                nuevo = max(nuevo, entrada) if d > 0 else min(nuevo, entrada)
            if math.isfinite(trailings[k]) and trailings[k] > 0:
                candidato = mejor - d * trailings[k]
                nuevo = max(nuevo, candidato) if d > 0 else min(nuevo, candidato)
            stop_act = nuevo
            k += 1

        if motivo is None:
            if not cfg.cerrar_al_final:
                trades.append(
                    _trade(d, t[i], t[j], None, entrada, stop, obj, None, "SIN_RESOLVER", 0, fee_r, 0, n - j)
                )
                break
            k = n - 1
            salida, motivo, momento = c[k], "FIN", t_ms[k] + paso
        r_bruto = r_parcial + abierta * r_de(salida)
        if tp1_hecho:
            motivo = f"TP1+{motivo}"
        f_r = d * fund.entre(abre_ms, momento) * entrada / riesgo
        mae_r = max(0.0, (entrada - peor) * d / riesgo)
        velas = k - j + 1
        trades.append(
            _trade(d, t[i], t[j], t[k], entrada, stop, obj, salida, motivo, r_bruto, fee_r, mae_r, velas, f_r)
        )
        if motivo.endswith("FIN"):
            break
        if cfg.cooldown_por_motivo:
            minutos = _cooldown_min(motivo)
            ultimo_cierre = (momento + minutos * 60_000, d, ref_nivel, motivo) if minutos else None
        # La vela de salida puede generar una señal nueva (se ejecutaría en la siguiente).
        i = k
    return trades


def _trade(d, ts, ta, tc, entrada, stop, obj, salida, motivo, r_bruto, fee_r, mae_r, velas, f_r=0.0) -> Trade:
    resuelto = es_resuelto(motivo)
    return Trade(
        direccion=int(d),
        senal_en=ts.isoformat(),
        abierto_en=ta.isoformat(),
        cerrado_en=tc.isoformat() if tc is not None else None,
        entrada=float(entrada),
        stop=float(stop),
        objetivo=float(obj) if obj is not None else None,
        salida=float(salida) if salida is not None else None,
        motivo=motivo,
        r_bruto=float(r_bruto),
        fee_r=float(fee_r),
        r_neto=float(r_bruto - fee_r - f_r) if resuelto else 0.0,
        mae_r=float(mae_r),
        velas=int(velas),
        funding_r=float(f_r),
    )


def simular_ambos(
    df: pd.DataFrame, sen: pd.DataFrame, cfg: Config, funding: pd.Series | None = None,
    intrabar: pd.DataFrame | None = None,
) -> dict[str, list[Trade]]:
    return {m: simular(df, sen, cfg, m, funding, intrabar) for m in ("conservador", "optimista")}
