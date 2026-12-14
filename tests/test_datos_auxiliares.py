"""#145: datos auxiliares (`universo.datos`) como columnas extra del df de la estrategia."""

import dataclasses

import numpy as np
import pandas as pd
import pytest

from bt import data, evaluar, run, strategies
from bt.checks import chequear_lookahead, chequear_metricas_dia_sin_futuro, chequear_metricas_sin_futuro
from bt.spec import SpecInvalida, desde_dict
from bt.splits import HOLDOUT_DESDE

COLS_M = ["m_" + c for c in data.COLUMNAS_METRICAS]
COLS_S = ["spot_open", "spot_high", "spot_low", "spot_close", "spot_volume"]


def _futuros():
    rng = np.random.default_rng(7)
    idx = pd.date_range("2025-06-01", "2025-12-31", freq="1D", tz="UTC", name="time")
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, len(idx))))
    open_ = np.concatenate([[close[0]], close[:-1]])
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.01,
                         "low": np.minimum(open_, close) * 0.99, "close": close,
                         "volume": rng.uniform(1, 2, len(idx))}, index=idx)


def _spot(fut):
    s = fut.copy() * 0.999
    s["volume"] = fut["volume"] * 3
    return s.iloc[3:]  # el spot empieza después: NaN al principio


def _metricas(fut):
    idx = pd.date_range(fut.index[0] + pd.Timedelta(minutes=5), periods=len(fut) * 288 + 300,
                        freq="5min", tz="UTC", name="create_time")
    return pd.DataFrame({c: np.arange(len(idx), dtype=float) for c in data.COLUMNAS_METRICAS}, index=idx)


def _spec(datos=None, mercado="futures"):
    uni = {"mercado": mercado, "simbolos": ["BTCUSDT"], "intervalo": "1d"}
    if datos is not None:
        uni["datos"] = datos
    return desde_dict({
        "id": "x", "estado": "pre-registrada", "hipotesis": "h", "horizonte": {"tipo": "diario"},
        "estrategia": {"modulo": "donchian_breakout", "params": {}}, "universo": uni,
        "config": {"timeout_velas": 7}, "ventana_desarrollo": {"desde": "2025-06-01"},
        "criterio_aprobacion": {"n_minimo": 1},
    })


@pytest.fixture
def fake(monkeypatch):
    fut = _futuros()
    monkeypatch.setattr(data, "cargar_metricas", lambda s, *a, **k: _metricas(fut))
    real = data.cargar
    monkeypatch.setattr(data, "cargar", lambda s, i, m="futures", *a, **k: _spot(fut) if m == "spot" else fut)
    return fut, real


def test_spec_valida_el_campo():
    assert _spec().datos == ()
    assert _spec(["metricas", "spot"]).datos == ("metricas", "spot")
    for malo in (["funding"], "metricas", ["spot", "spot"]):
        with pytest.raises(SpecInvalida):
            _spec(malo)
    with pytest.raises(SpecInvalida):
        _spec(["metricas"], mercado="spot")
    assert _spec(["premio"]).datos == ("premio",)
    with pytest.raises(SpecInvalida):
        _spec(["premio"], mercado="spot")


def test_sin_datos_el_df_es_el_mismo(fake):
    fut, _ = fake
    assert data.agregar_datos(fut, "BTCUSDT", "1d", ()) is fut


def test_columnas_alineadas(fake):
    fut, _ = fake
    df = data.agregar_datos(fut, "BTCUSDT", "1d", ("metricas", "spot"))
    assert list(df.columns) == list(fut.columns) + COLS_M + COLS_S
    assert (df.index == fut.index).all() and len(df) == len(fut)
    assert df["spot_close"].iloc[:3].isna().all()
    assert df["spot_close"].iloc[3] == pytest.approx(fut["close"].iloc[3] * 0.999)
    # la vela diaria cierra a las 00:00 del día siguiente: última fila publicada <= ese cierre
    assert df["m_sum_open_interest"].iloc[0] == 288 - 1
    assert (df[fut.columns] == fut).all().all()


def test_futuro_no_cambia_el_pasado(fake, monkeypatch):
    fut, _ = fake
    base = data.agregar_datos(fut, "BTCUSDT", "1d", ("metricas", "spot"))
    t = 100
    corte = fut.index[t] + pd.Timedelta(days=1)
    m = _metricas(fut)
    m.loc[m.index > corte, :] = -999.0
    monkeypatch.setattr(data, "cargar_metricas", lambda s, *a, **k: m)
    sp = _spot(fut)
    sp.loc[sp.index > fut.index[t], :] = -999.0
    monkeypatch.setattr(data, "cargar", lambda s, i, mk="futures", *a, **k: sp if mk == "spot" else fut)
    cambiado = data.agregar_datos(fut, "BTCUSDT", "1d", ("metricas", "spot"))
    pd.testing.assert_frame_equal(base.iloc[: t + 1], cambiado.iloc[: t + 1])
    # el chequeo de métricas sobre las columnas nuevas pasa
    met = _metricas(fut)
    sin_prefijo = base[COLS_M].rename(columns=lambda c: c[2:])
    assert chequear_metricas_sin_futuro(fut, met, sin_prefijo, "1d") == []
    tramposa = sin_prefijo.shift(-1)  # una métrica de la vela siguiente: el chequeo la tiene que cazar
    assert chequear_metricas_sin_futuro(fut, met, tramposa, "1d")


def _espia(vistos):
    real = strategies.cargar("donchian_breakout")

    def senales(df, **params):
        vistos.append(df)
        return real(df[["open", "high", "low", "close", "volume"]], **params)
    return senales


def test_la_estrategia_recibe_columnas_y_no_ve_el_holdout(fake, monkeypatch):
    vistos = []
    espia = _espia(vistos)
    monkeypatch.setattr(strategies, "cargar", lambda n: espia)
    evaluar._tramo(_spec(["metricas", "spot"]), data.cargar, lambda s: pd.Series(dtype=float), holdout=False)
    df = vistos[0]
    assert set(COLS_M + COLS_S) <= set(df.columns)
    assert df.index.max() < pd.Timestamp(HOLDOUT_DESDE)


def test_mismo_numero_sin_el_campo(fake, monkeypatch):
    """Regla 6: pedir datos extra no cambia el resultado de una estrategia que no los usa."""
    fut, _ = fake
    sin = evaluar._tramo(_spec(), data.cargar, lambda s: pd.Series(dtype=float), holdout=False)
    con = evaluar._tramo(_spec(["metricas", "spot"]), data.cargar, lambda s: pd.Series(dtype=float), holdout=False)
    for k in ("global", "porTramo", "curva", "nulo"):
        assert sin[k] == con[k]
    assert sin["global"]["n"] > 0


def test_run_correr_acepta_el_df_con_columnas(fake):
    fut, _ = fake
    df = data.agregar_datos(fut, "BTCUSDT", "1d", ("metricas", "spot"))
    a = run.correr("donchian_breakout", fut, simbolo="BTCUSDT", intervalo="1d", desde="2025-06-01")
    b = run.correr("donchian_breakout", df, simbolo="BTCUSDT", intervalo="1d", desde="2025-06-01")
    assert a.informe == b.informe


def test_lookahead_de_una_estrategia_con_columnas(fake):
    fut, _ = fake
    df = data.agregar_datos(fut, "BTCUSDT", "1d", ("metricas", "spot"))

    def senales(d, **p):
        s = strategies.cargar("donchian_breakout")(d[["open", "high", "low", "close", "volume"]])
        s["direccion"] = np.where(d["m_count_long_short_ratio"] > 20000, 1, s["direccion"])
        return s

    assert (senales(df)["direccion"] != strategies.cargar("donchian_breakout")(fut)["direccion"]).any()
    assert chequear_lookahead(senales, df) == []


def test_bajar_pide_solo_lo_que_la_spec_dice(monkeypatch):
    llamadas = []
    monkeypatch.setattr(data, "descargar", lambda s, i, d, m="futures": llamadas.append(("velas", s, m)) or s)
    monkeypatch.setattr(data, "descargar_funding", lambda s, d: llamadas.append(("fund", s)) or s)
    def metr(s, *a, **k):
        llamadas.append(("metricas", s))
        if s == "XXXUSDT":
            raise RuntimeError("sin métricas")
        return s
    monkeypatch.setattr(data, "descargar_metricas", metr)
    sp = _spec(["metricas", "spot"])
    evaluar.bajar(dataclasses.replace(sp, simbolos=["BTCUSDT", "XXXUSDT"]))
    assert ("metricas", "BTCUSDT") in llamadas and ("metricas", "XXXUSDT") in llamadas
    assert ("velas", "BTCUSDT", "spot") in llamadas
    llamadas.clear()
    evaluar.bajar(_spec())
    assert not any(x[0] == "metricas" or x[2:] == ("spot",) for x in llamadas)


# ---- #152: universo.datos: [metricas_dia] ----

def test_metricas_dia_valida_y_solo_futuros():
    assert _spec(["metricas_dia"]).datos == ("metricas_dia",)
    with pytest.raises(SpecInvalida):
        _spec(["metricas_dia"], mercado="spot")


def test_metricas_dia_agrega_columnas_y_sin_la_opcion_queda_igual(monkeypatch):
    fut = _futuros()
    idx = pd.date_range(fut.index[0], fut.index[-1] + pd.Timedelta(days=1), freq="5min", tz="UTC", name="create_time")
    met = pd.DataFrame({c: 1.0 for c in data.COLUMNAS_METRICAS}, index=idx)
    met["sum_taker_long_short_vol_ratio"] = np.linspace(0.5, 2.0, len(idx))
    monkeypatch.setattr(data, "cargar_metricas", lambda s: met)
    df = data.agregar_datos(fut, "BTCUSDT", "1d", ("metricas_dia",))
    assert {"md_log_taker_media", "md_n_filas"} <= set(df.columns)
    assert list(df.columns[: len(fut.columns)]) == list(fut.columns)
    assert chequear_metricas_dia_sin_futuro(fut, met, df[["md_log_taker_media", "md_n_filas"]], "1d") == []
    assert data.agregar_datos(fut, "BTCUSDT", "1d", ()).equals(fut)
    assert data.agregar_datos(fut, "BTCUSDT", "1d", ("metricas",)).filter(like="md_").empty
