"""Fin de semana en perpetuos TradFi de acciones y ETF de EE. UU.: el lunes revierte lo que movió el libro
de Binance con la bolsa cerrada (idea 53, familia «base perpetuo–índice»). Velas de 1h.

Mecanismo: con NYSE cerrada el índice del perpetuo queda congelado en el cierre del viernes y el precio lo
pone sólo el libro de Binance, con poca liquidez. Si ese movimiento es más ruido que información, la
apertura del lunes re-ancla el precio al mercado real y lo corrige; pierde quien persiguió el movimiento
del fin de semana. Un solo signo pre-registrado: **reversión** (el que deduce el mecanismo escrito en
`ideas.md`; probar los dos y quedarse con el que da sería snooping).

Reglas (todo con datos hasta el cierre de la vela `t`; entrada en la apertura de `t+1`), hora de EE. UU.
(`America/New_York`, con cambio de hora):
- Referencia: cierre de la vela que cierra a las 16:00 ET del viernes (la que abre a las 15:00 ET).
- Señal: la vela que cierra a las 09:00 ET del lunes siguiente (abre a las 08:00 ET).
  `rFS` = cierre de la señal / cierre de referencia − 1. Dirección = −signo(`rFS`); con `rFS` = 0, nada.
- Entrada en la apertura de las 09:00 ET del lunes (la idea medía desde las 09:30; con velas de 1h lo más
  cerca sin mirar el futuro es 09:00, media hora antes de la apertura de NYSE).
- Salida por regla en la apertura de las 16:00 ET del lunes (cierre de NYSE): la vela que abre a las
  15:00 ET la manda.
- Fines de semana con feriado de NYSE el viernes o el lunes (o viernes de media jornada) no operan: no hay
  cierre real el viernes o no hay re-anclaje el lunes. Lista fija `FERIADOS_NYSE` (calendario de NYSE).
- La referencia tiene que ser del viernes inmediatamente anterior (≤ 4 días): si faltan velas, no opera.
- Riesgo: `stop_atr` × ATR(`atr_n`) de 1h en la vela de la señal, medido desde la entrada real. Es
  protección de cola, no parte del mecanismo. Las horas son la definición de la pregunta y no son
  parámetros (la prueba de estabilidad no las mueve).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bt.indicadores import atr

ZONA = "America/New_York"
HORA_REFERENCIA = 15  # apertura de la vela que cierra a las 16:00 ET del viernes
HORA_SENAL = 8  # apertura de la vela que cierra a las 09:00 ET del lunes
HORA_ULTIMA = 15  # apertura de la vela que manda salir en la apertura de las 16:00 ET

# Días sin sesión completa de NYSE que tocan un viernes o un lunes, dic-2025 → dic-2026 (calendario de NYSE).
FERIADOS_NYSE = frozenset({
    "2026-01-19",  # Martin Luther King Jr. (lunes)
    "2026-02-16",  # Washington's Birthday (lunes)
    "2026-04-03",  # Good Friday (viernes)
    "2026-05-25",  # Memorial Day (lunes)
    "2026-06-19",  # Juneteenth (viernes)
    "2026-07-03",  # Independence Day observado (viernes)
    "2026-09-07",  # Labor Day (lunes)
    "2026-11-27",  # viernes después de Thanksgiving: media jornada, cierra a las 13:00
    "2026-12-25",  # Christmas (viernes)
})

MAX_DIAS_REFERENCIA = 4


def senales(df: pd.DataFrame, atr_n: int = 120, stop_atr: float = 4.0) -> pd.DataFrame:
    et = df.index.tz_convert(ZONA)
    hora, dia = et.hour, et.dayofweek  # hora y día ET en que ABRE cada vela (lunes = 0)
    fecha = et.strftime("%Y-%m-%d")
    cierre = df["close"]

    es_ref = (dia == 4) & (hora == HORA_REFERENCIA) & ~np.isin(fecha, list(FERIADOS_NYSE))
    ref = pd.Series(np.where(es_ref, cierre.to_numpy(), np.nan), index=df.index).ffill()
    momento_ref = pd.Series(df.index, index=df.index).where(es_ref).ffill()  # vale con cualquier unidad de tiempo

    es_senal = (dia == 0) & (hora == HORA_SENAL) & ~np.isin(fecha, list(FERIADOS_NYSE))
    desde_ref = pd.Series(df.index, index=df.index) - momento_ref
    reciente = (desde_ref <= pd.Timedelta(days=MAX_DIAS_REFERENCIA)).to_numpy()
    rfs = cierre / ref - 1
    a = atr(df, atr_n)

    valida = es_senal & reciente & rfs.notna().to_numpy() & a.notna().to_numpy()
    direccion = np.where(valida, -np.sign(rfs.fillna(0).to_numpy()), 0).astype(int)

    sale = np.asarray((dia == 0) & (hora == HORA_ULTIMA))
    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = stop_atr * a
    out["salida_largo"] = sale
    out["salida_corto"] = sale
    return out
