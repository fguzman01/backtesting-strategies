"""Idea #33: base perpetuo–spot transversal (spec 2026-12-18-base-transversal-1d), con los params de la spec."""
import numpy as np
import pandas as pd

from bt import run
from bt.checks import chequear_lookahead_corte
from bt.engine import Config
from bt.strategies import base_transversal

IDX = pd.date_range("2024-01-01", periods=80, freq="1D", tz="UTC", name="time")
PARAMS = dict(k=3, atr_n=14, stop_atr=2.0)


def _df(cierres, premio):
    c = np.asarray(cierres, dtype=float)
    o = np.concatenate([[c[0]], c[:-1]])
    return pd.DataFrame(
        {"open": o, "high": np.maximum(o, c) * 1.005, "low": np.minimum(o, c) * 0.995, "close": c,
         "volume": 1.0, "premio_close": premio},
        index=IDX,
    )


def _universo(n_sim=8):
    """S0 tiene la base más alta, S7 la más baja (precios con el mismo drift)."""
    out = {}
    for i in range(n_sim):
        c = 100 * np.cumprod(np.full(len(IDX), 1.001))
        out[f"S{i}"] = _df(c, np.full(len(IDX), 0.001 * (n_sim - i)))
    return out


def _aleatorio(n_sim=8, seed=3):
    rng = np.random.default_rng(seed)
    return {
        f"S{i}": _df(100 * np.exp(np.cumsum(rng.normal(0, 0.02, len(IDX)))), rng.normal(0, 0.001, len(IDX)))
        for i in range(n_sim)
    }


def test_sin_lookahead_con_los_params_de_la_spec():
    assert chequear_lookahead_corte(base_transversal.senales_corte, _aleatorio(), **PARAMS) == []


def test_largo_los_k_de_mayor_base_y_corto_los_k_de_menor_base():
    sen = base_transversal.senales_corte(run.alinear(_universo()), **PARAMS)
    fila = {s: d["direccion"].iloc[40] for s, d in sen.items()}
    assert [fila[f"S{i}"] for i in range(8)] == [1, 1, 1, 0, 0, -1, -1, -1]


def test_sin_atr_no_hay_senal_y_el_riesgo_es_multiplo_del_atr():
    sen = base_transversal.senales_corte(run.alinear(_universo()), **PARAMS)
    assert all((d["direccion"].iloc[:10] == 0).all() for d in sen.values())
    assert sen["S0"]["riesgo"].iloc[40] > 0


def test_base_faltante_no_rankea_y_sin_2k_no_hay_corte():
    u = _universo()
    u["S0"]["premio_close"] = np.nan
    sen = base_transversal.senales_corte(run.alinear(u), **PARAMS)
    assert (sen["S0"]["direccion"] == 0).all()
    assert sen["S1"]["direccion"].iloc[40] == 1
    chico = {s: d for s, d in _universo(5).items()}  # 5 < 2k
    sen = base_transversal.senales_corte(run.alinear(chico), **PARAMS)
    assert all((d["direccion"] == 0).all() for d in sen.values())


def test_simbolo_fuera_del_universo_no_rankea():
    meses = ["2024-01", "2024-02", "2024-03"]
    miembros = {f"S{i}": meses for i in range(8)}
    miembros["S0"] = ["2024-01"]
    sen = base_transversal.senales_corte(run.alinear(_universo()), miembros, **PARAMS)
    mar = sen["S0"].index >= "2024-03-01"
    assert (sen["S0"]["direccion"][mar] == 0).all()


def test_flujo_completo_entra_en_t_mas_1():
    r = run.correr_corte("base_transversal", _universo(), intervalo="1d", cfg=Config(), params=PARAMS)
    t = r["S0"].trades["conservador"][0]
    assert t.direccion == 1
    assert r["S3"].trades["conservador"] == []
