"""Frenesí minorista agotado (idea #41, familia flujo de tomadores por vela).

El df trae `quote_volume` y `trades` de las velas 1d (#142). Reglas (datos hasta el cierre de `t`; entrada en la
apertura de t+1):

- `K` = `quote_volume` / `trades` (dólares por operación).
- `pK` = fracción de los `ventana` valores ANTERIORES de `K` que son <= al de `t` (la vela actual no entra en su
  propia referencia).
- CORTO si `pK <= pct` (muchísimas operaciones chicas) y el retorno del día (cierre/apertura − 1) es
  >= `salto_atr` × ATR(`atr_n`) / cierre. Sólo el lado corto: no hay largo espejo.
- Stop inicial a `stop_atr` × ATR; sin objetivo ni trailing: sale el stop o el timeout de la spec.
Sin `trades` (NaN o 0), sin ATR o sin historia suficiente no hay señal. Sin las columnas falla con KeyError.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bt.indicadores import atr
from bt.strategies.ticket_grande import _percentil


def senales(
    df: pd.DataFrame, ventana: int = 30, pct: float = 0.1, salto_atr: float = 1.0, atr_n: int = 14,
    stop_atr: float = 2.0,
) -> pd.DataFrame:
    a = atr(df, atr_n)
    k = df["quote_volume"] / df["trades"].where(df["trades"] > 0)
    pk = _percentil(k, ventana)
    ret = df["close"] / df["open"] - 1.0
    evento = (pk <= pct) & (ret >= salto_atr * a / df["close"])
    direccion = np.where(evento.fillna(False), -1, 0).astype(int)
    direccion[(a.isna() | pk.isna()).to_numpy()] = 0

    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = stop_atr * a
    return out
