"""Flujo neto de tomadores sostenido 3 días (idea #39, familia flujo de tomadores por vela).

El df trae `volume` y `taker_buy_base` (volumen comprado por tomadores) de las velas 1d (#142). Reglas (todo
con datos hasta el cierre de `t`; entrada en la apertura de t+1):

- `f` = (2·`taker_buy_base` − `volume`) / `volume` de cada vela (flujo neto normalizado, en [-1, 1]).
- `N` = suma de `f` de las últimas `dias` velas (incluida `t`).
- `pN` = fracción de los `ventana` valores ANTERIORES de `N` que son <= al de `t`.
- LARGO si `pN >= pct`; CORTO si `pN <= 1 - pct`.
- Stop inicial a `stop_atr` × ATR; sin objetivo ni trailing: sale el stop o el timeout de la spec.
Sin `taker_buy_base` (NaN) o sin historia suficiente no hay señal. Si la columna no existe falla con KeyError:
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
    df: pd.DataFrame, dias: int = 3, ventana: int = 90, pct: float = 0.9,
    atr_n: int = 14, stop_atr: float = 2.0,
) -> pd.DataFrame:
    a = atr(df, atr_n)
    vol = df["volume"].where(df["volume"] > 0)
    f = (2.0 * df["taker_buy_base"] - vol) / vol
    n = f.rolling(dias, min_periods=dias).sum()
    pn = _percentil(n, ventana)

    largo = pn >= pct
    corto = pn <= 1.0 - pct
    direccion = np.where(largo, 1, np.where(corto, -1, 0)).astype(int)
    direccion[(a.isna() | pn.isna()).to_numpy()] = 0

    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = stop_atr * a
    return out
