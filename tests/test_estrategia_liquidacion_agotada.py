"""Idea #36: liquidación forzada agotada (spec 2026-12-16-liquidacion-agotada-1d), con los params de la spec."""
import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.strategies import liquidacion_agotada

PARAMS = dict(ventana=30, pct=0.1, mov_atr=1.0, atr_n=14, stop_atr=2.0)
OI = "m_sum_open_interest"


def _df(n=120, seed=5):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 1.0, n))
    o = np.concatenate([[c[0]], c[:-1]])
    df = pd.DataFrame({"open": o, "close": c})
    df["high"] = np.maximum(o, c) + 0.5
    df["low"] = np.minimum(o, c) - 0.5
    df["volume"] = 100.0
    df[OI] = 1000.0 * np.exp(np.cumsum(rng.normal(0, 0.02, n)))
    df.index = pd.date_range("2024-01-01", periods=n, freq="1D", tz="UTC", name="time")
    return df


def _plano(n=100):
    """Precio plano (ATR = 2) y open interest creciente: el cambio diario nunca es un mínimo."""
    df = _df(n)
    df["open"], df["close"], df["high"], df["low"] = 100.0, 100.0, 101.0, 99.0
    df[OI] = 1000.0 * np.exp(0.01 * np.arange(n))
    return df


def _cascada(df, i, mov):
    """OI cae 20 % el día i (dOI mínimo) y el precio se mueve `mov` ese día; después sigue la tendencia."""
    oi = df[OI].to_numpy().copy()
    oi[i:] = oi[i:] * 0.8
    df[OI] = oi
    df.iloc[i, df.columns.get_loc("close")] = 100.0 + mov


def test_sin_lookahead():
    df = _df()
    assert chequear_lookahead(liquidacion_agotada.senales, df, **PARAMS) == []
    assert chequear_lookahead(liquidacion_agotada.senales, df, ventana=20, pct=0.2, mov_atr=0.5) == []


def test_largo_si_el_oi_se_desarma_y_el_precio_cae_un_atr():
    df = _plano()
    _cascada(df, 80, -5.0)  # ATR ~2: la caída de 5 es > 1 ATR
    s = liquidacion_agotada.senales(df, **PARAMS)
    assert s["direccion"].iloc[80] == 1
    assert (s["direccion"].drop(df.index[80]) == 0).all()
    assert s["riesgo"].iloc[80] > 0


def test_corto_si_el_oi_se_desarma_y_el_precio_sube_un_atr():
    df = _plano()
    _cascada(df, 80, +5.0)
    s = liquidacion_agotada.senales(df, **PARAMS)
    assert s["direccion"].iloc[80] == -1
    assert (s["direccion"].drop(df.index[80]) == 0).all()


def test_si_el_precio_se_mueve_menos_de_un_atr_no_opera():
    df = _plano()
    _cascada(df, 80, -0.5)
    assert (liquidacion_agotada.senales(df, **PARAMS)["direccion"] == 0).all()


def test_si_el_oi_no_se_desarma_no_opera_aunque_el_precio_caiga():
    df = _plano()
    df.iloc[80, df.columns.get_loc("close")] = 95.0  # el OI sigue creciendo: dOI no es extremo bajo
    assert (liquidacion_agotada.senales(df, **PARAMS)["direccion"] == 0).all()


def test_sin_metricas_o_sin_historia_no_hay_senal():
    df = _plano()
    _cascada(df, 80, -5.0)
    df.iloc[80, df.columns.get_loc(OI)] = np.nan
    assert (liquidacion_agotada.senales(df, **PARAMS)["direccion"] == 0).all()
    df = _plano(25)
    _cascada(df, 20, -5.0)
    assert (liquidacion_agotada.senales(df, **PARAMS)["direccion"] == 0).all()
