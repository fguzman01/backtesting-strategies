"""Corto tardío tras la primera semana de un perpetuo recién listado (idea #35 de 02-DOCS/ideas.md).

La primera vela diaria del perpetuo es el día 1 del listado (misma convención que `listado_corto`). La
señal sale en el cierre del día 7 (índice 6) y el motor entra CORTO en la apertura del día 8. Una sola
señal por símbolo. Stop: `stop_atr` × ATR(`atr_n`) de las velas diarias del propio perpetuo hasta el
cierre del día 7 (con sólo 7 velas el ATR es el de 7, sembrado con la media de los 7 primeros rangos).
Sin objetivo ni trailing: sale el stop o el timeout de la spec. No usa ningún dato posterior al día 7.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bt.indicadores import atr


def senales(df: pd.DataFrame, dia_senal: int = 7, atr_n: int = 7, stop_atr: float = 2.0) -> pd.DataFrame:
    a = atr(df, atr_n)
    direccion = np.zeros(len(df), dtype=int)
    riesgo = np.full(len(df), np.nan)
    i = dia_senal - 1
    if len(df) > i and not np.isnan(a.iloc[i]):
        direccion[i] = -1
        riesgo[i] = stop_atr * a.iloc[i]
    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = riesgo
    return out
