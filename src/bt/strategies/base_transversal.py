"""Base perpetuo–spot en corte transversal diario (idea #33, familia base perpetuo–spot).

El df trae `premio_close` (`premiumIndexKlines` 1d, `universo.datos: [premio]`): la base (perpetuo − índice
spot) / índice al cierre de la vela diaria. Cada vela `t`, entre los símbolos vigentes del universo
(miembros del top en el mes de `t`, con vela, `premio_close` y ATR en `t`) se ordena por esa base: LARGO los `k`
de mayor base y CORTO los `k` de menor (sólo si hay al menos `2k` símbolos). Sólo usa datos hasta el cierre de
`t`; la entrada es en la apertura de `t+1` (la hace el motor). Stop a `stop_atr` × ATR; sin objetivo ni
trailing: sale el stop o el timeout de la spec. Sin la columna `premio_close` falla con KeyError.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bt.indicadores import atr

CORTE_TRANSVERSAL = True


def senales_corte(
    velas: dict[str, pd.DataFrame], miembros: dict[str, list[str]] | None = None,
    k: int = 3, atr_n: int = 14, stop_atr: float = 2.0,
) -> dict[str, pd.DataFrame]:
    simbolos = sorted(velas)
    idx = pd.DataFrame({s: velas[s]["close"] for s in simbolos}).index
    base = pd.DataFrame({s: velas[s]["premio_close"] for s in simbolos}).reindex(idx)
    atrs = pd.DataFrame(
        {s: atr(velas[s].dropna(subset=["close"]), atr_n).reindex(idx) for s in simbolos}
    )
    base = base.where(atrs.notna())  # sin ATR no hay stop: no entra ni rankea
    if miembros is not None:
        mes = idx.strftime("%Y-%m")
        vigente = pd.DataFrame({s: np.isin(mes, list(miembros.get(s, ()))) for s in simbolos}, index=idx)
        base = base.where(vigente)
    orden = base.rank(axis=1, method="first")  # 1 = menor base; desempate alfabético: determinista
    n = base.notna().sum(axis=1)
    hay_corte = n >= 2 * k
    out = {}
    for s in simbolos:
        largo = hay_corte & (orden[s] > n - k)
        corto = hay_corte & (orden[s] <= k)
        sen = pd.DataFrame(index=idx)
        sen["direccion"] = np.where(largo, 1, np.where(corto, -1, 0)).astype(int)
        sen["riesgo"] = stop_atr * atrs[s]
        out[s] = sen
    return out
