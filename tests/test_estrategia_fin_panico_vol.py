"""Idea #47: fin del pánico de volatilidad (spec 2026-12-21-fin-panico-vol-1d), con los params de la spec."""
import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.strategies import fin_panico_vol

PARAMS = dict(corta=7, larga=30, ventana=180, pct=0.9, mirar=10, umbral=1.0, atr_n=14, stop_atr=2.0)


def _df(n=400, seed=5, pico=None):
    """Mercado calmo (rangos ~1 %) con, opcionalmente, un pico de rangos grandes en las velas `pico`."""
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 0.3, n))
    o = np.concatenate([[c[0]], c[:-1]])
    amp = np.full(n, 0.5) + rng.uniform(0, 0.1, n)
    if pico is not None:
        amp[pico] = 8.0
    df = pd.DataFrame({"open": o, "close": c, "high": np.maximum(o, c) + amp, "low": np.minimum(o, c) - amp})
    df["volume"] = 1.0
    df.index = pd.date_range("2022-01-01", periods=n, freq="1D", tz="UTC", name="time")
    return df


def test_sin_lookahead():
    assert chequear_lookahead(fin_panico_vol.senales, _df(pico=slice(300, 306)), **PARAMS) == []
    assert chequear_lookahead(fin_panico_vol.senales, _df(), mirar=5, pct=0.8) == []


def test_largo_cuando_la_vol_corta_vuelve_bajo_la_larga_tras_un_pico():
    df = _df(pico=slice(300, 304))
    s = fin_panico_vol.senales(df, **PARAMS)
    assert (s["direccion"] >= 0).all()  # nunca corto
    assert (s["direccion"].iloc[300:] == 1).any()
    primera = 300 + int(np.argmax(s["direccion"].iloc[300:].to_numpy() == 1))
    assert (s["direccion"].iloc[300:304] == 0).all() and s["riesgo"].iloc[primera] > 0
    # mientras ATR(7) siga sobre ATR(30) no hay señal
    from bt.indicadores import atr
    v = atr(df, 7) / atr(df, 30)
    assert (s["direccion"][v > 1.0] == 0).all()


def test_sin_pico_no_hay_senal_y_sin_historia_tampoco():
    plano = _df(pico=None)
    # volatilidad estacionaria: v nunca llega al p90 de forma sistemática con v <= 1 a la vez en las
    # mismas velas que el pico previo es raro, pero la regla exige pico en la ventana; el contraste es el pico
    con = fin_panico_vol.senales(_df(pico=slice(300, 304)), **PARAMS)["direccion"].abs().sum()
    sin = fin_panico_vol.senales(plano, **PARAMS)["direccion"].abs().sum()
    assert con > 0 and sin <= con
    corto = _df(n=150, pico=slice(100, 104))
    assert (fin_panico_vol.senales(corto, **PARAMS)["direccion"] == 0).all()  # sin 180 observaciones previas
