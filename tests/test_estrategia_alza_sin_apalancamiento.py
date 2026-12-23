"""Idea #42: alzas/caídas sin apalancamiento (spec 2026-12-23-alza-sin-apalancamiento-1d), params de la spec."""
import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.strategies import alza_sin_apalancamiento

PARAMS = dict(ventana=30, pct_bajo=0.2, pct_alto=0.8, salto_atr=1.0, atr_n=14, stop_atr=2.0)


def _df(n=120, seed=5):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 0.3, n))
    o = np.concatenate([[c[0]], c[:-1]])
    df = pd.DataFrame({"open": o, "close": c})
    df["high"] = np.maximum(o, c) + 0.5
    df["low"] = np.minimum(o, c) - 0.5
    df["volume"] = 100.0
    df["premio_close"] = rng.normal(0, 0.001, n)
    df.index = pd.date_range("2024-01-01", periods=n, freq="1D", tz="UTC", name="time")
    return df


def _vela(df, i, o, c, premio):
    df.iloc[i, df.columns.get_loc("open")] = o
    df.iloc[i, df.columns.get_loc("close")] = c
    df.iloc[i, df.columns.get_loc("high")] = max(o, c) + 0.5
    df.iloc[i, df.columns.get_loc("low")] = min(o, c) - 0.5
    df.iloc[i, df.columns.get_loc("premio_close")] = premio


def test_sin_lookahead():
    df = _df()
    assert chequear_lookahead(alza_sin_apalancamiento.senales, df, **PARAMS) == []


def test_largo_si_sube_fuerte_y_la_base_es_baja():
    df = _df()
    _vela(df, 80, 100.0, 106.0, -0.05)
    s = alza_sin_apalancamiento.senales(df, **PARAMS)
    assert s["direccion"].iloc[80] == 1
    assert s["riesgo"].iloc[80] > 0


def test_corto_si_cae_fuerte_y_la_base_es_alta():
    df = _df()
    _vela(df, 80, 100.0, 94.0, 0.05)
    assert alza_sin_apalancamiento.senales(df, **PARAMS)["direccion"].iloc[80] == -1


def test_sin_senal_si_la_base_no_acompana_o_el_salto_es_chico():
    df = _df()
    _vela(df, 80, 100.0, 106.0, 0.05)  # sube pero la base es alta: había apalancamiento
    assert alza_sin_apalancamiento.senales(df, **PARAMS)["direccion"].iloc[80] == 0
    _vela(df, 81, 100.0, 94.0, -0.05)  # cae pero la base es baja
    assert alza_sin_apalancamiento.senales(df, **PARAMS)["direccion"].iloc[81] == 0
    _vela(df, 82, 100.0, 100.05, -0.05)  # base extrema pero salto < 1 ATR
    assert alza_sin_apalancamiento.senales(df, **PARAMS)["direccion"].iloc[82] == 0


def test_sin_historia_o_sin_premio_no_hay_senal():
    corto = _df(25)
    _vela(corto, 20, 100.0, 106.0, -0.05)
    assert (alza_sin_apalancamiento.senales(corto, **PARAMS)["direccion"] == 0).all()
    df = _df()
    _vela(df, 80, 100.0, 106.0, np.nan)
    assert alza_sin_apalancamiento.senales(df, **PARAMS)["direccion"].iloc[80] == 0
