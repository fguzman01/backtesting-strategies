"""Desbalance de apertura de cuarto de hora (idea #34, familia flujo de tomadores por vela).

El df trae velas de 15m con `taker_buy_base` y `volume` (#142). Reglas (datos hasta el cierre de la vela `t`;
entrada en la apertura de t+1):

- Sólo las velas que abren en el minuto 00 de cada hora (la vela 00–15) generan señal.
- `D` = (2·`taker_buy_base` − `volume`) / `volume` de esa vela. `pD` = fracción de los `ventana` valores
  ANTERIORES de `D` (de las velas de minuto 00) que son <= al de `t` (la actual no entra en su referencia;
  ventana completa). `ventana` = 720 = 30 días × 24 horas.
- `pD >= pct_alto`: LARGO; `pD <= pct_bajo`: CORTO (signo deducido del mecanismo: el desbalance se incorpora
  al precio a lo largo de horas, es continuación; la fuente no se pudo leer).
- Stop inicial a `stop_atr` × ATR(`atr_n`) de 1h, calculado con las velas de 1h COMPLETAS (la hora en curso
  no entra); sin objetivo ni trailing: sale el stop o el timeout de la spec.
Volumen 0, sin ATR o sin historia completa: sin señal. Sin `taker_buy_base` falla con KeyError.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bt.indicadores import atr
from bt.strategies.ticket_grande import _percentil


def _atr_1h_completo(df: pd.DataFrame, atr_n: int) -> pd.Series:
    """ATR de velas de 1h armadas con las de 15m; en cada vela de 15m, el último valor de una hora ya cerrada."""
    h = df[["open", "high", "low", "close"]].resample("1h").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}
    ).dropna()
    a = atr(h, atr_n).shift(1)  # el valor de la hora h-1 se conoce recién al abrir la hora h
    return a.reindex(df.index.floor("1h")).set_axis(df.index)


def senales(
    df: pd.DataFrame, ventana: int = 720, pct_alto: float = 0.9, pct_bajo: float = 0.1,
    atr_n: int = 14, stop_atr: float = 1.5,
) -> pd.DataFrame:
    a = _atr_1h_completo(df, atr_n)
    es_00 = pd.Series(df.index.minute == 0, index=df.index)
    d = (2.0 * df["taker_buy_base"] - df["volume"]) / df["volume"].where(df["volume"] > 0)
    d00 = d[es_00]
    pd00 = _percentil(d00, ventana).reindex(df.index)
    direccion = np.where(pd00 >= pct_alto, 1, np.where(pd00 <= pct_bajo, -1, 0)).astype(int)
    direccion[(a.isna() | pd00.isna()).to_numpy()] = 0

    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = stop_atr * a
    return out
