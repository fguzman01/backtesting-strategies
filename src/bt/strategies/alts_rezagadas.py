"""Alts que se rezagan en la caída de BTC (idea #38, familia régimen de mercado).

Evento: la vela diaria `t` de `referencia` (BTCUSDT) cae `evento_atr` × ATR(`atr_n`) o más, es decir
cierre/apertura − 1 <= −evento_atr × ATR(t) / cierre(t). Sólo en esos días hay señal. Entre los
símbolos vigentes del universo (miembros del top en el mes de `t`, con vela en `t` y ATR), sin la
referencia, se CORTAN los `k` de mayor retorno del día (cierre/apertura − 1): los que menos cayeron.
Hace falta un mínimo de `2k` alts vigentes. Todo con datos hasta el cierre de `t`; la entrada es en la
apertura de `t+1` (la hace el motor). Stop a `stop_atr` × ATR de cada alt; sin objetivo ni trailing:
sale el stop o el timeout de la spec. Sin la referencia o sin ATR de BTC no hay evento.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bt.indicadores import atr

CORTE_TRANSVERSAL = True


def senales_corte(
    velas: dict[str, pd.DataFrame], miembros: dict[str, list[str]] | None = None,
    k: int = 3, evento_atr: float = 2.0, referencia: str = "BTCUSDT", atr_n: int = 14, stop_atr: float = 2.0,
) -> dict[str, pd.DataFrame]:
    simbolos = sorted(velas)
    idx = pd.DataFrame({s: velas[s]["close"] for s in simbolos}).index
    cierre = pd.DataFrame({s: velas[s]["close"] for s in simbolos})
    abre = pd.DataFrame({s: velas[s]["open"] for s in simbolos})
    ret = cierre / abre - 1.0
    atrs = pd.DataFrame(
        {s: atr(velas[s].dropna(subset=["close"]), atr_n).reindex(idx) for s in simbolos}
    )

    if referencia in velas:
        evento = (ret[referencia] <= -evento_atr * atrs[referencia] / cierre[referencia]).fillna(False)
    else:  # sin referencia no hay evento: ninguna señal
        evento = pd.Series(False, index=idx)

    cand = ret.where(atrs.notna())  # sin ATR no hay stop: no entra ni rankea
    cand = cand.drop(columns=[referencia], errors="ignore")
    if miembros is not None:
        mes = idx.strftime("%Y-%m")
        vigente = pd.DataFrame({s: np.isin(mes, list(miembros.get(s, ()))) for s in cand.columns}, index=idx)
        cand = cand.where(vigente)
    orden = cand.rank(axis=1, ascending=False, method="first")  # 1 = mayor retorno; desempate alfabético
    n = cand.notna().sum(axis=1)
    hay_corte = evento.to_numpy() & (n >= 2 * k).to_numpy()

    out = {}
    for s in simbolos:
        if s in cand.columns:
            corto = hay_corte & (orden[s] <= k).to_numpy()
        else:
            corto = np.zeros(len(idx), dtype=bool)
        sen = pd.DataFrame(index=idx)
        sen["direccion"] = np.where(corto, -1, 0).astype(int)
        sen["riesgo"] = stop_atr * atrs[s]
        out[s] = sen
    return out
