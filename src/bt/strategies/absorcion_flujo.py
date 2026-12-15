"""Absorción del flujo agresivo (idea #30, familia posicionamiento).

El df trae `md_log_taker_media` y `md_n_filas` (`universo.datos: [metricas_dia]`, #152): media del
log de la razón largo/corto de tomadores de las filas de métricas publicadas dentro del día de la vela
(cierre − 24 h, cierre]. Todo con datos hasta el cierre de `t`; entrada en la apertura de t+1.

- `F` = `md_log_taker_media`, válido sólo si `md_n_filas >= min_filas` (el día con pocas filas se descarta,
  no se rellena). `pF` = fracción de las `ventana` velas ANTERIORES con `F` <= al de `t`
  (la vela actual no entra en su propia referencia).
- LARGO si `pF <= 1 - pct` (venta agresiva extrema) y el retorno del día (cierre/apertura − 1) es >= 0.
- CORTO si `pF >= pct` (compra agresiva extrema) y el retorno del día es <= 0.
- Stop inicial a `stop_atr` × ATR; sin objetivo ni trailing: sale el stop o el timeout de la spec.
Sin datos (NaN), con pocas filas o sin historia completa de la ventana no hay señal.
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
    df: pd.DataFrame, ventana: int = 30, pct: float = 0.9, min_filas: int = 144,
    atr_n: int = 14, stop_atr: float = 2.0,
) -> pd.DataFrame:
    a = atr(df, atr_n)
    f = df["md_log_taker_media"].where(df["md_n_filas"] >= min_filas)
    pf = _percentil(f, ventana)
    ret = df["close"] / df["open"] - 1.0

    largo = (pf <= 1.0 - pct) & (ret >= 0)
    corto = (pf >= pct) & (ret <= 0)
    direccion = np.where(largo, 1, np.where(corto, -1, 0)).astype(int)
    direccion[(a.isna() | pf.isna()).to_numpy()] = 0

    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = stop_atr * a
    return out
