"""Dominancia de BTC en el volumen (idea #43, familia régimen de mercado: huida a calidad).

En el cierre diario `t`: `D` = `quote_volume` de `referencia` (BTCUSDT) / suma del `quote_volume` de los
símbolos vigentes del universo en el mes de `t` (BTC incluido en la suma; sólo los que tienen vela ese día).
`pD` = fracción de los `ventana` valores ANTERIORES de `D` que son <= al de `t` (la vela actual no entra en
su propia referencia; la ventana tiene que estar completa). Si `pD >= pct`: CORTO a cada símbolo vigente
excepto la referencia, con stop a `stop_atr` × ATR(`atr_n`) de cada uno; sin objetivo ni trailing: sale el
stop o el timeout de la spec. Sin señal si `pD < pct`, sin la referencia, sin ATR o con menos de 4 alts
vigentes. Datos hasta el cierre de `t`; la entrada es en la apertura de `t+1` (la hace el motor).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bt.indicadores import atr
from bt.strategies.ticket_grande import _percentil

CORTE_TRANSVERSAL = True
MIN_ALTS = 4


def senales_corte(
    velas: dict[str, pd.DataFrame], miembros: dict[str, list[str]] | None = None,
    ventana: int = 90, pct: float = 0.9, referencia: str = "BTCUSDT", atr_n: int = 14, stop_atr: float = 2.0,
) -> dict[str, pd.DataFrame]:
    simbolos = sorted(velas)
    idx = pd.DataFrame({s: velas[s]["close"] for s in simbolos}).index
    qv = pd.DataFrame({s: velas[s]["quote_volume"] for s in simbolos})
    atrs = pd.DataFrame(
        {s: atr(velas[s].dropna(subset=["close"]), atr_n).reindex(idx) for s in simbolos}
    )
    if miembros is not None:
        mes = idx.strftime("%Y-%m")
        vigente = pd.DataFrame({s: np.isin(mes, list(miembros.get(s, ()))) for s in simbolos}, index=idx)
    else:
        vigente = pd.DataFrame(True, index=idx, columns=simbolos)

    qv_v = qv.where(vigente)
    if referencia in velas:
        total = qv_v.sum(axis=1, min_count=1)
        d = qv_v[referencia] / total.where(total > 0)
        pd_ = _percentil(d, ventana)
        alto = (pd_ >= pct).fillna(False).to_numpy()
    else:  # sin referencia no hay señal
        alto = np.zeros(len(idx), dtype=bool)

    alts = [s for s in simbolos if s != referencia]
    n_alts = (vigente[alts] & qv[alts].notna() & atrs[alts].notna()).sum(axis=1).to_numpy() if alts else 0
    hay = alto & (n_alts >= MIN_ALTS)

    out = {}
    for s in simbolos:
        if s == referencia:
            corto = np.zeros(len(idx), dtype=bool)
        else:
            corto = hay & vigente[s].to_numpy() & atrs[s].notna().to_numpy() & qv[s].notna().to_numpy()
        sen = pd.DataFrame(index=idx)
        sen["direccion"] = np.where(corto, -1, 0).astype(int)
        sen["riesgo"] = stop_atr * atrs[s]
        out[s] = sen
    return out
