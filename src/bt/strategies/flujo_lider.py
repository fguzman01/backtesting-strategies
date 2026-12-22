"""El flujo agresivo del líder (BTC) arrastra al resto (idea #48, familia flujo de tomadores por vela).

En el cierre diario `t`: `N` = (2·`taker_buy_base` − `volume`) / `volume` de la vela 1d de `referencia`
(BTCUSDT) y `pN` = fracción de los `ventana` valores ANTERIORES de `N` que son <= al de `t` (la vela actual
no entra en su referencia; ventana completa). Entre las alts vigentes del universo en el mes de `t` (sin la
referencia, con vela y ATR en `t`):
- `pN >= pct_alto`: LARGO a las `k` de MENOR retorno del día (cierre/apertura − 1);
- `pN <= pct_bajo`: CORTO a las `k` de MAYOR retorno del día.
Mínimo `2k` alts. Desempate alfabético. Stop `stop_atr` × ATR(`atr_n`) de cada alt; sin objetivo ni
trailing: sale el stop o el timeout de la spec. Datos hasta el cierre de `t`; la entrada es en la apertura
de `t+1` (la hace el motor). Sin la referencia, sin `taker_buy_base` o con volumen 0 no hay señal.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bt.indicadores import atr
from bt.strategies.ticket_grande import _percentil

CORTE_TRANSVERSAL = True


def senales_corte(
    velas: dict[str, pd.DataFrame], miembros: dict[str, list[str]] | None = None,
    ventana: int = 90, pct_alto: float = 0.9, pct_bajo: float = 0.1, k: int = 5,
    referencia: str = "BTCUSDT", atr_n: int = 14, stop_atr: float = 2.0,
) -> dict[str, pd.DataFrame]:
    simbolos = sorted(velas)
    cierre = pd.DataFrame({s: velas[s]["close"] for s in simbolos})
    idx = cierre.index
    abre = pd.DataFrame({s: velas[s]["open"] for s in simbolos})
    ret = cierre / abre - 1.0
    atrs = pd.DataFrame(
        {s: atr(velas[s].dropna(subset=["close"]), atr_n).reindex(idx) for s in simbolos}
    )

    alto = np.zeros(len(idx), dtype=bool)
    bajo = np.zeros(len(idx), dtype=bool)
    if referencia in velas and "taker_buy_base" in velas[referencia]:
        b = velas[referencia]
        vol = b["volume"].where(b["volume"] > 0)
        n = (2.0 * b["taker_buy_base"] - vol) / vol
        pn = _percentil(n, ventana)
        alto = (pn >= pct_alto).fillna(False).to_numpy()
        bajo = (pn <= pct_bajo).fillna(False).to_numpy()

    cand = ret.where(atrs.notna()).drop(columns=[referencia], errors="ignore")
    if miembros is not None:
        mes = idx.strftime("%Y-%m")
        vigente = pd.DataFrame({s: np.isin(mes, list(miembros.get(s, ()))) for s in cand.columns}, index=idx)
        cand = cand.where(vigente)
    menor = cand.rank(axis=1, ascending=True, method="first")   # 1 = menor retorno
    mayor = cand.rank(axis=1, ascending=False, method="first")  # 1 = mayor retorno
    hay = (cand.notna().sum(axis=1) >= 2 * k).to_numpy()

    out = {}
    for s in simbolos:
        d = np.zeros(len(idx), dtype=int)
        if s in cand.columns:
            d[hay & alto & (menor[s] <= k).to_numpy()] = 1
            d[hay & bajo & (mayor[s] <= k).to_numpy()] = -1
        sen = pd.DataFrame(index=idx)
        sen["direccion"] = d
        sen["riesgo"] = stop_atr * atrs[s]
        out[s] = sen
    return out
