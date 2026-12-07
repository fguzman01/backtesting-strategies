"""Corto en la apertura del día 2 de un perpetuo recién listado (idea #18 de 02-DOCS/ideas.md).

Estudio de eventos: la primera vela diaria del perpetuo es el día 1 del listado (la misma convención de
`bt.universo --listados`). La señal sale en el cierre de esa vela y el motor entra CORTO en la apertura
del día 2. Sólo hay una señal por símbolo: la de la primera vela. El resto (qué símbolos y qué días
cuentan) lo decide `universo.listados` de la spec; la salida es el stop o el timeout de la spec.

Stop: `stop_pct` × el cierre del día 1 por encima de la entrada (amplio a propósito: los listados son muy
volátiles y un stop en ATR no existe todavía con una sola vela). No usa ningún dato posterior al día 1.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def senales(df: pd.DataFrame, stop_pct: float = 0.25) -> pd.DataFrame:
    direccion = np.zeros(len(df), dtype=int)
    if len(df):
        direccion[0] = -1
    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = stop_pct * df["close"]
    return out
