"""Regla nueva de robustez (#203): specs con id desde 2026-12-23. Las anteriores no cambian."""
import copy

from bt.engine import Trade
from bt.evaluar import _criterios_desarrollo
from bt.metrics import cortar_mejores, informe, robustez
from bt.spec import desde_dict, regla_nueva

BASE = {
    "id": "2026-11-01-prueba",
    "estado": "pre-registrada",
    "hipotesis": "La tendencia diaria persiste.",
    "horizonte": {"tipo": "diario"},
    "estrategia": {"modulo": "tendencia_donchian", "params": {"entrada": 20, "salida": 10}},
    "universo": {"mercado": "futures", "simbolos": ["AAAUSDT"], "intervalo": "1d", "funding": True},
    "config": {"fee_pct_por_lado": 0.001, "timeout_velas": 7},
    "ventana_desarrollo": {"desde": "2020-01-01"},
    "criterio_aprobacion": {"n_minimo": 10},
}


def tr(r, dia):
    return Trade(1, dia, dia, dia, 100, 95, None, None, "TP", r, 0.0, r, 0.0, 1)


def _spec(sid, **cr):
    d = copy.deepcopy(BASE)
    d["id"] = sid
    d["criterio_aprobacion"] = {"n_minimo": 10, **cr}
    return desde_dict(d)


def test_corte_es_el_1_por_ciento_con_minimo_1():
    assert cortar_mejores(1000) == 10 and cortar_mejores(300) == 3
    assert cortar_mejores(50) == 1 and cortar_mejores(0) == 1
    ts = [tr(float(i), "2024-01-01") for i in range(300)]
    assert robustez(ts, sacar_mejores=None)["sinMejores"] == 3
    assert robustez(ts)["sinMejores"] == 10  # la regla vieja sigue siendo el valor por defecto


def test_regla_nueva_solo_por_fecha_del_id():
    assert not regla_nueva("2026-12-22-algo") and regla_nueva("2026-12-23-algo") and regla_nueva("2027-01-05-x")


def test_tramos_sin_signo_ni_dispersion_con_regla_nueva():
    dias = [f"2024-{m:02d}-01" for m in range(1, 13)]
    mixtos = [tr(1.0 if i < 6 else -0.8, d) for i, d in enumerate(dias)]
    vieja = informe({"conservador": mixtos, "optimista": mixtos})
    nueva = informe({"conservador": mixtos, "optimista": mixtos}, regla_tramos=False)
    assert any("signo" in x for x in vieja["porQueNoConcluyente"])
    assert not any("signo" in x or "dispersión" in x for x in nueva["porQueNoConcluyente"])


def test_tres_de_cuatro_tramos_positivos():
    sid = "2026-12-23-prueba"
    s = _spec(sid, ic95_excluye_cero=False, supera_nulo_p95=False)
    assert s.criterio.tramos_positivos_minimo == 3
    base = {"global": {"n": 100, "avgRNeto": 0.1, "ic95": None}, "concluyente": True, "porQueNoConcluyente": [],
            "nulo": {"p95": None}, "duracionMedianaDias": 2}

    def ok(positivos, total=4):
        tramos = [{"avgRNeto": 0.1 if i < positivos else -0.1} for i in range(total)]
        c = [x for x in _criterios_desarrollo(s, base | {"porTramo": tramos}) if x["criterio"].startswith("tramos")]
        return c[0]["ok"]

    assert ok(3) and ok(4) and not ok(2)
    assert ok(2, total=2) and not ok(1, total=2)  # con menos de 4 tramos se exigen todos


def test_spec_vieja_conserva_la_regla_anterior():
    s = _spec("2026-11-01-vieja")
    assert s.criterio.tramos_positivos_minimo == 0
