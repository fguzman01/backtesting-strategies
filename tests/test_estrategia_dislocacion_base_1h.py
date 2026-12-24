"""Idea #46: dislocación de la base en 1h (spec 2026-12-24-dislocacion-base-1h), params de la spec."""
import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.strategies import dislocacion_base_1h

PARAMS = dict(ventana=720, pct_bajo=0.02, pct_alto=0.98, atr_n=14, stop_atr=2.0)


def _df(n=800, seed=7):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 0.1, n))
    o = np.concatenate([[c[0]], c[:-1]])
    df = pd.DataFrame({"open": o, "close": c})
    df["high"] = np.maximum(o, c) + 0.2
    df["low"] = np.minimum(o, c) - 0.2
    df["volume"] = 100.0
    df["premio_close"] = rng.normal(0, 0.001, n)
    df.index = pd.date_range("2024-01-01", periods=n, freq="1h", tz="UTC", name="time")
    return df


def _premio(df, i, valor):
    df.iloc[i, df.columns.get_loc("premio_close")] = valor


def test_sin_lookahead():
    df = _df()
    assert chequear_lookahead(dislocacion_base_1h.senales, df, **PARAMS) == []


def test_largo_con_base_muy_baja_y_corto_con_base_muy_alta():
    df = _df()
    _premio(df, 760, -0.05)
    _premio(df, 770, 0.05)
    s = dislocacion_base_1h.senales(df, **PARAMS)
    assert s["direccion"].iloc[760] == 1
    assert s["direccion"].iloc[770] == -1
    assert s["riesgo"].iloc[760] > 0


def test_sin_senal_con_base_normal():
    df = _df()
    _premio(df, 760, float(np.median(df["premio_close"].iloc[:720])))
    assert dislocacion_base_1h.senales(df, **PARAMS)["direccion"].iloc[760] == 0


def test_sin_historia_completa_o_sin_premio_no_hay_senal():
    corto = _df(300)
    _premio(corto, 290, -0.05)
    assert (dislocacion_base_1h.senales(corto, **PARAMS)["direccion"] == 0).all()
    df = _df()
    _premio(df, 760, np.nan)
    assert dislocacion_base_1h.senales(df, **PARAMS)["direccion"].iloc[760] == 0
