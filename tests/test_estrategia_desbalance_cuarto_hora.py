"""Idea #34: desbalance de apertura de cuarto de hora (spec 2026-12-23-desbalance-cuarto-hora-15m)."""
import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.strategies import desbalance_cuarto_hora

PARAMS = dict(ventana=720, pct_alto=0.9, pct_bajo=0.1, atr_n=14, stop_atr=1.5)
N = 24 * 4 * 60  # 60 días de velas de 15m: 1440 horas > ventana de 720


def _df(n=N, seed=3):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 0.1, n))
    o = np.concatenate([[c[0]], c[:-1]])
    df = pd.DataFrame({"open": o, "close": c})
    df["high"] = np.maximum(o, c) + 0.1
    df["low"] = np.minimum(o, c) - 0.1
    df["volume"] = 100.0
    df["taker_buy_base"] = 50.0 + rng.uniform(-5, 5, n)
    df.index = pd.date_range("2024-01-01", periods=n, freq="15min", tz="UTC", name="time")
    return df


def _flujo(df, i, tb):
    df.iloc[i, df.columns.get_loc("taker_buy_base")] = tb


def test_sin_lookahead():
    df = _df(24 * 4 * 40)
    assert chequear_lookahead(desbalance_cuarto_hora.senales, df, ventana=200, pct_alto=0.9, pct_bajo=0.1) == []
    assert chequear_lookahead(desbalance_cuarto_hora.senales, df, **PARAMS) == []


def test_largo_con_compra_agresiva_extrema_en_la_vela_00():
    df = _df()
    i = 24 * 4 * 50  # minuto 00
    assert df.index[i].minute == 0
    _flujo(df, i, 95.0)
    s = desbalance_cuarto_hora.senales(df, **PARAMS)
    assert s["direccion"].iloc[i] == 1
    assert s["riesgo"].iloc[i] > 0


def test_corto_con_venta_agresiva_extrema_en_la_vela_00():
    df = _df()
    i = 24 * 4 * 50
    _flujo(df, i, 5.0)
    assert desbalance_cuarto_hora.senales(df, **PARAMS)["direccion"].iloc[i] == -1


def test_solo_la_vela_de_minuto_00_genera_senal():
    df = _df()
    i = 24 * 4 * 50 + 1  # minuto 15
    _flujo(df, i, 95.0)
    s = desbalance_cuarto_hora.senales(df, **PARAMS)
    assert s["direccion"].iloc[i] == 0
    assert s["direccion"].iloc[24 * 4 * 50] == 0  # la 00 de al lado, normal


def test_sin_historia_o_volumen_cero_no_hay_senal():
    df = _df(24 * 4 * 10)  # 240 horas < 720
    _flujo(df, 24 * 4 * 8, 95.0)
    assert (desbalance_cuarto_hora.senales(df, **PARAMS)["direccion"] == 0).all()
    df = _df()
    i = 24 * 4 * 50
    _flujo(df, i, 95.0)
    df.iloc[i, df.columns.get_loc("volume")] = 0.0
    assert desbalance_cuarto_hora.senales(df, **PARAMS)["direccion"].iloc[i] == 0
