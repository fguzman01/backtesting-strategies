"""Idea #48: el flujo del líder arrastra al resto (spec 2026-12-22-flujo-lider-1d), con los params de la spec."""
import numpy as np
import pandas as pd

from bt import run
from bt.checks import chequear_lookahead_corte
from bt.strategies import flujo_lider

IDX = pd.date_range("2024-01-01", periods=160, freq="1D", tz="UTC", name="time")
PARAMS = dict(ventana=90, pct_alto=0.9, pct_bajo=0.1, k=5, referencia="BTCUSDT", atr_n=14, stop_atr=2.0)
DIA = 130
ALTS = [0.03, 0.02, 0.01, 0.005, 0.0, -0.005, -0.01, -0.02, -0.03, -0.04]  # retorno del día DIA


def _df(seed, ret_dia=0.0, taker=0.5):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.001, len(IDX))))
    o = np.concatenate([[c[0]], c[:-1]])
    c[DIA] = o[DIA] * (1 + ret_dia)
    tb = 500.0 + rng.uniform(-20, 20, len(IDX))
    tb[DIA] = 1000.0 * taker
    return pd.DataFrame(
        {"open": o, "high": np.maximum(o, c) * 1.002, "low": np.minimum(o, c) * 0.998, "close": c,
         "volume": 1000.0, "taker_buy_base": tb},
        index=IDX,
    )


def _universo(taker_btc):
    u = {"BTCUSDT": _df(1, taker=taker_btc)}
    for i, r in enumerate(ALTS):
        u[f"A{i}"] = _df(10 + i, ret_dia=r)
    return u


def test_sin_lookahead_con_los_params_de_la_spec():
    assert chequear_lookahead_corte(flujo_lider.senales_corte, _universo(0.9), **PARAMS) == []


def test_flujo_comprador_extremo_compra_las_5_de_menor_retorno():
    sen = flujo_lider.senales_corte(run.alinear(_universo(0.9)), **PARAMS)
    fila = {s: d["direccion"].iloc[DIA] for s, d in sen.items()}
    assert [fila[f"A{i}"] for i in range(5, 10)] == [1] * 5
    assert [fila[f"A{i}"] for i in range(5)] == [0] * 5 and fila["BTCUSDT"] == 0
    assert all(sen[f"A{i}"]["riesgo"].iloc[DIA] > 0 for i in range(10))


def test_flujo_vendedor_extremo_corta_las_5_de_mayor_retorno():
    sen = flujo_lider.senales_corte(run.alinear(_universo(0.1)), **PARAMS)
    fila = {s: d["direccion"].iloc[DIA] for s, d in sen.items()}
    assert [fila[f"A{i}"] for i in range(5)] == [-1] * 5
    assert [fila[f"A{i}"] for i in range(5, 10)] == [0] * 5 and fila["BTCUSDT"] == 0


def test_flujo_neutro_no_senala_ese_dia():
    sen = flujo_lider.senales_corte(run.alinear(_universo(0.5)), **PARAMS)
    assert all(d["direccion"].iloc[DIA] == 0 for d in sen.values())


def test_sin_historia_de_90_cierres_no_hay_senal():
    sen = flujo_lider.senales_corte(run.alinear(_universo(0.9)), **PARAMS)
    assert all(d["direccion"].iloc[:90].eq(0).all() for d in sen.values())


def test_sin_btc_o_con_pocas_alts_no_hay_senal():
    u = _universo(0.9)
    u.pop("BTCUSDT")
    sen = flujo_lider.senales_corte(run.alinear(u), **PARAMS)
    assert all((d["direccion"] == 0).all() for d in sen.values())
    u = _universo(0.9)
    for i in range(5, 10):
        u.pop(f"A{i}")
    sen = flujo_lider.senales_corte(run.alinear(u), **PARAMS)
    assert all((d["direccion"] == 0).all() for d in sen.values())
