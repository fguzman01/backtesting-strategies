"""#201 paso 2: el EE agrupado decide sólo en specs con id desde EE_AGRUPADO_DESDE; las viejas, el ingenuo."""
import copy

from bt.evaluar import _criterios_desarrollo
from bt.spec import EE_AGRUPADO_DESDE, desde_dict, ee_agrupado_decide
from test_regla_robustez import BASE


def _spec(sid, **cr):
    d = copy.deepcopy(BASE)
    d["id"] = sid
    d["criterio_aprobacion"] = {"n_minimo": 10, **cr}
    return desde_dict(d)


# avgR +0.10: el IC ingenuo excluye el cero, el agrupado (más ancho) no.
G = {"n": 100, "avgRNeto": 0.10, "ic95": (0.02, 0.18), "ic95Agrupado": (-0.05, 0.25)}
D = {"global": G, "concluyente": True, "porQueNoConcluyente": [], "porTramo": [],
     "nulo": {"p95": 0.0}, "duracionMedianaDias": 1.0}


def _ok(sid, nombre, **cr):
    cs = _criterios_desarrollo(_spec(sid, **cr), D, n_pruebas=1)
    return next(c["ok"] for c in cs if c["criterio"].startswith(nombre))


def test_fecha_de_corte():
    assert not ee_agrupado_decide("2026-12-29-x") and ee_agrupado_decide(EE_AGRUPADO_DESDE + "-x")
    assert ee_agrupado_decide("2027-01-05-x")


def test_spec_vieja_decide_con_el_ingenuo_mismo_numero():
    assert _ok("2026-12-29-vieja", "avgR neto > 0 y ±2 EE", ic95_excluye_cero=True)
    cs = _criterios_desarrollo(_spec("2026-12-29-vieja", ic95_excluye_cero=True), D)
    assert "(EE agrupado)" not in " ".join(c["criterio"] for c in cs)


def test_spec_nueva_decide_con_el_agrupado():
    assert not _ok("2026-12-30-nueva", "avgR neto > 0 y ±2 EE", ic95_excluye_cero=True)


def test_ajuste_por_pruebas_usa_el_agrupado_solo_en_nuevas():
    G2 = G | {"ic95": (0.0, 0.2), "ic95Agrupado": (-0.4, 0.6)}  # EE 0.05 ingenuo vs 0.25 agrupado
    d = D | {"global": G2}
    kw = {"ic95_excluye_cero": False, "ajuste_por_pruebas": True}
    viejo = next(c for c in _criterios_desarrollo(_spec("2026-12-29-a", **kw), d, 1) if "ajustado" in c["criterio"])
    nuevo = next(c for c in _criterios_desarrollo(_spec("2026-12-30-a", **kw), d, 1) if "ajustado" in c["criterio"])
    assert viejo["ok"] and not nuevo["ok"]


def test_auditor_mide_el_borde_con_el_ic_que_decidio():
    from bt import auditoria

    def ev(ic_ing, ic_agr):
        return {"veredicto": "RECHAZADA",
                "criterios": [{"criterio": "avgR neto > 0 y ±2 EE (EE agrupado) fuera del cero", "ok": False}],
                "desarrollo": {"global": {"ic95": ic_ing, "ic95Agrupado": ic_agr}}}

    evs = {"2026-12-30-n": ev([0.02, 0.2], [-0.3, 0.5]), "2026-12-29-v": ev([-0.3, 0.5], [0.0, 0.1])}
    c = auditoria.chequear_rechazos_al_borde(evs)
    assert c.detalle == []  # la nueva falló por 0.3R (agrupado), la vieja por 0.3R (ingenuo): ninguna al borde
    evs = {"2026-12-30-n": ev([0.02, 0.2], [-0.01, 0.5])}
    assert "0.010R" in auditoria.chequear_rechazos_al_borde(evs).detalle[0]
