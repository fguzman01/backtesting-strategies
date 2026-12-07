"""Idea #18: corto tras el listado (spec 2026-12-07-listado-corto-dia2), con los params de la spec."""
import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.engine import Config, simular
from bt.strategies import listado_corto

PARAMS = dict(stop_pct=0.25)
IDX = pd.date_range("2024-03-01", periods=60, freq="1D", tz="UTC", name="time")


def _df(cierres):
    c = np.asarray(cierres, dtype=float)
    o = np.concatenate([[c[0]], c[:-1]])
    return pd.DataFrame(
        {"open": o, "high": np.maximum(o, c) * 1.01, "low": np.minimum(o, c) * 0.99, "close": c, "volume": 1.0},
        index=IDX[: len(c)],
    )


def test_sin_lookahead_con_los_params_de_la_spec():
    rng = np.random.default_rng(5)
    df = _df(100 * np.exp(np.cumsum(rng.normal(0, 0.03, 60))))
    assert chequear_lookahead(listado_corto.senales, df, **PARAMS) == []


def test_una_sola_senal_corta_en_la_primera_vela():
    df = _df(np.linspace(100, 80, 30))
    sen = listado_corto.senales(df, **PARAMS)
    assert sen["direccion"].iloc[0] == -1
    assert (sen["direccion"].iloc[1:] == 0).all()
    assert sen["riesgo"].iloc[0] == 0.25 * df["close"].iloc[0]


def test_entra_en_la_apertura_del_dia_2_y_sale_por_stop_si_sube():
    cierres = [100] + [100, 110, 150, 150, 150]
    df = _df(cierres)
    sen = listado_corto.senales(df, **PARAMS)
    cfg = Config(timeout_velas=7)
    t = simular(df, sen, cfg)[0]
    assert t.direccion == -1
    assert pd.Timestamp(t.abierto_en) == df.index[1]
    assert t.motivo == "SL" and t.r_bruto < 0


def test_sale_por_timeout_y_gana_si_el_precio_cae():
    df = _df(np.linspace(100, 60, 20))
    t = simular(df, listado_corto.senales(df, **PARAMS), Config(timeout_velas=7))[0]
    assert t.motivo == "TIMEOUT" and t.r_bruto > 0
