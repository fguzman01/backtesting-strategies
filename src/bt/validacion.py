"""Fase 2: el motor tiene que reproducir resultados ya medidos en btc-signal-web.

Si no los reproduce, ningún número nuevo de este repo es confiable. Cada caso agrupa las
operaciones de todos sus símbolos (como la "cartera" de los scripts originales) y compara n y
avgR neto contra lo registrado en `btc-signal-web/DECISIONES.md`.

    python -m bt.validacion            # corre todos los casos con lo que haya en data/
    python -m bt.validacion --bajar    # baja antes velas y funding (necesita red)

Sale con código 1 si algún caso no reproduce.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field

from bt import bitacora, data, metrics, run
from bt.engine import Config

TOKENS_14 = "ADA AVAX BNB BTC DOGE DOT ETH LINK LTC NEAR SOL TRX UNI XRP".split()
# Costo por lado de los scripts de tendencia: comisión 0.05% + deslizamiento 0.05%, y cierre forzado
# al final del tramo.
CFG_TENDENCIA = Config(fee_pct_por_lado=0.001, cerrar_al_final=True)
FIN_HOLDOUT_TENDENCIA = "2026-10-19"
# SCALP_1H (#186, parte 3 de #179): gestión del bot (TP1 a 1.5 R cerrando todo, timeout de 480 min = 8
# velas de 1h), entrada al cruce con velas de 1m (2 puertas, tope de deslizamiento 0.6 R) y comisión
# 0.05 % por lado (la convención del repo). Fijada ANTES de correr (2026-12-24). El 2026-12-25 se suma la
# espera del cruce hasta 9 velas, como el bot (paso 3 de #186); las tolerancias del caso no cambian.
# El 2026-12-28 (paso 4) se suman cooldown por motivo, confirmación de ruptura (0.25 R, la regla del bot) y
# deslizamiento extra (0.12 R: lo medido, 0.36-0.40 R, menos la regla; strategies.ts de btc-signal-web).
CFG_SCALP_1H = Config(
    fee_pct_por_lado=0.0005, tp1_r=1.5, tp1_cierre=1.0, timeout_velas=8,
    entrada_cruce=True, puertas=2, max_desliz_r=0.6, espera_velas=9,
    cooldown_por_motivo=True, confirmacion_ruptura_r=0.25, deslizamiento_extra_r=0.12,
)


@dataclass(frozen=True)
class Caso:
    nombre: str
    estrategia: str
    simbolos: list[str]
    intervalo: str
    mercado: str
    funding: bool
    esperado_n: int
    esperado_avg: float
    fuente: str
    cfg: Config = CFG_TENDENCIA
    holdout: bool = False
    desde: str | None = None
    hasta: str | None = None
    params: dict = field(default_factory=dict)
    # Tolerancias: los datos de data.binance.vision pueden diferir en alguna vela de los archivos
    # que usó btc-signal-web; una diferencia mayor que esto es un problema del motor o de los datos.
    tol_n: float = 0.02
    tol_avg: float = 0.02
    # Velas de 1m (entrada al cruce): intervalo de las velas intrabar, o None si el caso no las usa.
    intrabar: str | None = None
    # Desde qué mes se baja (AAAA-MM). Los casos de 1m sólo bajan lo que necesitan (~1 GB por todo).
    desde_descarga: str = "2020-01"
    # Decisión de Felipe de aceptar un caso que NO reproduce, con su nota. El caso se sigue corriendo
    # y se informa tal cual (❌ con la nota); sólo deja de hacer fallar la salida. Las tolerancias no
    # se tocan: aceptar no es aflojar el margen.
    aceptado: str | None = None


NOTA_SCALP_1H = (
    "Felipe, 2026-12-28 (#186): paridad aceptada con nota. Con espera de 9 velas, cooldown y "
    "confirmación la factory da avgR ≈ el del bot (−0.129 vs −0.128) pero con ~38 % menos "
    "operaciones (3844 vs ≈6250): el bot evalúa la vela en formación cada 2 min y la factory al cierre."
)

CASOS = [
    Caso(
        "TREND_1D 14 tokens · desarrollo", "tendencia_donchian", [f"{s}USDT" for s in TOKENS_14],
        "1d", "futures", True, 567, 0.545, "DECISIONES.md, aprobada el 2026-10-20",
    ),
    Caso(
        "TREND_1D 14 tokens · holdout", "tendencia_donchian", [f"{s}USDT" for s in TOKENS_14],
        "1d", "futures", True, 107, 0.256, "DECISIONES.md, aprobada el 2026-10-20",
        holdout=True, desde="2025-09-09", hasta=FIN_HOLDOUT_TENDENCIA,
    ),
    Caso(
        "TREND_1D oro (PAXG spot) · desarrollo", "tendencia_donchian", ["PAXGUSDT"],
        "1d", "spot", False, 37, 0.022, "DECISIONES.md, rechazada el 2026-10-24",
    ),
    # Tolerancias escritas el 2026-12-24 ANTES de la primera corrida y que NO se aflojan después:
    # n ±5 % (el registro dice «n≈6250», aproximado, y la entrada al cruce con 1m depende de datos de
    # minuto que pueden diferir en alguna vela, así que no se exige el ±2 % de los casos diarios) y
    # avgR ±0.03 R (el EE de 6250 trades es ≈0.011, o sea ≈ ±2.7 EE: más ancho que 0.02 pero lejos
    # de cualquier edge: el caso vale justamente porque da negativo, −0.128).
    Caso(
        "SCALP_1H 14 tokens · desarrollo 2023-09-10 → 2025-09-08", "scalp_1h",
        [f"{s}USDT" for s in TOKENS_14], "1h", "futures", False, 6250, -0.128,
        "DECISIONES.md de btc-signal-web (backtest fiel del bot, 2 años), idea 44 de ideas.md",
        cfg=CFG_SCALP_1H, desde="2023-09-10", hasta="2025-09-09", tol_n=0.05, tol_avg=0.03,
        intrabar="1m", desde_descarga="2023-06",
        aceptado=NOTA_SCALP_1H,
    ),
    # Caso intermedio (paso 4 de #186, 2026-12-28): el backtest fiel del bot POR CIERRES de la misma ventana,
    # con confirmación de ruptura y deslizamiento extra, corrido en btc-signal-web (dev) el 2026-12-27:
    # n=2595, −0.048 [−0.083, −0.013]. Evalúa al cierre de cada vela, igual que la factory, así que es
    # comparable sin el efecto de evaluar cada 2 min. Tolerancias escritas ANTES de correr y que no se
    # aflojan: n ±5 % (datos de 1m) y avgR ±0.03 R (EE ≈ 0.018 con n=2595).
    Caso(
        "SCALP_1H 14 tokens · por cierres con confirmación, 2023-09-10 → 2025-09-08", "scalp_1h",
        [f"{s}USDT" for s in TOKENS_14], "1h", "futures", False, 2595, -0.048,
        "btc-signal-web (dev), backtest fiel por cierres con confirmación y deslizamiento extra, 2026-12-27",
        cfg=CFG_SCALP_1H, desde="2023-09-10", hasta="2025-09-09", tol_n=0.05, tol_avg=0.03,
        intrabar="1m", desde_descarga="2023-06",
        aceptado=NOTA_SCALP_1H,
    ),
]


@dataclass
class Resultado:
    caso: Caso
    n: int
    avg: float
    ic95: tuple[float, float] | None
    faltan: list[str]

    @property
    def reproduce(self) -> bool:
        c = self.caso
        if self.faltan:
            return False
        ok_n = abs(self.n - c.esperado_n) <= max(1, round(c.tol_n * c.esperado_n))
        return ok_n and abs(self.avg - c.esperado_avg) <= c.tol_avg


def correr_caso(c: Caso) -> Resultado:
    trades, faltan = [], []
    for s in c.simbolos:
        try:
            df = data.cargar(s, c.intervalo, c.mercado)
        except FileNotFoundError:
            faltan.append(s)
            continue
        m1 = None
        if c.intrabar:
            try:
                m1 = data.cargar(s, c.intrabar, c.mercado)
            except FileNotFoundError:
                faltan.append(f"{s} ({c.intrabar})")
                continue
        fund = data.cargar_funding(s) if c.funding else None
        if c.funding and (fund is None or len(fund) == 0):
            faltan.append(f"{s} (funding)")
            continue
        r = run.correr(
            c.estrategia, df, simbolo=s, intervalo=c.intervalo, mercado=c.mercado, desde=c.desde,
            hasta=c.hasta, holdout=c.holdout, cfg=c.cfg, params=c.params, funding=fund,
            intrabar=m1, nota=f"validacion: {c.nombre}",
        )
        bitacora.registrar(r.fila)
        trades += r.trades["conservador"]
    g = metrics.calcular(trades)
    return Resultado(c, g["n"], g["avgRNeto"], g["ic95"], faltan)


def bajar(casos: list[Caso]) -> None:
    hechos = set()
    for c in casos:
        for s in c.simbolos:
            if (s, c.intervalo, c.mercado) not in hechos:
                print(f"bajando {c.mercado} {s} {c.intervalo}", flush=True)
                data.descargar(s, c.intervalo, c.desde_descarga, c.mercado)
                hechos.add((s, c.intervalo, c.mercado))
            if c.intrabar and (s, c.intrabar, c.mercado) not in hechos:
                print(f"bajando {c.mercado} {s} {c.intrabar}", flush=True)
                data.descargar(s, c.intrabar, c.desde_descarga, c.mercado)
                hechos.add((s, c.intrabar, c.mercado))
            if c.funding and (s, "funding") not in hechos:
                data.descargar_funding(s, "2020-01")
                hechos.add((s, "funding"))


def informe(resultados: list[Resultado]) -> str:
    filas = [
        "| Caso | n esperado | n obtenido | avgR esperado | avgR obtenido | ±2 EE | Reproduce |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in resultados:
        ic = f"[{r.ic95[0]:+.3f}, {r.ic95[1]:+.3f}]" if r.ic95 else "—"
        estado = "✅" if r.reproduce else ("⚠️ faltan datos: " + ", ".join(r.faltan) if r.faltan else "❌")
        if not r.reproduce and not r.faltan and r.caso.aceptado:
            estado += " (aceptado: ver nota abajo)"
        filas.append(
            f"| {r.caso.nombre} | {r.caso.esperado_n} | {r.n} | {r.caso.esperado_avg:+.3f} | "
            f"{r.avg:+.3f} | {ic} | {estado} |"
        )
    notas = {r.caso.aceptado for r in resultados if r.caso.aceptado and not r.reproduce and not r.faltan}
    if notas:
        filas += [""] + [f"Aceptado: {n}" for n in sorted(notas)]
    return "\n".join(filas)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bajar", action="store_true")
    p.add_argument("--caso", help="sólo los casos cuyo nombre contenga este texto")
    a = p.parse_args(argv)
    casos = [c for c in CASOS if not a.caso or a.caso.lower() in c.nombre.lower()]
    if a.bajar:
        bajar(casos)
    resultados = [correr_caso(c) for c in casos]
    print(informe(resultados))
    return 0 if all(r.reproduce or (r.caso.aceptado and not r.faltan) for r in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
