import copy
import json
from pathlib import Path

from bt.contrato import main, validar

VALIDA = {"estrategias": [{
    "id": "x", "estrategia": "m", "params": {}, "mercado": "futures", "intervalo": "4h", "simbolos": ["BTCUSDT"],
    "config": {"timeout_velas": 42}, "desarrollo": {"n": 10, "avgRNeto": 0.1, "ic95": [0.0, 0.2]},
    "holdout": {"n": 5, "avgRNeto": 0.05, "ic95": None},
    "aprobada_en": "2026-11-02", "commit": "abc", "reporte": "r.md",
    "nivel": "observacion", "n_pruebas": 2, "holdout_contaminado": True,
}]}


def test_valida():
    assert validar(VALIDA) == []


def test_detecta_campos_faltantes_y_tipos():
    d = copy.deepcopy(VALIDA)
    del d["estrategias"][0]["intervalo"]
    d["estrategias"][0]["holdout"]["ic95"] = [0.1]
    d["estrategias"][0]["config"] = {}
    d["estrategias"].append(copy.deepcopy(VALIDA["estrategias"][0]))
    errores = " ".join(validar(d))
    assert "intervalo" in errores and "ic95" in errores and "timeout_velas" in errores and "repetido" in errores


def test_nivel_y_cupo():
    d = copy.deepcopy(VALIDA)
    d["estrategias"][0]["nivel"] = "real"
    d["estrategias"][0]["max_por_direccion"] = 0
    errores = " ".join(validar(d))
    assert "nivel" in errores and "max_por_direccion" in errores


def test_el_approved_json_del_repo_cumple():
    ruta = Path("results/approved.json")
    if ruta.exists():
        assert validar(json.loads(ruta.read_text())) == []
    assert main([str(ruta)]) == 0


def test_sin_sesgo_es_opcional_pero_si_viene_se_valida():
    d = copy.deepcopy(VALIDA)
    d["estrategias"][0]["sin_sesgo"] = None
    assert validar(d) == []
    d["estrategias"][0]["sin_sesgo"] = {"fuente": "s", "universo": "dinamico top 20",
                                        "desarrollo": {"n": 9, "avgRNeto": 0.1, "ic95": [0.0, 0.2]},
                                        "holdout": {"n": 4, "avgRNeto": 0.0, "ic95": None}}
    assert validar(d) == []
    d["estrategias"][0]["sin_sesgo"]["desarrollo"]["ic95"] = [0.1]
    del d["estrategias"][0]["sin_sesgo"]["universo"]
    errores = " ".join(validar(d))
    assert "sin_sesgo.desarrollo.ic95" in errores and "sin_sesgo.universo" in errores


def test_la_aprobada_vigente_trae_el_numero_sin_sesgo():
    datos = json.loads(Path("results/approved.json").read_text())
    for e in datos["estrategias"]:
        if e.get("confirmacion") == "adelante":
            continue  # sin holdout ni control sin sesgo: se juzga hacia adelante (#202); el reporte lo declara
        assert e.get("universo_dinamico_top") or e.get("sin_sesgo"), e["id"]


def test_confirmacion_adelante_solo_observacion_y_sin_holdout():
    d = copy.deepcopy(VALIDA)
    e = d["estrategias"][0]
    e["confirmacion"] = "adelante"
    e["holdout"] = {"ventana": None, "n": 0, "avgRNeto": 0.0, "ic95": None}
    assert validar(d) == []
    e["nivel"] = "aprobada"
    assert "sólo puede ser nivel observacion" in " ".join(validar(d))
    e["nivel"] = "observacion"
    e["holdout"]["n"] = 5
    assert "holdout tiene que ir vacío" in " ".join(validar(d))
    e["holdout"]["n"] = 0
    e["confirmacion"] = "holdout"
    assert "confirmacion" in " ".join(validar(d))


def test_agregar_observacion_adelante(tmp_path):
    from bt.evaluar import agregar_observacion_adelante
    ev = json.loads(Path("results/evaluaciones/2026-12-31-t7-12h.json").read_text())
    (tmp_path / "evaluaciones").mkdir()
    (tmp_path / "evaluaciones" / "2026-12-31-t7-12h.json").write_text(json.dumps(ev))
    (tmp_path / "approved.json").write_text(Path("results/approved.json").read_text())
    e = agregar_observacion_adelante("2026-12-31-t7-12h", tmp_path)
    assert e["nivel"] == "observacion" and e["confirmacion"] == "adelante" and e["holdout"]["n"] == 0
    datos = json.loads((tmp_path / "approved.json").read_text())
    assert validar(datos) == [] and len(datos["estrategias"]) == 2
    rechazada = ev | {"id": "x-mala", "veredicto": "RECHAZADA"}
    (tmp_path / "evaluaciones" / "x-mala.json").write_text(json.dumps(rechazada))
    import pytest
    with pytest.raises(ValueError):
        agregar_observacion_adelante("x-mala", tmp_path)
