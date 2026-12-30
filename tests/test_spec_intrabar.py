"""#204: una spec puede pedir el modo `intrabar` con velas de 1m (y declarar su comisión en R)."""

import dataclasses

import pandas as pd
import pytest

from bt import data, evaluar, run
from bt.spec import SpecInvalida, desde_dict

COMISION = {"esperada": 0.15, "por_que_supera": "el edge bruto esperado es el doble de la comisión"}


def _dict(intervalo="15m", intrabar="1m", comision=COMISION, mercado="futures", **uni):
    u = {"mercado": mercado, "simbolos": ["BTCUSDT"], "intervalo": intervalo, **uni}
    if intrabar is not None:
        u["intrabar"] = intrabar
    d = {
        "id": "x", "estado": "pre-registrada", "hipotesis": "h", "horizonte": {"tipo": "scalp"},
        "estrategia": {"modulo": "donchian_breakout", "params": {}}, "universo": u,
        "config": {"timeout_velas": 20}, "ventana_desarrollo": {"desde": "2025-06-01"},
        "criterio_aprobacion": {"n_minimo": 1},
    }
    if comision is not None:
        d["comision_en_r"] = comision
    return d


def test_spec_con_intrabar_carga():
    sp = desde_dict(_dict())
    assert sp.intrabar == "1m"
    assert sp.comision_en_r == {"esperada": 0.15, "por_que_supera": COMISION["por_que_supera"]}


def test_sin_el_campo_queda_igual_que_antes():
    sp = desde_dict(_dict(intrabar=None, comision=None, intervalo="1d"))
    assert sp.intrabar is None and sp.comision_en_r is None


@pytest.mark.parametrize("cambio, texto", [
    ({"intrabar": "5m"}, "universo.intrabar"),
    ({"intervalo": "1h"}, "sólo vale con señal"),
    ({"intervalo": "1d"}, "sólo vale con señal"),
    ({"mercado": "spot"}, "futuros"),
    ({"comision": None}, "comision_en_r.esperada"),
    ({"comision": {"esperada": 0.15}}, "por_que_supera"),
    ({"comision": {"esperada": 0.15, "por_que_supera": "  "}}, "por_que_supera"),
    ({"comision": {"esperada": 0, "por_que_supera": "x"}}, "comision_en_r.esperada"),
    ({"comision": {"esperada": 2, "por_que_supera": "x"}}, "comision_en_r.esperada"),
    ({"comision": {"esperada": True, "por_que_supera": "x"}}, "comision_en_r.esperada"),
])
def test_validacion_de_intrabar(cambio, texto):
    with pytest.raises(SpecInvalida, match=texto):
        desde_dict(_dict(**cambio))


def test_comision_sin_intrabar_es_error():
    with pytest.raises(SpecInvalida, match="sólo se usa junto"):
        desde_dict(_dict(intrabar=None))


# ---- evaluar: carga 1m y se lo pasa al motor ----

def _velas(freq, n):
    idx = pd.date_range("2025-06-01", periods=n, freq=freq, tz="UTC", name="open_time")
    return pd.DataFrame({"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0, "volume": 1.0}, index=idx)


def _tramo(sp, cargar):
    return evaluar._tramo(sp, cargar, lambda s: None, holdout=False)


def test_evaluar_pasa_las_velas_de_1m_al_motor(monkeypatch):
    vistos = []
    real = run.correr

    def espia(*a, **k):
        vistos.append(k.get("intrabar"))
        return real(*a, **k)

    monkeypatch.setattr(run, "correr", espia)
    sp = dataclasses.replace(desde_dict(_dict()), funding=False)
    m1 = _velas("1min", 3000)
    pedidos = []

    def cargar(s, i, m="futures"):
        pedidos.append(i)
        return m1 if i == "1m" else _velas("15min", 200)

    _tramo(sp, cargar)
    assert "1m" in pedidos
    assert vistos and vistos[0] is m1


def test_sin_intrabar_no_se_piden_velas_de_1m(monkeypatch):
    sp = dataclasses.replace(desde_dict(_dict(intrabar=None, comision=None)), funding=False)
    pedidos = []

    def cargar(s, i, m="futures"):
        pedidos.append(i)
        return _velas("15min", 200)

    _tramo(sp, cargar)
    assert pedidos == ["15m"]


def test_sin_velas_de_1m_falla_claro():
    sp = dataclasses.replace(desde_dict(_dict()), funding=False)

    def cargar(s, i, m="futures"):
        if i == "1m":
            raise FileNotFoundError("data/klines/x_1m.csv no existe")
        return _velas("15min", 200)

    with pytest.raises(evaluar.SinIntrabar, match="intrabar 1m.*--bajar"):
        _tramo(sp, cargar)


def test_bajar_pide_1m_solo_si_la_spec_lo_pide(monkeypatch):
    llamadas = []
    monkeypatch.setattr(data, "descargar", lambda s, i, d, m="futures": llamadas.append((s, i, d)) or s)
    monkeypatch.setattr(data, "descargar_funding", lambda s, d: s)
    evaluar.bajar(desde_dict(_dict()))
    assert ("BTCUSDT", "1m", "2025-06") in llamadas and ("BTCUSDT", "15m", "2020-01") in llamadas
    llamadas.clear()
    evaluar.bajar(desde_dict(_dict(intrabar=None, comision=None)))
    assert [x[1] for x in llamadas] == ["15m"]


def test_sin_1m_falla_tambien_con_universo_tolerante():
    sp = dataclasses.replace(desde_dict(_dict()), funding=False, miembros={"BTCUSDT": ["2025-06"]})
    assert sp.tolerante

    def cargar(s, i, m="futures"):
        if i == "1m":
            raise FileNotFoundError("no existe")
        return _velas("15min", 200)

    with pytest.raises(evaluar.SinIntrabar):
        _tramo(sp, cargar)


def test_intrabar_exige_desde():
    d = _dict()
    d["ventana_desarrollo"] = {}
    with pytest.raises(SpecInvalida, match="ventana_desarrollo.desde"):
        desde_dict(d)


def test_sin_el_campo_el_motor_recibe_none():
    sp = dataclasses.replace(desde_dict(_dict(intrabar=None, comision=None)), funding=False)
    vistos = []
    real = run.correr
    import bt.run as r

    def espia(*a, **k):
        vistos.append(k.get("intrabar", "ausente"))
        return real(*a, **k)

    r.correr = espia
    try:
        _tramo(sp, lambda s, i, m="futures": _velas("15min", 200))
    finally:
        r.correr = real
    assert vistos == [None]
