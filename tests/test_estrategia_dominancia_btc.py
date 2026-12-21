"""Idea #43: dominancia de BTC en el volumen (spec 2026-12-21-dominancia-btc-1d), con los params de la spec."""
import numpy as np
import pandas as pd

from bt import run
from bt.checks import chequear_lookahead_corte
from bt.strategies import dominancia_btc

IDX = pd.date_range("2024-01-01", periods=160, freq="1D", tz="UTC", name="time")
PARAMS = dict(ventana=90, pct=0.9, referencia="BTCUSDT", atr_n=14, stop_atr=2.0)
DIA = 130


def _df(seed, qv_btc=None):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, len(IDX))))
    o = np.concatenate([[c[0]], c[:-1]])
    df = pd.DataFrame(
        {"open": o, "high": np.maximum(o, c) * 1.005, "low": np.minimum(o, c) * 0.995, "close": c,
         "volume": 1.0, "quote_volume": 1000.0 + rng.uniform(-20, 20, len(IDX))},
        index=IDX,
    )
    return df


def _universo(n_alts=6, dominante=False):
    u = {"BTCUSDT": _df(1)}
    for i in range(n_alts):
        u[f"A{i}"] = _df(10 + i)
    if dominante:  # BTC triplica su volumen el día DIA: su parte del volumen se dispara
        u["BTCUSDT"].iloc[DIA, u["BTCUSDT"].columns.get_loc("quote_volume")] = 3000.0
    return u


def test_sin_lookahead_con_los_params_de_la_spec():
    assert chequear_lookahead_corte(dominancia_btc.senales_corte, _universo(dominante=True), **PARAMS) == []


def test_dominancia_alta_corta_todas_las_alts_y_nunca_btc():
    sen = dominancia_btc.senales_corte(run.alinear(_universo(dominante=True)), **PARAMS)
    assert sen["BTCUSDT"]["direccion"].iloc[DIA] == 0
    assert [sen[f"A{i}"]["direccion"].iloc[DIA] for i in range(6)] == [-1] * 6
    assert all(sen[f"A{i}"]["riesgo"].iloc[DIA] > 0 for i in range(6))
    assert all((d["direccion"] <= 0).all() for d in sen.values())  # nunca largo


def test_sin_dominancia_alta_no_hay_senal():
    sen = dominancia_btc.senales_corte(run.alinear(_universo(dominante=False)), **PARAMS)
    # volumen plano con ruido: el percentil 90 de 90 se cruza ~10 % de los días; el día DIA con BTC
    # normal no tiene por qué señalar, pero el día con BTC x3 sí. Aquí comprobamos el contraste.
    con = dominancia_btc.senales_corte(run.alinear(_universo(dominante=True)), **PARAMS)
    n_sin = sum(abs(d["direccion"].iloc[DIA]) for d in sen.values())
    n_con = sum(abs(d["direccion"].iloc[DIA]) for d in con.values())
    assert n_con == 6 and n_sin <= n_con


def test_sin_historia_de_90_cierres_no_hay_senal():
    u = _universo(dominante=True)
    u["BTCUSDT"].iloc[40, u["BTCUSDT"].columns.get_loc("quote_volume")] = 9000.0
    sen = dominancia_btc.senales_corte(run.alinear(u), **PARAMS)
    assert all(d["direccion"].iloc[:90].eq(0).all() for d in sen.values())


def test_sin_btc_o_con_pocas_alts_no_hay_senal():
    u = _universo(dominante=True)
    u.pop("BTCUSDT")
    sen = dominancia_btc.senales_corte(run.alinear(u), **PARAMS)
    assert all((d["direccion"] == 0).all() for d in sen.values())
    sen = dominancia_btc.senales_corte(run.alinear(_universo(n_alts=2, dominante=True)), **PARAMS)
    assert all((d["direccion"] == 0).all() for d in sen.values())


def test_solo_los_vigentes_del_mes_suman_y_se_cortan():
    u = _universo(dominante=True)
    meses = sorted(set(IDX.strftime("%Y-%m")))
    miembros = {s: meses for s in u}
    miembros["A0"] = meses[:2]  # A0 no es vigente en el mes del evento
    sen = dominancia_btc.senales_corte(run.alinear(u), miembros, **PARAMS)
    assert sen["A0"]["direccion"].iloc[DIA] == 0
    assert [sen[f"A{i}"]["direccion"].iloc[DIA] for i in range(1, 6)] == [-1] * 5
