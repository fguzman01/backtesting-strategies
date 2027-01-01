"""Ventana de desarrollo propia para perpetuos no cripto (#240, reglas-de-medicion.md § Ventana no cripto)."""

import copy

import numpy as np
import pandas as pd
import pytest

from bt import evaluar as ev_mod
from bt import tradfi, universo
from bt.spec import SpecInvalida, desde_dict
from bt.splits import HOLDOUT_DESDE, resolver_ventana

CORTE = tradfi.CORTE_NO_CRIPTO

BASE = {
    "id": "2027-01-02-prueba-no-cripto",
    "estado": "pre-registrada",
    "hipotesis": "Prueba del motor: ventana no cripto.",
    "horizonte": {"tipo": "diario"},
    "familia": "prueba-no-cripto",
    "medicion": True,
    "solo_desarrollo": True,
    "ventana_no_cripto": True,
    "estrategia": {"modulo": "tendencia_donchian", "params": {"entrada": 20, "salida": 10}},
    "universo": {"mercado": "futures", "simbolos": ["AAPLUSDT", "SPYUSDT"], "intervalo": "1d", "funding": False},
    "config": {"fee_pct_por_lado": 0.0004, "timeout_velas": 7},
    "criterio_aprobacion": {"n_minimo": 5, "ic95_excluye_cero": False, "concluyente": False,
                            "supera_nulo_p95": False},
}


def con(**cambios):
    d = copy.deepcopy(BASE)
    for ruta, v in cambios.items():
        nodo = d
        *pre, ult = ruta.split("__")
        for k in pre:
            nodo = nodo[k]
        nodo[ult] = v
    return d


# ── bt.splits ────────────────────────────────────────────────────────────────

def test_ventana_no_cripto_no_se_recorta_en_el_holdout_y_termina_en_el_corte():
    v = resolver_ventana("2026-01-05", "2027-06-01", corte_no_cripto=CORTE)
    assert v.desde == pd.Timestamp("2026-01-05", tz="UTC") and v.desde > HOLDOUT_DESDE
    assert v.hasta == CORTE and v.tramo == "desarrollo-no-cripto" and "2027-01-01" in v.aviso


def test_ventana_no_cripto_que_termina_antes_del_corte_queda_igual():
    v = resolver_ventana("2026-04-01", "2026-10-01", corte_no_cripto=CORTE)
    assert v.hasta == pd.Timestamp("2026-10-01", tz="UTC") and v.aviso is None


def test_ventana_no_cripto_sin_holdout_ni_datos_despues_del_corte():
    with pytest.raises(ValueError, match="no tiene holdout"):
        resolver_ventana("2026-01-05", "2027-06-01", holdout=True, corte_no_cripto=CORTE)
    with pytest.raises(ValueError, match="después del corte"):
        resolver_ventana("2027-01-02", "2027-06-01", corte_no_cripto=CORTE)


def test_sin_corte_la_regla_de_siempre_no_cambia():
    with pytest.raises(ValueError, match="entera en el holdout"):
        resolver_ventana("2026-01-05", "2027-06-01")


# ── bt.tradfi ────────────────────────────────────────────────────────────────

def test_la_lista_no_cripto_cubre_lo_que_el_universo_excluye():
    assert universo.NO_CRIPTO <= tradfi.SIMBOLOS_NO_CRIPTO


def test_acciones_eeuu_sin_apalancados_ni_cripto_ni_pre_ipo():
    fuera = {"TQQQ", "SQQQ", "SOXL", "SOXS", "TZA", "UVXY", "TBT", "TMF", "KORU", "NVDL", "TSLL", "MSTU",
             "AMDL", "MUU", "IBIT", "BITO", "SPCX", "OPENAI", "ANTHROPIC", "BTC", "ETH"}
    assert not tradfi.ACCIONES_EEUU & fuera
    assert tradfi.es_no_cripto("AAPLUSDT") and tradfi.es_no_cripto("xauusdt")
    assert not tradfi.es_no_cripto("BTCUSDT")


# ── bt.spec ──────────────────────────────────────────────────────────────────

def test_spec_no_cripto_valida():
    s = desde_dict(BASE)
    assert s.ventana_no_cripto and s.medicion and s.solo_desarrollo
    assert not desde_dict(con(ventana_no_cripto=False)).ventana_no_cripto


@pytest.mark.parametrize("cambio, texto", [
    ({"solo_desarrollo": False}, "solo_desarrollo"),
    ({"universo__simbolos": ["AAPLUSDT", "BTCUSDT"]}, "BTCUSDT"),
    ({"ventana_no_cripto": "sí"}, "true o false"),
    ({"universo__historia_spot": True}, "historia_spot"),
])
def test_spec_no_cripto_invalida(cambio, texto):
    with pytest.raises(SpecInvalida, match=texto):
        desde_dict(con(**cambio))


def test_spec_no_cripto_rechaza_universo_dinamico():
    d = con()
    d["universo"].pop("simbolos")
    d["universo"]["dinamico"] = {"top": 20}
    with pytest.raises(SpecInvalida, match="lista fija"):
        desde_dict(d)


# ── bt.evaluar de punta a punta ──────────────────────────────────────────────

def _mercado(semilla):
    rng = np.random.default_rng(semilla)
    idx = pd.date_range("2025-12-01", "2027-03-31", freq="1D", tz="UTC", name="time")
    close = 100 * np.exp(np.cumsum(rng.normal(0.002, 0.02, len(idx))))
    open_ = np.concatenate([[100.0], close[:-1]])
    r = np.abs(rng.normal(0, 0.01, len(idx))) * close
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) + r,
                         "low": np.minimum(open_, close) - r, "close": close, "volume": 1.0}, index=idx)


@pytest.fixture
def mundo():
    datos = {"AAPLUSDT": _mercado(1), "SPYUSDT": _mercado(2)}
    return (lambda s, i, m: datos[s]), (lambda s: None)


def test_evaluar_no_cripto_mide_2026_sin_mirar_holdout_ni_lo_posterior(mundo, tmp_path):
    cv, cf = mundo
    ev = ev_mod.evaluar(desde_dict(BASE), cv, cf, base=tmp_path)
    assert ev["holdout"] is None and ev["soloDesarrollo"] and ev["veredicto"] in ("NO_CONCLUYENTE", "RECHAZADA")
    desde, hasta = (pd.Timestamp(x) for x in ev["desarrollo"]["ventana"])
    assert desde > HOLDOUT_DESDE  # no se recortó en 2025-09-09
    assert hasta < CORTE  # no usó nada de 2027
    assert ev["desarrollo"]["global"]["n"] > 0
    assert {f["tramo"] for f in ev["desarrollo"]["filas"]} == {"desarrollo-no-cripto"}


def test_control_negativo_sin_la_ventana_no_hay_desarrollo(mundo, tmp_path):
    cv, cf = mundo
    d = con(ventana_no_cripto=False)
    d["ventana_desarrollo"] = {"desde": "2026-01-01"}
    with pytest.raises(ValueError, match="entera en el holdout"):
        ev_mod.evaluar(desde_dict(d), cv, cf, base=tmp_path)
