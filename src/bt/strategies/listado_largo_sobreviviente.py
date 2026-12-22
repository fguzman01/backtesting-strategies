"""Largo a los sobrevivientes del primer mes de un perpetuo recién listado (idea #45, familia listados).

La primera vela diaria del perpetuo es el día 1 del listado (misma convención que `listado_corto`). La
señal sale en el cierre del día `dia_senal` (30, índice 29) y el motor entra LARGO en la apertura del día 31
SÓLO si ese cierre es MAYOR que la apertura del día 2 (índice 1: el precio de entrada del corto ya medido).
Una sola señal por símbolo. Stop: `stop_atr` × ATR(`atr_n`) de las velas diarias del propio perpetuo hasta
el cierre del día 30. Sin objetivo ni trailing: sale el stop o el timeout de la spec. No usa ningún dato
posterior al día 30.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bt.indicadores import atr


def senales(
    df: pd.DataFrame, dia_senal: int = 30, dia_base: int = 2, atr_n: int = 14, stop_atr: float = 2.0,
) -> pd.DataFrame:
    a = atr(df, atr_n)
    direccion = np.zeros(len(df), dtype=int)
    riesgo = np.full(len(df), np.nan)
    i, b = dia_senal - 1, dia_base - 1
    if len(df) > i and not np.isnan(a.iloc[i]) and df["close"].iloc[i] > df["open"].iloc[b]:
        direccion[i] = 1
        riesgo[i] = stop_atr * a.iloc[i]
    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = riesgo
    return out
