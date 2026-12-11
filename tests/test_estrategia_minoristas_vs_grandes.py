"""Idea #29: minoristas contra traders grandes (spec 2026-12-11-minoristas-vs-grandes-1d), con los params de la spec."""
import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.strategies import minoristas_vs_grandes

PARAMS = dict(ventana=30, pct_alto=0.9, pct_medio=0.5, atr_n=14, stop_atr=2.0)
G, T = "m_count_long_short_ratio", "m_sum_toptrader_long_short_ratio"


def _df(n=120, seed=5):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 1.0, n))
    o = np.concatenate([[c[0]], c[:-1]])
    df = pd.DataFrame({"open": o, "close": c})
    df["high"] = np.maximum(o, c) + 0.5
    df["low"] = np.minimum(o, c) - 0.5
    df["volume"] = 100.0
    df[G] = rng.uniform(0.9, 1.1, n)
    df[T] = rng.uniform(0.9, 1.1, n)
    df.index = pd.date_range("2024-01-01", periods=n, freq="1D", tz="UTC", name="time")
    return df


def _plano(n=100):
    df = _df(n)
    df["open"], df["close"], df["high"], df["low"] = 100.0, 100.0, 101.0, 99.0
    df[G] = np.linspace(0.9, 1.1, n)  # sin picos: se pisa una fila a mano
    df[T] = 1.0
    return df


def test_sin_lookahead():
    df = _df()
    assert chequear_lookahead(minoristas_vs_grandes.senales, df, **PARAMS) == []
    assert chequear_lookahead(minoristas_vs_grandes.senales, df, ventana=20, pct_alto=0.8) == []


def test_corto_si_minoristas_extremos_largos_y_grandes_no_acompanan():
    df = _plano()
    df.iloc[80, df.columns.get_loc(G)] = 5.0   # pG = 1.0
    df.iloc[80, df.columns.get_loc(T)] = 0.5   # pT = 0.0 <= 0.5
    s = minoristas_vs_grandes.senales(df, **PARAMS)
    assert s["direccion"].iloc[80] == -1
    assert (s["direccion"].drop(df.index[80]) == 0).all()
    assert s["riesgo"].iloc[80] > 0


def test_largo_si_minoristas_extremos_cortos_y_grandes_no_acompanan():
    df = _plano()
    df.iloc[80, df.columns.get_loc(G)] = 0.1   # pG = 0.0
    df.iloc[80, df.columns.get_loc(T)] = 1.5   # pT = 1.0 >= 0.5
    s = minoristas_vs_grandes.senales(df, **PARAMS)
    assert s["direccion"].iloc[80] == 1
    assert (s["direccion"].drop(df.index[80]) == 0).all()


def test_si_los_grandes_acompanan_no_opera():
    df = _plano()
    df.iloc[80, df.columns.get_loc(G)] = 5.0   # minoristas extremos largos...
    df.iloc[80, df.columns.get_loc(T)] = 1.5   # ...y los grandes también largos
    assert (minoristas_vs_grandes.senales(df, **PARAMS)["direccion"] == 0).all()


def test_sin_metricas_o_sin_historia_no_hay_senal():
    df = _plano()
    df.iloc[80, df.columns.get_loc(G)] = np.nan
    df.iloc[80, df.columns.get_loc(T)] = 0.5
    assert (minoristas_vs_grandes.senales(df, **PARAMS)["direccion"] == 0).all()
    df = _plano(25)
    df.iloc[20, df.columns.get_loc(G)] = 5.0
    df.iloc[20, df.columns.get_loc(T)] = 0.5
    assert (minoristas_vs_grandes.senales(df, **PARAMS)["direccion"] == 0).all()
