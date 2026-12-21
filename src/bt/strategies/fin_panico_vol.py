"""Fin del pánico de volatilidad (idea #47, familia régimen de mercado: volatilidad).

Datos hasta el cierre de `t`; entrada en la apertura de t+1 (la hace el motor):

- `v` = ATR(`corta`) / ATR(`larga`) de las velas diarias.
- `umbral_p` en `t` = percentil `pct` de los `ventana` valores ANTERIORES de `v` (la vela actual no entra en su
  propia referencia; la ventana tiene que estar completa).
- LARGO si en alguna de las últimas `mirar` velas (la de `t` incluida) `v >= umbral_p` de ESA vela (hubo pánico)
  **y** hoy `v <= umbral` (la volatilidad corta ya volvió bajo la larga). Sólo largo; no usa el retorno.
- Stop inicial a `stop_atr` × ATR(`atr_n`); sin objetivo ni trailing: sale el stop o el timeout de la spec.
Sin historia suficiente o sin ATR no hay señal.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bt.indicadores import atr


def senales(
    df: pd.DataFrame, corta: int = 7, larga: int = 30, ventana: int = 180, pct: float = 0.9, mirar: int = 10,
    umbral: float = 1.0, atr_n: int = 14, stop_atr: float = 2.0,
) -> pd.DataFrame:
    a = atr(df, atr_n)
    v = atr(df, corta) / atr(df, larga)
    x = v.to_numpy(float)
    p = np.full(len(x), np.nan)
    for i in range(ventana, len(x)):
        ref = x[i - ventana : i]
        if not np.isnan(ref).any():
            p[i] = np.quantile(ref, pct)
    panico = pd.Series(x >= p, index=df.index).where(~np.isnan(p))  # NaN sin referencia
    hubo = panico.fillna(0.0).astype(float).rolling(mirar, min_periods=mirar).max() > 0
    listo = pd.Series(~np.isnan(p), index=df.index).rolling(mirar, min_periods=mirar).min() > 0
    evento = hubo & listo & (v <= umbral)
    direccion = np.where(evento.fillna(False), 1, 0).astype(int)
    direccion[(a.isna() | v.isna()).to_numpy()] = 0

    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = stop_atr * a
    return out
