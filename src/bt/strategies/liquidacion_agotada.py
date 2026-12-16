"""Liquidación forzada agotada (idea #36, familia posicionamiento).

El df trae las columnas `m_*` (`universo.datos: [metricas]`): la última foto de métricas publicada hasta el
CIERRE de cada vela (`bt.data.metricas_alineadas`). Reglas (todo con datos hasta el cierre de `t`; entrada en
la apertura de t+1):

- `dOI` = log(`m_sum_open_interest`[t] / `m_sum_open_interest`[t-1]) (open interest en unidades del activo).
- `pO` = fracción de los `ventana` valores ANTERIORES de `dOI` que son <= al de `t` (la vela actual no entra
  en su propia referencia).
- Si `pO <= pct` (el open interest se desarma) y `close - open <= -mov_atr * ATR`: LARGO; si `pO <= pct` y
  `close - open >= +mov_atr * ATR`: CORTO. (Movimiento en precio; equivale al retorno del día en ATR.)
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
    df: pd.DataFrame, ventana: int = 30, pct: float = 0.1, mov_atr: float = 1.0,
    atr_n: int = 14, stop_atr: float = 2.0,
) -> pd.DataFrame:
    a = atr(df, atr_n)
    oi = df["m_sum_open_interest"].where(df["m_sum_open_interest"] > 0)
    d_oi = np.log(oi / oi.shift(1))
    po = _percentil(d_oi, ventana)
    mov = df["close"] - df["open"]

    desarma = po <= pct
    largo = desarma & (mov <= -mov_atr * a)
    corto = desarma & (mov >= mov_atr * a)
    direccion = np.where(largo, 1, np.where(corto, -1, 0)).astype(int)
    direccion[(a.isna() | po.isna()).to_numpy()] = 0

    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = stop_atr * a
    return out
