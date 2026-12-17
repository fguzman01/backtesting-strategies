"""Idea #37: los grandes cambian de lado (spec 2026-12-17-giro-grandes-1d), con los params de la spec."""
import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.strategies import giro_grandes

PARAMS = dict(dias=3, ventana=30, pct=0.9, atr_n=14, stop_atr=2.0)
COL = "m_sum_toptrader_long_short_ratio"


def _df(n=120, seed=5):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 1.0, n))
    o = np.concatenate([[c[0]], c[:-1]])
    df = pd.DataFrame({"open": o, "close": c})
    df["high"] = np.maximum(o, c) + 0.5
    df["low"] = np.minimum(o, c) - 0.5
    df["volume"] = 100.0
    df[COL] = 1.0 + rng.uniform(-0.05, 0.05, n)
    df.index = pd.date_range("2024-01-01", periods=n, freq="1D", tz="UTC", name="time")
    return df


def test_sin_lookahead():
    df = _df()
    assert chequear_lookahead(giro_grandes.senales, df, **PARAMS) == []
    assert chequear_lookahead(giro_grandes.senales, df, dias=2, ventana=20, pct=0.8) == []


def test_largo_si_el_sesgo_de_los_grandes_sube_mucho_en_3_dias():
    df = _df()
    df.iloc[80:, df.columns.get_loc(COL)] = 2.0  # el ratio se duplica de golpe en la vela 80
    s = giro_grandes.senales(df, **PARAMS)
    assert s["direccion"].iloc[80] == 1
    assert s["riesgo"].iloc[80] > 0


def test_corto_si_el_sesgo_de_los_grandes_cae_mucho_en_3_dias():
    df = _df()
    df.iloc[80:, df.columns.get_loc(COL)] = 0.5
    s = giro_grandes.senales(df, **PARAMS)
    assert s["direccion"].iloc[80] == -1


def test_sin_datos_o_sin_historia_no_hay_senal():
    df = _df()
    df.iloc[80:, df.columns.get_loc(COL)] = 2.0
    df.iloc[78, df.columns.get_loc(COL)] = np.nan  # NaN en la referencia de 3 días o en la ventana
    assert giro_grandes.senales(df, **PARAMS)["direccion"].iloc[80] == 0
    corto = _df(25)  # menos de 30 + 3 velas de historia
    corto.iloc[20:, corto.columns.get_loc(COL)] = 2.0
    assert (giro_grandes.senales(corto, **PARAMS)["direccion"] == 0).all()
