"""Idea #45: largo a los sobrevivientes del primer mes (spec 2026-12-22-listado-largo-sobrevivientes)."""
import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.engine import Config, simular
from bt.indicadores import atr
from bt.strategies import listado_largo_sobreviviente

PARAMS = dict(dia_senal=30, dia_base=2, atr_n=14, stop_atr=2.0)
IDX = pd.date_range("2024-03-01", periods=80, freq="1D", tz="UTC", name="time")


def _df(cierres):
    c = np.asarray(cierres, dtype=float)
    o = np.concatenate([[c[0]], c[:-1]])
    return pd.DataFrame(
        {"open": o, "high": np.maximum(o, c) * 1.01, "low": np.minimum(o, c) * 0.99, "close": c, "volume": 1.0},
        index=IDX[: len(c)],
    )


def test_sin_lookahead_con_los_params_de_la_spec():
    rng = np.random.default_rng(7)
    df = _df(100 * np.exp(np.cumsum(rng.normal(0, 0.03, 80))))
    assert chequear_lookahead(listado_largo_sobreviviente.senales, df, **PARAMS) == []


def test_largo_en_el_dia_30_si_el_cierre_supera_la_apertura_del_dia_2():
    df = _df(np.linspace(100, 160, 60))
    sen = listado_largo_sobreviviente.senales(df, **PARAMS)
    assert sen["direccion"].iloc[29] == 1
    assert (sen["direccion"].drop(df.index[29]) == 0).all()
    assert sen["riesgo"].iloc[29] == 2.0 * atr(df, 14).iloc[29] > 0


def test_sin_senal_si_el_cierre_no_supera_la_apertura_del_dia_2():
    df = _df(np.linspace(100, 60, 60))
    assert (listado_largo_sobreviviente.senales(df, **PARAMS)["direccion"] == 0).all()


def test_con_menos_de_30_velas_no_hay_senal():
    df = _df(np.linspace(100, 150, 29))
    assert (listado_largo_sobreviviente.senales(df, **PARAMS)["direccion"] == 0).all()


def test_entra_en_la_apertura_del_dia_31_y_gana_si_sube():
    df = _df(np.linspace(100, 200, 70))
    t = simular(df, listado_largo_sobreviviente.senales(df, **PARAMS), Config(timeout_velas=14))[0]
    assert t.direccion == 1 and pd.Timestamp(t.abierto_en) == df.index[30]
    assert t.motivo == "TIMEOUT" and t.r_bruto > 0


def test_sale_por_stop_si_el_precio_cae():
    df = _df(list(np.linspace(100, 130, 31)) + [130, 60, 60, 60, 60])
    t = simular(df, listado_largo_sobreviviente.senales(df, **PARAMS), Config(timeout_velas=14))[0]
    assert t.motivo == "SL" and t.r_bruto < 0
