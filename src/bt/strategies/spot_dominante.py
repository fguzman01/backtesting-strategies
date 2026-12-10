"""Movimiento guiado por el contado: continuación cuando el spot pesa mucho más que de costumbre (idea #32).

El df trae las columnas `spot_*` (la vela spot con la misma apertura; `universo.datos: [spot]`, #145).
Reglas (todo con datos hasta el cierre de la vela `t`; entrada en la apertura de t+1):

- `S` = volumen spot / volumen del perpetuo de la vela (ambos en unidades del activo).
- `pS` = percentil de `S[t]` entre las `ventana` velas ANTERIORES (la vela actual no entra en su
  propia referencia). Señal si `pS >= pct`.
- Dirección: la del retorno de la vela (cierre / apertura − 1): largo si > 0, corto si < 0; sin señal si 0.
- Stop inicial a `stop_atr` × ATR; sin objetivo ni trailing: sale el stop o el timeout de la spec.
Sin vela spot (NaN) o sin historia suficiente no hay señal.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bt.indicadores import atr


def senales(
    df: pd.DataFrame, ventana: int = 30, pct: float = 0.9, atr_n: int = 14, stop_atr: float = 2.0,
) -> pd.DataFrame:
    a = atr(df, atr_n)
    vol = df["volume"].where(df["volume"] > 0)
    s = (df["spot_volume"] / vol).replace([np.inf, -np.inf], np.nan)
    ref = s.shift(1).rolling(ventana, min_periods=ventana).quantile(pct)
    alto = s > ref
    ret = df["close"] / df["open"] - 1.0

    direccion = np.where(alto & (ret != 0), np.sign(ret), 0).astype(int)
    direccion[(a.isna() | ref.isna() | s.isna()).to_numpy()] = 0

    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = stop_atr * a
    return out
