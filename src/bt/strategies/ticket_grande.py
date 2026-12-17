"""Ticket promedio alto = dinero grande (idea #40, familia flujo de tomadores por vela).

El df trae `quote_volume` y `trades` de las velas 1d (#142). Reglas (todo con datos hasta el cierre de `t`;
entrada en la apertura de t+1):

- `K` = `quote_volume` / `trades` (dólares por operación).
- `pK` = fracción de los `ventana` valores ANTERIORES de `K` que son <= al de `t` (la vela actual no entra
  en su propia referencia).
- Si `pK >= pct`: LARGO si `close > open`, CORTO si `close < open`. Vela plana (`close == open`): sin señal.
- Stop inicial a `stop_atr` × ATR; sin objetivo ni trailing: sale el stop o el timeout de la spec.
Sin `trades` (NaN o 0) o sin historia suficiente no hay señal. Si las columnas no existen falla con KeyError:
la caché de velas es anterior a #142 y hay que rebajarla.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bt.indicadores import atr


def _percentil(x: pd.Series, ventana: int) -> pd.Series:
    """Fracción de las `ventana` observaciones anteriores que son <= a la actual (NaN sin historia completa)."""
    v = x.to_numpy(float)
    out = np.full(len(v), np.nan)
    for i in range(ventana, len(v)):
        ref = v[i - ventana : i]
        if np.isnan(v[i]) or np.isnan(ref).any():
            continue
        out[i] = float((ref <= v[i]).mean())
    return pd.Series(out, index=x.index)


def senales(
    df: pd.DataFrame, ventana: int = 30, pct: float = 0.9, atr_n: int = 14, stop_atr: float = 2.0,
) -> pd.DataFrame:
    a = atr(df, atr_n)
    k = df["quote_volume"] / df["trades"].where(df["trades"] > 0)
    pk = _percentil(k, ventana)

    sube = df["close"] > df["open"]
    baja = df["close"] < df["open"]
    alto = pk >= pct
    direccion = np.where(alto & sube, 1, np.where(alto & baja, -1, 0)).astype(int)
    direccion[(a.isna() | pk.isna()).to_numpy()] = 0

    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = stop_atr * a
    return out
