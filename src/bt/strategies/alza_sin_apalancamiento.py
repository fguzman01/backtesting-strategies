"""Alzas y caídas sin apalancamiento (idea #42, familia base perpetuo–spot).

El df trae `premio_close` (`premiumIndexKlines` 1d, `universo.datos: [premio]`): la base perpetuo − spot al
cierre del día. Reglas (datos hasta el cierre de `t`; entrada en la apertura de t+1):

- `pP` = fracción de los `ventana` valores ANTERIORES de `premio_close` que son <= al de `t` (la vela actual no
  entra en su propia referencia; ventana completa).
- LARGO si el retorno del día (cierre/apertura − 1) es >= `salto_atr` × ATR/cierre y `pP <= pct_bajo`
  (subió pero el perpetuo cotiza barato: lo compró el spot, no el apalancamiento).
- CORTO si el retorno es <= −`salto_atr` × ATR/cierre y `pP >= pct_alto` (cayó pero los largos apalancados
  siguen pagando prima: queda posicionamiento por desarmar).
- Stop inicial a `stop_atr` × ATR; sin objetivo ni trailing: sale el stop o el timeout de la spec.
Sin `premio_close`, sin ATR o sin historia completa no hay señal. Sin la columna falla con KeyError.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bt.indicadores import atr
from bt.strategies.ticket_grande import _percentil


def senales(
    df: pd.DataFrame, ventana: int = 30, pct_bajo: float = 0.2, pct_alto: float = 0.8,
    salto_atr: float = 1.0, atr_n: int = 14, stop_atr: float = 2.0,
) -> pd.DataFrame:
    a = atr(df, atr_n)
    pp = _percentil(df["premio_close"], ventana)
    ret = df["close"] / df["open"] - 1.0
    umbral = salto_atr * a / df["close"]
    largo = (ret >= umbral) & (pp <= pct_bajo)
    corto = (ret <= -umbral) & (pp >= pct_alto)
    direccion = np.where(largo.fillna(False), 1, np.where(corto.fillna(False), -1, 0)).astype(int)
    direccion[(a.isna() | pp.isna()).to_numpy()] = 0

    out = pd.DataFrame(index=df.index)
    out["direccion"] = direccion
    out["riesgo"] = stop_atr * a
    return out
