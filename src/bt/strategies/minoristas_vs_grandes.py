"""Minoristas contra traders grandes (idea #29, familia posicionamiento).

El df trae las columnas `m_*` (`universo.datos: [metricas]`, #145): la última foto de métricas publicada
hasta el CIERRE de cada vela (`bt.data.metricas_alineadas`). Reglas (todo con datos hasta el cierre de
`t`; entrada en la apertura de t+1):

- `G` = `m_count_long_short_ratio` (todas las cuentas); `T` = `m_sum_toptrader_long_short_ratio`
  (posiciones de los traders grandes).
- `pG`, `pT` = fracción de las `ventana` velas ANTERIORES cuyo valor es <= al de `t` (la vela actual
  no entra en su propia referencia).
- CORTO si `pG >= pct_alto` y `pT <= pct_medio`; LARGO si `pG <= 1 - pct_alto` y `pT >= pct_medio`.
- Stop inicial a `stop_atr` × ATR; sin objetivo ni trailing: sale el stop o el timeout de la spec.
Sin métricas (NaN) o sin historia suficiente no hay señal.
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
    df: pd.DataFrame, ventana: int = 30, pct_alto: float = 0.9, pct_medio: float = 0.5,
    atr_n: int = 14, stop_atr: float = 2.0,
) -> pd.DataFrame:
    a = atr(df, atr_n)
    pg = _percentil(df["m_count_long_short_ratio"], ventana)
    pt = _percentil(df["m_sum_toptrader_long_short_ratio"], ventana)

    corto = (pg >= pct_alto) & (pt <= pct_medio)
    largo = (pg <= 1.0 - pct_alto) & (pt >= pct_medio)
    direccion = np.where(largo, 1, np.where(corto, -1, 0)).astype(int)
    direccion[(a.isna() | pg.isna() | pt.isna()).to_numpy()] = 0

    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = stop_atr * a
    return out
