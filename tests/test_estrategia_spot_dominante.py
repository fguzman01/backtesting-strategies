"""Idea #32: spot dominante (spec 2026-12-10-spot-dominante-1d), con los params de la spec."""
import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.strategies import spot_dominante

PARAMS = dict(ventana=30, pct=0.9, atr_n=14, stop_atr=2.0)


def _df(n=120, seed=4):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 1.0, n))
    o = np.concatenate([[c[0]], c[:-1]])
    df = pd.DataFrame({"open": o, "close": c})
    df["high"] = np.maximum(o, c) + 0.5
    df["low"] = np.minimum(o, c) - 0.5
    df["volume"] = rng.uniform(90, 110, n)
    df["spot_volume"] = df["volume"] * rng.uniform(0.9, 1.1, n)
    df.index = pd.date_range("2024-01-01", periods=n, freq="1D", tz="UTC", name="time")
    return df


def test_sin_lookahead():
    df = _df()
    assert chequear_lookahead(spot_dominante.senales, df, **PARAMS) == []
    assert chequear_lookahead(spot_dominante.senales, df, pct=0.8, ventana=20) == []


def _plano(n=100):
    df = _df(n)
    df["open"] = 100.0
    df["close"] = 100.0
    df["high"] = 101.0
    df["low"] = 99.0
    df["volume"] = 100.0
    df["spot_volume"] = 100.0
    return df


def test_largo_y_corto_segun_el_signo_del_dia_con_spot_dominante():
    for signo in (1, -1):
        df = _plano()
        i = 80
        df.iloc[i, df.columns.get_loc("close")] = 100.0 + signo * 2.0
        df.iloc[i, df.columns.get_loc("spot_volume")] = 400.0
        s = spot_dominante.senales(df, **PARAMS)
        assert s["direccion"].iloc[i] == signo
        assert (s["direccion"].drop(df.index[i]) == 0).all()
        assert s["riesgo"].iloc[i] > 0


def test_spot_normal_o_dia_sin_retorno_no_opera():
    df = _plano()
    df.iloc[80, df.columns.get_loc("close")] = 102.0  # mueve pero el spot es el de siempre
    assert (spot_dominante.senales(df, **PARAMS)["direccion"] == 0).all()
    df = _plano()
    df.iloc[80, df.columns.get_loc("spot_volume")] = 400.0  # spot alto pero retorno 0
    assert (spot_dominante.senales(df, **PARAMS)["direccion"] == 0).all()


def test_sin_spot_o_sin_historia_no_hay_senal():
    df = _plano()
    df.iloc[80, df.columns.get_loc("close")] = 102.0
    df.iloc[80, df.columns.get_loc("spot_volume")] = np.nan
    assert (spot_dominante.senales(df, **PARAMS)["direccion"] == 0).all()
    df = _plano(25)
    df.iloc[20, df.columns.get_loc("close")] = 102.0
    df.iloc[20, df.columns.get_loc("spot_volume")] = 400.0
    assert (spot_dominante.senales(df, **PARAMS)["direccion"] == 0).all()
