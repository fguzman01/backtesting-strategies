"""Idea #39: flujo neto sostenido 3 días (spec 2026-12-16-flujo-sostenido-1d), con los params de la spec."""
import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.strategies import flujo_sostenido

PARAMS = dict(dias=3, ventana=90, pct=0.9, atr_n=14, stop_atr=2.0)


def _df(n=200, seed=7):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 1.0, n))
    o = np.concatenate([[c[0]], c[:-1]])
    df = pd.DataFrame({"open": o, "close": c})
    df["high"] = np.maximum(o, c) + 0.5
    df["low"] = np.minimum(o, c) - 0.5
    df["volume"] = 100.0
    df["taker_buy_base"] = rng.uniform(45, 55, n)
    df.index = pd.date_range("2024-01-01", periods=n, freq="1D", tz="UTC", name="time")
    return df


def _plano(n=160):
    """Flujo neto cercano a cero con un ruido que crece lentamente (N nunca es extremo por sí solo)."""
    df = _df(n)
    df["open"], df["close"], df["high"], df["low"] = 100.0, 100.0, 101.0, 99.0
    df["taker_buy_base"] = 50.0 + np.random.default_rng(3).uniform(-0.5, 0.5, n)  # f en [-0.01, 0.01]
    return df


def test_sin_lookahead():
    df = _df()
    assert chequear_lookahead(flujo_sostenido.senales, df, **PARAMS) == []
    assert chequear_lookahead(flujo_sostenido.senales, df, dias=2, ventana=40, pct=0.8) == []


def test_largo_si_el_flujo_neto_de_3_dias_es_extremo_comprador():
    df = _plano()
    col = df.columns.get_loc("taker_buy_base")
    df.iloc[130:133, col] = 90.0  # f = +0.8 tres días seguidos
    s = flujo_sostenido.senales(df, **PARAMS)
    assert (s["direccion"].iloc[130:133] == 1).all()  # N ya es extremo desde el primer día y sigue
    assert s["riesgo"].iloc[132] > 0


def test_corto_si_el_flujo_neto_de_3_dias_es_extremo_vendedor():
    df = _plano()
    col = df.columns.get_loc("taker_buy_base")
    df.iloc[130:133, col] = 10.0  # f = -0.8 tres días seguidos
    s = flujo_sostenido.senales(df, **PARAMS)
    assert (s["direccion"].iloc[130:133] == -1).all()


def test_un_solo_dia_extremo_no_alcanza_si_el_acumulado_no_es_extremo():
    df = _plano()
    col = df.columns.get_loc("taker_buy_base")
    df.iloc[132, col] = 90.0   # +0.8
    df.iloc[133, col] = 10.0   # -0.8 compensa: N vuelve a ~0
    df.iloc[134, col] = 50.0
    s = flujo_sostenido.senales(df, **PARAMS)
    assert s["direccion"].iloc[134] == 0


def test_sin_tomadores_o_sin_historia_no_hay_senal():
    df = _plano()
    col = df.columns.get_loc("taker_buy_base")
    df.iloc[130:133, col] = 90.0
    df.iloc[131, col] = np.nan  # N es NaN mientras la vela sin dato esté en la ventana (131-133)
    assert (flujo_sostenido.senales(df, **PARAMS)["direccion"].iloc[131:134] == 0).all()
    df = _plano(60)  # menos de 90 + 3 velas de historia
    df.iloc[50:53, df.columns.get_loc("taker_buy_base")] = 90.0
    assert (flujo_sostenido.senales(df, **PARAMS)["direccion"] == 0).all()
