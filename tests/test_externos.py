"""Velas diarias de fuera de Binance (bt.externos, idea 54): parseo, ajuste, guardado y validación de la spec."""

import datetime as dt
import json

import numpy as np
import pandas as pd
import pytest

from bt import data, externos
from bt.spec import SpecInvalida, desde_dict

# 2024-01-02..05 a las 14:30 UTC (apertura de NYSE), gmtoffset de Nueva York en invierno.
TS = [1704205800, 1704292200, 1704378600, 1704465000]


def _respuesta(adj=None, high=None, ts=TS, off=-18000):
    quote = {"open": [100.0, 101.0, None, 103.0], "high": high or [102.0, 103.0, 104.0, 105.0],
             "low": [99.0, 100.0, 101.0, 102.0], "close": [101.0, 102.0, 103.0, 104.0],
             "volume": [10, 20, 30, None]}
    ind = {"quote": [quote]}
    if adj is not None:
        ind["adjclose"] = [{"adjclose": adj}]
    return {"chart": {"result": [{"meta": {"gmtoffset": off}, "timestamp": ts, "indicators": ind}], "error": None}}


def test_parsear_fecha_del_dia_ajuste_y_filas_sin_apertura():
    df, malas = externos.parsear(_respuesta(adj=[50.5, 51.0, 51.5, 52.0]), hoy=dt.date(2025, 1, 1))
    # La fila sin apertura se descarta; las fechas son el día de negociación a las 00:00 UTC.
    assert list(df.index.strftime("%Y-%m-%d")) == ["2024-01-02", "2024-01-03", "2024-01-05"]
    assert str(df.index.tz) == "UTC"
    # Factor adjclose/close = 0.5 en todas: OHLC se multiplican, el volumen no.
    assert df.iloc[0][["open", "high", "low", "close"]].tolist() == [50.0, 51.0, 49.5, 50.5]
    assert df["volume"].tolist() == [10.0, 20.0, 0.0]
    assert malas == 0


def test_parsear_divisas_con_cambio_de_hora_quedan_en_su_dia():
    """Yahoo marca las divisas a la medianoche de Londres: 23:00 UTC en verano, 00:00 UTC en invierno."""
    verano = int(pd.Timestamp("2024-07-01 23:00", tz="UTC").timestamp())  # martes 2 jul en Londres
    invierno = int(pd.Timestamp("2024-12-02 00:00", tz="UTC").timestamp())  # lunes 2 dic
    r = _respuesta(ts=[verano, invierno, invierno + 86400, invierno + 2 * 86400], off=0)
    r["chart"]["result"][0]["meta"]["exchangeTimezoneName"] = "Europe/London"
    df, _ = externos.parsear(r, hoy=dt.date(2025, 1, 1))
    assert list(df.index.strftime("%Y-%m-%d %a")) == ["2024-07-02 Tue", "2024-12-02 Mon", "2024-12-04 Wed"]


def test_parsear_sin_adjclose_usa_factor_1_y_descarta_hoy():
    df, _ = externos.parsear(_respuesta(), hoy=dt.date(2024, 1, 5))
    assert df.index[-1] == pd.Timestamp("2024-01-03", tz="UTC")
    assert df["close"].tolist() == [101.0, 102.0]


def test_parsear_corrige_velas_imposibles_y_las_cuenta():
    df, malas = externos.parsear(_respuesta(high=[100.5, 103.0, 104.0, 105.0]), hoy=dt.date(2025, 1, 1))
    assert malas == 1
    assert df.iloc[0]["high"] == 101.0  # cubre apertura y cierre
    assert data._inconsistentes(df) == 0


def test_parsear_sin_velas_es_un_error_claro():
    with pytest.raises(ValueError, match="no devolvió velas"):
        externos.parsear({"chart": {"result": None, "error": {"code": "Not Found"}}})


def test_guardar_y_cargar_con_bt_data(tmp_path):
    df, malas = externos.parsear(_respuesta(adj=[50.5, 51.0, 51.5, 52.0]), hoy=dt.date(2025, 1, 1))
    ruta = externos.guardar("GLD", df, malas, base=tmp_path / "k", base_resumen=tmp_path / "r")
    assert ruta.name == "externo-GLD-1d.csv"
    leido = data.cargar("GLD", "1d", "externo", base=tmp_path / "k")
    assert list(leido.index) == list(df.index)
    assert np.allclose(leido.to_numpy(), df.to_numpy())
    resumen = json.loads((tmp_path / "r" / "GLD.json").read_text(encoding="utf-8"))
    assert resumen["ticker"] == "GLD" and resumen["desde"] == "2024-01-02" and resumen["velas"] == 3


def test_calidad_habiles_no_cuenta_el_fin_de_semana():
    idx = pd.bdate_range("2024-01-01", "2024-01-31", tz="UTC")
    df = pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1.0}, index=idx)
    assert data.calidad(df, 1440)["huecos"] > 0
    assert data.calidad(df, 1440, habiles=True)["huecos"] == 0
    assert data.calidad(df.drop(idx[3]), 1440, habiles=True)["huecos"] == 1


def _spec(**cambios):
    d = {
        "id": "2027-01-02-x", "estado": "pre-registrada", "hipotesis": "h", "medicion": True,
        "horizonte": {"tipo": "diario"},
        "estrategia": {"modulo": "tendencia_donchian", "params": {}},
        "universo": {"mercado": "externo", "simbolos": ["GLD", "EURUSD"], "intervalo": "1d", "funding": False},
        "config": {"timeout_velas": 7},
        "criterio_aprobacion": {"n_minimo": 100},
    }
    for k, v in cambios.items():
        if k.startswith("u_"):
            d["universo"][k[2:]] = v
        else:
            d[k] = v
    return d


def test_spec_externa_valida():
    s = desde_dict(_spec())
    assert s.mercado == "externo" and not s.funding and s.medicion


@pytest.mark.parametrize("cambios, mensaje", [
    ({"medicion": False}, "medicion: true"),
    ({"u_intervalo": "4h"}, "sólo tiene velas de 1d"),
    ({"u_funding": True}, "funding"),
    ({"u_simbolos": ["GLD", "BTCUSDT"]}, "sin fuente externa"),
    ({"u_historia_spot": True}, "historia_spot"),
])
def test_spec_externa_invalida(cambios, mensaje):
    with pytest.raises(SpecInvalida, match=mensaje):
        desde_dict(_spec(**cambios))


def test_evaluar_corre_con_velas_externas(tmp_path, monkeypatch):
    """De punta a punta: velas externas sintéticas en caché → bt.evaluar da un veredicto y nunca un nivel."""
    from bt import evaluar

    rng = np.random.default_rng(54)
    idx = pd.bdate_range("2005-01-03", "2026-06-30", tz="UTC")
    for s in ("GLD", "EURUSD"):
        c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(idx))))
        o = np.r_[c[0], c[:-1]]
        df = pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.004, "low": np.minimum(o, c) * 0.996,
                           "close": c, "volume": 0.0}, index=idx)
        externos.guardar(s, df, 0, base=tmp_path / "k", base_resumen=tmp_path / "r")
    spec = desde_dict(_spec(ventana_desarrollo={"desde": "2006-01-01"}))
    ev = evaluar.evaluar(spec, cargar_velas=lambda s, i, m: data.cargar(s, i, m, base=tmp_path / "k"),
                         base=tmp_path / "res")
    assert ev["veredicto"] in {"RECHAZADA", "NO_CONCLUYENTE", "OBSERVACION", "APROBADA"}
    assert ev["nivel"] is None or ev["soloMedicion"]
    assert ev["soloMedicion"] and "carteraMarginal" not in ev
    assert ev["desarrollo"]["calidadDatos"]["GLD"]["huecos"] == 0
    # El reporte y la línea de decisiones.md se arman igual que con velas de Binance.
    assert "2027-01-02-x" in evaluar.reporte_md(ev) and "2027-01-02-x" in evaluar.linea_decisiones(ev)
