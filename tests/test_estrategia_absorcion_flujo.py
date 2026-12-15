"""Idea #30: absorción del flujo agresivo (spec 2026-12-15-absorcion-flujo-1d), con los params de la spec."""
import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.strategies import absorcion_flujo

PARAMS = dict(ventana=30, pct=0.9, min_filas=144, atr_n=14, stop_atr=2.0)
F, N = "md_log_taker_media", "md_n_filas"


def _df(n=120, seed=5):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 1.0, n))
    o = np.concatenate([[c[0]], c[:-1]])
    df = pd.DataFrame({"open": o, "close": c})
    df["high"] = np.maximum(o, c) + 0.5
    df["low"] = np.minimum(o, c) - 0.5
    df["volume"] = 100.0
    df[F] = rng.normal(0, 0.1, n)
    df[N] = 288.0
    df.index = pd.date_range("2024-01-01", periods=n, freq="1D", tz="UTC", name="time")
    return df


def _plano(n=100):
    """Flujo constante (pF = 1 por empates) y días de retorno +0.2 %: sin señal base; se pisa una fila a mano."""
    df = _df(n)
    df["open"], df["close"], df["high"], df["low"] = 100.0, 100.2, 101.0, 99.0
    df[F] = 0.0
    return df


def _pisar(df, i, f, abre, cierra):
    df.iloc[i, df.columns.get_loc(F)] = f
    df.iloc[i, df.columns.get_loc("open")] = abre
    df.iloc[i, df.columns.get_loc("close")] = cierra
    df.iloc[i, df.columns.get_loc("high")] = max(abre, cierra) + 1
    df.iloc[i, df.columns.get_loc("low")] = min(abre, cierra) - 1


def test_sin_lookahead():
    df = _df()
    assert chequear_lookahead(absorcion_flujo.senales, df, **PARAMS) == []
    assert chequear_lookahead(absorcion_flujo.senales, df, ventana=20, pct=0.8) == []


def test_largo_con_venta_agresiva_extrema_y_precio_que_no_baja():
    df = _plano()
    _pisar(df, 80, -1.0, 100.0, 100.5)  # pF = 0.0, retorno +0.5 %
    s = absorcion_flujo.senales(df, **PARAMS)
    assert s["direccion"].iloc[80] == 1
    assert (s["direccion"].drop(df.index[80]) == 0).all()
    assert s["riesgo"].iloc[80] > 0


def test_corto_con_compra_agresiva_extrema_y_precio_que_no_sube():
    df = _plano()
    _pisar(df, 80, 1.0, 100.0, 99.5)  # pF = 1.0, retorno −0.5 %
    s = absorcion_flujo.senales(df, **PARAMS)
    assert s["direccion"].iloc[80] == -1
    assert (s["direccion"].drop(df.index[80]) == 0).all()


def test_si_el_precio_se_mueve_a_favor_del_flujo_no_hay_absorcion():
    df = _plano()
    _pisar(df, 80, -1.0, 100.0, 99.0)  # venta extrema y el precio baja: no hay absorción
    _pisar(df, 90, 1.0, 100.0, 101.0)  # compra extrema y el precio sube
    assert (absorcion_flujo.senales(df, **PARAMS)["direccion"] == 0).all()


def test_dia_con_pocas_filas_se_descarta():
    df = _plano()
    _pisar(df, 80, -1.0, 100.0, 100.5)
    df.iloc[80, df.columns.get_loc(N)] = 143.0  # una menos que el mínimo
    assert (absorcion_flujo.senales(df, **PARAMS)["direccion"] == 0).all()
    df.iloc[80, df.columns.get_loc(N)] = 144.0  # justo el mínimo: opera
    assert absorcion_flujo.senales(df, **PARAMS)["direccion"].iloc[80] == 1


def test_sin_datos_o_sin_historia_no_hay_senal():
    df = _plano()
    _pisar(df, 80, np.nan, 100.0, 100.5)
    assert (absorcion_flujo.senales(df, **PARAMS)["direccion"] == 0).all()
    df = _plano(25)
    _pisar(df, 20, -1.0, 100.0, 100.5)
    assert (absorcion_flujo.senales(df, **PARAMS)["direccion"] == 0).all()
