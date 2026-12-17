"""Los grandes cambian de lado (idea #37, familia posicionamiento).

El df trae las columnas `m_*` (`universo.datos: [metricas]`): la última foto de métricas publicada hasta el
CIERRE de cada vela (`bt.data.metricas_alineadas`). Reglas (todo con datos hasta el cierre de `t`; entrada en
la apertura de t+1):

- `dT` = log(`m_sum_toptrader_long_short_ratio`[t] / `m_sum_toptrader_long_short_ratio`[t - dias]).
- `pDT` = fracción de los `ventana` valores ANTERIORES de `dT` que son <= al de `t` (la vela actual no entra
  en su propia referencia).
- LARGO si `pDT >= pct`; CORTO si `pDT <= 1 - pct`.
- Stop inicial a `stop_atr` × ATR; sin objetivo ni trailing: sale el stop o el timeout de la spec.
Sin métricas (NaN, razón <= 0) o sin historia suficiente no hay señal.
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
    df: pd.DataFrame, dias: int = 3, ventana: int = 30, pct: float = 0.9,
    atr_n: int = 14, stop_atr: float = 2.0,
) -> pd.DataFrame:
    a = atr(df, atr_n)
    r = df["m_sum_toptrader_long_short_ratio"].where(df["m_sum_toptrader_long_short_ratio"] > 0)
    dt = np.log(r / r.shift(dias))
    pdt = _percentil(dt, ventana)

    largo = pdt >= pct
    corto = pdt <= 1.0 - pct
    direccion = np.where(largo, 1, np.where(corto, -1, 0)).astype(int)
    direccion[(a.isna() | pdt.isna()).to_numpy()] = 0

    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = stop_atr * a
    return out
