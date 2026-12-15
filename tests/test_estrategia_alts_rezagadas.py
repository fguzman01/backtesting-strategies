"""Idea #38: alts que se rezagan en la caída de BTC (spec 2026-12-15-alts-rezagadas-1d), con los params de la spec."""
import numpy as np
import pandas as pd

from bt import run
from bt.checks import chequear_lookahead_corte
from bt.engine import Config
from bt.strategies import alts_rezagadas

IDX = pd.date_range("2024-01-01", periods=120, freq="1D", tz="UTC", name="time")
PARAMS = dict(k=3, evento_atr=2.0, referencia="BTCUSDT", atr_n=14, stop_atr=2.0)
DIA = 80


def _df(cierres, abiertas=None):
    c = np.asarray(cierres, dtype=float)
    o = np.concatenate([[c[0]], c[:-1]]) if abiertas is None else np.asarray(abiertas, dtype=float)
    return pd.DataFrame(
        {"open": o, "high": np.maximum(o, c) * 1.005, "low": np.minimum(o, c) * 0.995, "close": c, "volume": 1.0},
        index=IDX,
    )


def _plano(retorno_dia=0.0):
    """Todo plano en 100 salvo el día DIA, que cierra a 100·(1+retorno_dia) abriendo en 100."""
    c = np.full(len(IDX), 100.0)
    o = c.copy()
    c[DIA] = 100.0 * (1 + retorno_dia)
    return _df(c, o)


def _universo(btc_ret, alts_ret):
    u = {"BTCUSDT": _plano(btc_ret)}
    for i, r in enumerate(alts_ret):
        u[f"A{i}"] = _plano(r)
    return u


# 7 alts: A0 sube +1 %, A1 0 %, A2 −1 %, A3 −2 %, A4 −3 %, A5 −4 %, A6 −5 %
ALTS = [0.01, 0.0, -0.01, -0.02, -0.03, -0.04, -0.05]


def _aleatorio(seed=3):
    rng = np.random.default_rng(seed)
    u = {f"S{i}": _df(100 * np.exp(np.cumsum(rng.normal(0, 0.02, len(IDX))))) for i in range(7)}
    u["BTCUSDT"] = _df(100 * np.exp(np.cumsum(rng.normal(0, 0.02, len(IDX)))))
    return u


def _caida_en_atr(u):
    """Caída de BTC en el día del evento medida en ATR(14) (el ATR incluye el rango de ese día)."""
    from bt.indicadores import atr
    b = u["BTCUSDT"]
    return -(b["close"].iloc[DIA] / b["open"].iloc[DIA] - 1) / (atr(b, 14) / b["close"]).iloc[DIA]


def test_sin_lookahead_con_los_params_de_la_spec():
    assert chequear_lookahead_corte(alts_rezagadas.senales_corte, _aleatorio(), **PARAMS) == []


def test_en_dia_de_evento_corta_las_k_que_menos_cayeron():
    u = run.alinear(_universo(-0.05, ALTS))
    sen = alts_rezagadas.senales_corte(u, **PARAMS)
    fila = {s: d["direccion"].iloc[DIA] for s, d in sen.items()}
    assert [fila[f"A{i}"] for i in (0, 1, 2)] == [-1, -1, -1]
    assert [fila[f"A{i}"] for i in (3, 4, 5, 6)] == [0, 0, 0, 0]
    assert fila["BTCUSDT"] == 0
    assert sum(abs(d["direccion"]).sum() for d in sen.values()) == 3  # sólo ese día, sólo esos 3


def test_sin_evento_no_hay_senal():
    u = _universo(-0.0001, ALTS)  # BTC apenas cae: bajo 2 ATR
    sen = alts_rezagadas.senales_corte(run.alinear(u), **PARAMS)
    assert all((d["direccion"] == 0).all() for d in sen.values())
    u = _universo(+0.05, ALTS)  # BTC sube: tampoco
    sen = alts_rezagadas.senales_corte(run.alinear(u), **PARAMS)
    assert all((d["direccion"] == 0).all() for d in sen.values())


def test_umbral_del_evento_es_dos_atr_de_btc():
    vistos = set()
    for caida in (-0.002, -0.004, -0.006, -0.01, -0.02, -0.05):
        u = run.alinear(_universo(caida, ALTS))
        en_atr = _caida_en_atr(u)
        sen = alts_rezagadas.senales_corte(u, **PARAMS)
        n = sum(abs(d["direccion"]).sum() for d in sen.values())
        assert n == (3 if en_atr >= 2.0 else 0), (caida, en_atr)
        vistos.add(n)
    assert vistos == {0, 3}  # el barrido cruza el umbral


def test_sin_btc_no_hay_senal():
    u = _universo(-0.05, ALTS)
    u.pop("BTCUSDT")
    sen = alts_rezagadas.senales_corte(run.alinear(u), **PARAMS)
    assert all((d["direccion"] == 0).all() for d in sen.values())


def test_con_menos_de_2k_alts_no_hay_senal():
    u = run.alinear(_universo(-0.05, ALTS[:5]))
    sen = alts_rezagadas.senales_corte(u, **PARAMS)
    assert all((d["direccion"] == 0).all() for d in sen.values())


def test_simbolo_fuera_del_universo_no_rankea():
    u = run.alinear(_universo(-0.05, ALTS))
    meses = sorted(set(IDX.strftime("%Y-%m")))
    miembros = {s: meses for s in u}
    miembros["A0"] = meses[:2]  # A0 no es vigente en el mes del evento (2024-03)
    sen = alts_rezagadas.senales_corte(u, miembros, **PARAMS)
    assert sen["A0"]["direccion"].iloc[DIA] == 0
    assert [sen[f"A{i}"]["direccion"].iloc[DIA] for i in (1, 2, 3)] == [-1, -1, -1]


def test_riesgo_es_multiplo_del_atr_y_flujo_completo_entra_en_t_mas_1():
    u = _universo(-0.05, ALTS)
    sen = alts_rezagadas.senales_corte(run.alinear(u), **PARAMS)
    assert sen["A0"]["riesgo"].iloc[DIA] > 0
    r = run.correr_corte("alts_rezagadas", u, intervalo="1d", cfg=Config(), params=PARAMS)
    assert [t.direccion for t in r["A0"].trades["conservador"]][:1] == [-1]
    assert r["BTCUSDT"].trades["conservador"] == []
