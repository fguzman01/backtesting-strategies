"""Idea #40: ticket promedio alto (spec 2026-12-17-ticket-grande-1d), con los params de la spec."""
import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.strategies import ticket_grande

PARAMS = dict(ventana=30, pct=0.9, atr_n=14, stop_atr=2.0)


def _df(n=120, seed=11):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 1.0, n))
    o = np.concatenate([[c[0]], c[:-1]])
    df = pd.DataFrame({"open": o, "close": c})
    df["high"] = np.maximum(o, c) + 0.5
    df["low"] = np.minimum(o, c) - 0.5
    df["volume"] = 100.0
    df["trades"] = 1000.0 + rng.uniform(-50, 50, n)
    df["quote_volume"] = 10000.0
    df.index = pd.date_range("2024-01-01", periods=n, freq="1D", tz="UTC", name="time")
    return df


def _vela(df, i, o, c):
    df.iloc[i, df.columns.get_loc("open")] = o
    df.iloc[i, df.columns.get_loc("close")] = c
    df.iloc[i, df.columns.get_loc("high")] = max(o, c) + 0.5
    df.iloc[i, df.columns.get_loc("low")] = min(o, c) - 0.5


def test_sin_lookahead():
    df = _df()
    assert chequear_lookahead(ticket_grande.senales, df, **PARAMS) == []
    assert chequear_lookahead(ticket_grande.senales, df, ventana=20, pct=0.8) == []


def test_largo_si_el_ticket_es_extremo_y_el_dia_sube():
    df = _df()
    df.iloc[80, df.columns.get_loc("trades")] = 200.0  # ticket x5
    _vela(df, 80, 100.0, 103.0)
    s = ticket_grande.senales(df, **PARAMS)
    assert s["direccion"].iloc[80] == 1
    assert s["riesgo"].iloc[80] > 0


def test_corto_si_el_ticket_es_extremo_y_el_dia_baja():
    df = _df()
    df.iloc[80, df.columns.get_loc("trades")] = 200.0
    _vela(df, 80, 100.0, 97.0)
    assert ticket_grande.senales(df, **PARAMS)["direccion"].iloc[80] == -1


def test_ticket_bajo_vela_plana_sin_trades_o_sin_historia_no_hay_senal():
    df = _df()
    df.iloc[80, df.columns.get_loc("trades")] = 5000.0  # ticket mínimo: pK ~ 0
    _vela(df, 80, 100.0, 103.0)
    assert ticket_grande.senales(df, **PARAMS)["direccion"].iloc[80] == 0
    df = _df()
    df.iloc[80, df.columns.get_loc("trades")] = 200.0
    _vela(df, 80, 100.0, 100.0)  # plana
    assert ticket_grande.senales(df, **PARAMS)["direccion"].iloc[80] == 0
    df.iloc[81, df.columns.get_loc("trades")] = 0.0
    assert ticket_grande.senales(df, **PARAMS)["direccion"].iloc[81] == 0
    corto = _df(25)  # menos de 30 velas de historia
    corto.iloc[20, corto.columns.get_loc("trades")] = 100.0
    _vela(corto, 20, 100.0, 103.0)
    assert (ticket_grande.senales(corto, **PARAMS)["direccion"] == 0).all()
