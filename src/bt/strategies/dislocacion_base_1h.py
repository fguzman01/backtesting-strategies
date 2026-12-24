"""Dislocación de la base perpetuo–spot en 1h (idea #46, familia base perpetuo–spot).

El df trae `premio_close` (`premiumIndexKlines` 1h, `universo.datos: [premio]`): la base perpetuo − spot al
cierre de cada vela de 1h. Reglas (datos hasta el cierre de `t`; entrada en la apertura de t+1):

- `pP` = fracción de las `ventana` observaciones ANTERIORES de `premio_close` que son <= a la de `t` (la vela
  actual no entra en su propia referencia; ventana completa, 720 = 30 × 24 velas de 1h).
- LARGO si `pP <= pct_bajo` (el perpetuo cotiza muy por debajo del spot: liquidación forzada de largos).
- CORTO si `pP >= pct_alto` (el perpetuo cotiza muy por encima del spot).
- Stop inicial a `stop_atr` × ATR; sin objetivo ni trailing: sale el stop o el timeout de la spec.
Sin `premio_close`, sin ATR o sin historia completa no hay señal. Sin la columna falla con KeyError.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bt.indicadores import atr
from bt.strategies.ticket_grande import _percentil


def senales(
    df: pd.DataFrame, ventana: int = 720, pct_bajo: float = 0.02, pct_alto: float = 0.98,
    atr_n: int = 14, stop_atr: float = 2.0,
) -> pd.DataFrame:
    a = atr(df, atr_n)
    pp = _percentil(df["premio_close"], ventana)
    direccion = np.where((pp <= pct_bajo).fillna(False), 1, np.where((pp >= pct_alto).fillna(False), -1, 0))
    direccion = direccion.astype(int)
    direccion[(a.isna() | pp.isna()).to_numpy()] = 0

    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = stop_atr * a
    return out
