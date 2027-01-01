from pathlib import Path

import numpy as np
import pandas as pd

from bt.checks import chequear_lookahead
from bt.spec import cargar
from bt.strategies import fin_de_semana_tradfi

PARAMS = dict(atr_n=120, stop_atr=4.0)
SPEC = Path(__file__).parent.parent / "specs" / "2027-01-01-fin-de-semana-tradfi.yaml"


def _horaria(inicio="2026-02-23", dias=70, semilla=3):
    rng = np.random.default_rng(semilla)
    n = dias * 24
    c = 100 + np.cumsum(rng.normal(0, 0.2, n))
    o = np.concatenate([[c[0]], c[:-1]])
    df = pd.DataFrame({"open": o, "close": c})
    df["high"] = np.maximum(df.open, df.close) + 0.1
    df["low"] = np.minimum(df.open, df.close) - 0.1
    df["volume"] = 10.0
    df.index = pd.date_range(inicio, periods=n, freq="1h", tz="UTC", name="time")
    return df


def _et(ts):
    return ts.tz_convert("America/New_York")


def test_sin_lookahead():
    df = _horaria()
    assert chequear_lookahead(fin_de_semana_tradfi.senales, df, **PARAMS) == []
    assert chequear_lookahead(fin_de_semana_tradfi.senales, df, atr_n=96, stop_atr=3.2) == []


def test_senal_lunes_09_et_contra_el_movimiento_del_fin_de_semana():
    df = _horaria()
    s = fin_de_semana_tradfi.senales(df, **PARAMS)
    idx = s.index[s["direccion"] != 0]
    assert len(idx) >= 6
    cierre_senal = [_et(i + pd.Timedelta(hours=1)) for i in idx]
    assert {(t.dayofweek, t.hour, t.minute) for t in cierre_senal} == {(0, 9, 0)}
    # Cambio de hora (EDT desde 2026-03-08): 09:00 ET = 14:00 UTC en invierno y 13:00 UTC en verano.
    assert {(i + pd.Timedelta(hours=1)).hour for i in idx if i < pd.Timestamp("2026-03-08", tz="UTC")} <= {14}
    assert {(i + pd.Timedelta(hours=1)).hour for i in idx if i > pd.Timestamp("2026-03-15", tz="UTC")} == {13}
    for i in idx:
        lunes = _et(i)
        viernes = lunes.normalize() - pd.Timedelta(days=3) + pd.Timedelta(hours=15)
        ref = df["close"].loc[viernes.tz_convert("UTC")]
        rfs = df["close"].loc[i] / ref - 1
        assert s.loc[i, "direccion"] == -np.sign(rfs)
    assert (s.loc[idx, "riesgo"] > 0).all()


def test_caso_a_mano_sube_el_fin_de_semana_y_el_lunes_va_corto():
    df = _horaria()
    viernes = pd.Timestamp("2026-04-24 15:00", tz="America/New_York").tz_convert("UTC")
    lunes = pd.Timestamp("2026-04-27 08:00", tz="America/New_York").tz_convert("UTC")
    df.loc[viernes, "close"] = 100.0
    df.loc[lunes, "close"] = 103.0
    s = fin_de_semana_tradfi.senales(df, **PARAMS)
    assert s.loc[lunes, "direccion"] == -1
    df.loc[lunes, "close"] = 97.0
    assert fin_de_semana_tradfi.senales(df, **PARAMS).loc[lunes, "direccion"] == 1


def test_salida_en_apertura_de_las_16_et_del_lunes():
    df = _horaria()
    s = fin_de_semana_tradfi.senales(df, **PARAMS)
    marcadas = s.index[s["salida_largo"]]
    assert (s["salida_largo"] == s["salida_corto"]).all()
    siguientes = [_et(m + pd.Timedelta(hours=1)) for m in marcadas]
    assert {(t.dayofweek, t.hour) for t in siguientes} == {(0, 16)}


def test_feriados_de_nyse_no_operan():
    # Lunes 25-may-2026 (Memorial Day) y viernes 3-abr-2026 (Good Friday, el lunes 6-abr queda sin referencia).
    df = _horaria(inicio="2026-03-23", dias=70)
    s = fin_de_semana_tradfi.senales(df, **PARAMS)
    fechas = {str(_et(i).date()) for i in s.index[s["direccion"] != 0]}
    assert "2026-05-25" not in fechas and "2026-04-06" not in fechas
    assert "2026-05-18" in fechas and "2026-03-30" in fechas


def test_sin_referencia_reciente_no_opera():
    df = _horaria()
    lunes = pd.Timestamp("2026-04-27 08:00", tz="America/New_York").tz_convert("UTC")
    hueco = (df.index >= lunes - pd.Timedelta(days=5)) & (df.index < lunes - pd.Timedelta(days=2))
    sin_viernes = df.drop(df.index[hueco])
    s = fin_de_semana_tradfi.senales(sin_viernes, **PARAMS)
    assert s.loc[lunes, "direccion"] == 0


def test_spec_preregistrada():
    spec = cargar(SPEC)
    assert spec.medicion and spec.solo_desarrollo and spec.ventana_no_cripto
    assert spec.modulo == "fin_de_semana_tradfi" and spec.params == PARAMS
    assert spec.intervalo == "1h" and len(spec.simbolos) >= 100
