"""Idea #35: corto tardío tras el listado (spec 2026-12-14-listado-corto-dia8), con los params de la spec."""
import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.engine import Config, simular
from bt.indicadores import atr
from bt.strategies import listado_corto_tardio

PARAMS = dict(dia_senal=7, atr_n=7, stop_atr=2.0)
IDX = pd.date_range("2024-03-01", periods=60, freq="1D", tz="UTC", name="time")


def _df(cierres):
    c = np.asarray(cierres, dtype=float)
    o = np.concatenate([[c[0]], c[:-1]])
    return pd.DataFrame(
        {"open": o, "high": np.maximum(o, c) * 1.01, "low": np.minimum(o, c) * 0.99, "close": c, "volume": 1.0},
        index=IDX[: len(c)],
    )


def test_sin_lookahead_con_los_params_de_la_spec():
    rng = np.random.default_rng(7)
    df = _df(100 * np.exp(np.cumsum(rng.normal(0, 0.03, 60))))
    assert chequear_lookahead(listado_corto_tardio.senales, df, **PARAMS) == []


def test_una_sola_senal_corta_en_el_cierre_del_dia_7():
    df = _df(np.linspace(100, 80, 30))
    sen = listado_corto_tardio.senales(df, **PARAMS)
    assert sen["direccion"].iloc[6] == -1
    assert (sen["direccion"].drop(df.index[6]) == 0).all()
    assert sen["riesgo"].iloc[6] == 2.0 * atr(df, 7).iloc[6] > 0


def test_con_menos_de_7_velas_no_hay_senal():
    df = _df(np.linspace(100, 90, 6))
    assert (listado_corto_tardio.senales(df, **PARAMS)["direccion"] == 0).all()


def test_entra_en_la_apertura_del_dia_8_y_gana_si_el_precio_cae():
    df = _df(np.linspace(100, 60, 30))
    t = simular(df, listado_corto_tardio.senales(df, **PARAMS), Config(timeout_velas=14))[0]
    assert t.direccion == -1
    assert pd.Timestamp(t.abierto_en) == df.index[7]
    assert t.motivo == "TIMEOUT" and t.r_bruto > 0


def test_sale_por_stop_si_el_precio_sube():
    df = _df([100] * 7 + [100, 110, 150, 150, 150, 150])
    t = simular(df, listado_corto_tardio.senales(df, **PARAMS), Config(timeout_velas=14))[0]
    assert t.motivo == "SL" and t.r_bruto < 0
