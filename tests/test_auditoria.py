import copy
import json
import subprocess
from pathlib import Path

import pytest
import yaml

from bt import auditoria
from bt.auditoria import AVISO, FALLA, OK
from bt.evaluar import anotar_en_decisiones, linea_decisiones

SPEC = {
    "id": "2026-11-01-x",
    "estado": "pre-registrada",
    "hipotesis": "Algo persiste. Más texto.",
    "horizonte": {"tipo": "diario"},
    "estrategia": {"modulo": "tendencia_donchian", "params": {}},
    "universo": {"mercado": "futures", "simbolos": ["AUSDT"], "intervalo": "1d"},
    "config": {"timeout_velas": 7},
    "criterio_aprobacion": {"n_minimo": 10},
}


def ev(sid="2026-11-01-x", veredicto="RECHAZADA", holdout=None, dev_ok=False, modulo="tendencia_donchian"):
    s = copy.deepcopy(SPEC) | {"id": sid}
    s["estrategia"]["modulo"] = modulo
    g = {"n": 50, "avgRNeto": 0.1, "ic95": [-0.1, 0.3]}
    return {
        "id": sid, "fecha": "2026-11-01T00:00:00+00:00", "veredicto": veredicto, "spec": s,
        "motivos": [] if dev_ok else ["desarrollo: falla «x» (y)"],
        "criterios": [{"criterio": "x", "valor": "y", "ok": dev_ok}],
        "desarrollo": {"global": g}, "holdout": holdout,
    }


def git(raiz, *a):
    subprocess.run(["git", "-C", str(raiz), *a], check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "t@t")
    git(tmp_path, "config", "user.name", "t")
    for d in ("specs", "results/evaluaciones", "src/bt/strategies", "tests", "02-DOCS"):
        (tmp_path / d).mkdir(parents=True)
    tabla = "# D\n\n| Pregunta | Veredicto | Cuándo | Reporte |\n|---|---|---|---|\n"
    (tmp_path / "02-DOCS" / "decisiones.md").write_text(tabla)
    return tmp_path


def escribir_spec(raiz, d=SPEC):
    (raiz / "specs" / f"{d['id']}.yaml").write_text(yaml.safe_dump(d))


def escribir_ev(raiz, e):
    (raiz / "results" / "evaluaciones" / f"{e['id']}.json").write_text(json.dumps(e))


def por_nombre(chequeos):
    return {c.nombre: c for c in chequeos}


def test_repo_limpio_pasa(repo):
    escribir_spec(repo)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "spec")
    e = ev()
    escribir_ev(repo, e)
    anotar_en_decisiones(e, repo / "02-DOCS" / "decisiones.md")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "evaluación")
    ch = auditoria.auditar(repo)
    assert all(c.estado != FALLA for c in ch), auditoria.informe_md(ch)
    assert por_nombre(ch)["Pre-registro antes de evaluar"].estado == OK
    assert por_nombre(ch)["Brain actualizado con cada evaluación"].estado == OK


def test_spec_editada_despues_de_evaluar(repo):
    escribir_spec(repo)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "spec")
    escribir_ev(repo, ev())
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "evaluación")
    d = copy.deepcopy(SPEC)
    d["criterio_aprobacion"]["n_minimo"] = 5  # aflojar el criterio después de ver el número
    escribir_spec(repo, d)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "ajuste")
    c = por_nombre(auditoria.auditar(repo))["Pre-registro antes de evaluar"]
    assert c.estado == FALLA and "modificó después" in c.detalle[0]


def test_spec_y_evaluacion_en_el_mismo_commit(repo):
    escribir_spec(repo)
    escribir_ev(repo, ev())
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "todo junto")
    c = por_nombre(auditoria.auditar(repo))["Pre-registro antes de evaluar"]
    assert c.estado == FALLA and "antes de la evaluación" in c.detalle[0]


def test_holdout_sin_pasar_desarrollo(repo):
    escribir_ev(repo, ev(holdout={"global": {"n": 5}}, dev_ok=False))
    c = por_nombre(auditoria.auditar(repo))["Holdout: sólo si pasa desarrollo, una vez"]
    assert c.estado == FALLA


def test_holdout_mirado_dos_veces(repo):
    escribir_ev(repo, ev(veredicto="APROBADA", holdout={"global": {"n": 5}}, dev_ok=True))
    fila = {"nota": "evaluacion 2026-11-01-x (holdout)"}
    (repo / "results" / "mediciones.jsonl").write_text(json.dumps(fila) + "\n" + json.dumps(fila) + "\n")
    c = por_nombre(auditoria.auditar(repo))["Holdout: sólo si pasa desarrollo, una vez"]
    assert c.estado == FALLA and "2 veces" in c.detalle[0]


def test_approved_inconsistente(repo):
    (repo / "results" / "approved.json").write_text(json.dumps({"estrategias": [{"id": "inventada"}]}))
    escribir_ev(repo, ev(sid="2026-11-02-y", veredicto="APROBADA", holdout={"global": {}}, dev_ok=True))
    c = por_nombre(auditoria.auditar(repo))["approved.json coincide con las evaluaciones"]
    assert c.estado == FALLA
    assert any("inventada" in d for d in c.detalle) and any("PR pendiente" in d for d in c.detalle)


def test_estrategia_sin_test_de_lookahead(repo):
    (repo / "src/bt/strategies/nueva.py").write_text("def senales(df): ...\n")
    (repo / "tests/test_otra.py").write_text("chequear_lookahead(otra.senales, df)\n")
    c = por_nombre(auditoria.auditar(repo))["Toda estrategia tiene test de look-ahead"]
    assert c.estado == FALLA and "nueva" in c.detalle[0]
    (repo / "tests/test_nueva.py").write_text("chequear_lookahead(nueva.senales, df)\n")
    assert por_nombre(auditoria.auditar(repo))["Toda estrategia tiene test de look-ahead"].estado == OK


def test_bitacora_no_determinista(repo):
    base = {"commit": "abc", "strategy": "s", "symbol": "X", "interval": "1d", "desde": "a", "hasta": "b",
            "config": {"fee": 1}, "n": 10}
    filas = [base | {"avgRNeto": 0.1}, base | {"avgRNeto": 0.2}, base | {"commit": "abc+cambios", "avgRNeto": 9}]
    (repo / "results" / "mediciones.jsonl").write_text("\n".join(json.dumps(f) for f in filas) + "\n")
    c = por_nombre(auditoria.auditar(repo))["Bitácora: misma config, mismo número"]
    assert c.estado == FALLA and len(c.detalle) == 1


def test_muchas_variantes_avisa_data_snooping(repo):
    for i in range(5):
        escribir_ev(repo, ev(sid=f"2026-11-0{i + 1}-v{i}"))
    c = por_nombre(auditoria.auditar(repo))["Cuántas pruebas se hicieron (data snooping)"]
    assert c.estado == AVISO and "5 variantes" in c.detalle[1]


def test_snooping_no_cuenta_solo_medicion_como_aprobadas(repo):
    (repo / "results" / "approved.json").write_text(json.dumps({"estrategias": [{"id": "2026-11-01-a"}]}))
    escribir_ev(repo, ev(sid="2026-11-01-a", veredicto="APROBADA", holdout={"global": {}}, dev_ok=True))
    for sid in ("2026-11-02-m", "2026-11-03-m"):
        escribir_ev(repo, ev(sid=sid, veredicto="OBSERVACION", holdout={"global": {}}, dev_ok=True)
                    | {"soloMedicion": True})
    chequeos = por_nombre(auditoria.auditar(repo))
    snooping = chequeos["Cuántas pruebas se hicieron (data snooping)"]
    assert "hay 1 aprobadas" in snooping.detalle[0]
    # chequear_aprobadas mantiene su comportamiento: las soloMedicion no se exigen en approved.json
    assert chequeos["approved.json coincide con las evaluaciones"].estado == OK


def test_linea_de_decisiones_y_no_duplica(repo):
    e = ev()
    linea = linea_decisiones(e)
    assert linea.startswith("| Algo persiste (`2026-11-01-x`) | **RECHAZADA.**")
    assert "No pasa: «x» (y)" in linea and "falla" not in linea
    ruta = repo / "02-DOCS" / "decisiones.md"
    anotar_en_decisiones(e, ruta)
    anotar_en_decisiones(e, ruta)
    assert ruta.read_text().count("`2026-11-01-x`") == 1


def test_cli_sale_con_1_si_hay_violaciones(repo, capsys):
    (repo / "src/bt/strategies/nueva.py").write_text("")
    salida = repo / "out.json"
    assert auditoria.main(["--raiz", str(repo), "--json", str(salida)]) == 1
    assert json.loads(salida.read_text())[4]["estado"] == FALLA
    assert "violaciones" in capsys.readouterr().out


def test_el_repo_real_cumple():
    assert all(c.estado != FALLA for c in auditoria.auditar(Path("."))), auditoria.informe_md(
        auditoria.auditar(Path(".")))


def _con_dev(e, ventana, ic, tramos=(), calidad=None, nulo=None):
    e["desarrollo"] = {"global": {"n": 50, "avgRNeto": 0.05, "ic95": ic}, "ventana": ventana,
                       "porTramo": [{"n": n} for n in tramos], "nulo": {"p95": nulo}}
    if calidad is not None:
        e["desarrollo"]["calidadDatos"] = calidad
    return e


def test_ventana_corta_sin_bajista_y_poca_potencia(repo):
    escribir_ev(repo, _con_dev(ev(), ["2023-01-01", "2025-09-01"], [-0.2, 0.3], tramos=(10, 40)))
    c = por_nombre(auditoria.auditar(repo))["Ventana y potencia estadística"]
    texto = " ".join(c.detalle)
    assert c.estado == AVISO
    assert "años" in texto and "2022" in texto and "comisión" in texto and "tramo(s)" in texto


def test_ventana_buena_pasa(repo):
    escribir_ev(repo, _con_dev(ev(), ["2020-01-01", "2025-09-08"], [0.01, 0.15], tramos=(60, 60)))
    assert por_nombre(auditoria.auditar(repo))["Ventana y potencia estadística"].estado == OK


def test_saltos_grandes_no_son_error(repo):
    rally = {"AUSDT": {"duplicadas": 0, "saltos": 3, "inconsistentes": 0, "huecosPct": 0}}
    escribir_ev(repo, _con_dev(ev(), ["2020-01-01", "2025-09-08"], [0.01, 0.1], calidad=rally))
    assert por_nombre(auditoria.auditar(repo))["Calidad de los datos usados"].estado == OK


def test_velas_imposibles_son_error(repo):
    malo = {"AUSDT": {"duplicadas": 0, "saltos": 0, "inconsistentes": 1, "huecosPct": 0}}
    escribir_ev(repo, _con_dev(ev(), ["2020-01-01", "2025-09-08"], [0.01, 0.1], calidad=malo))
    assert por_nombre(auditoria.auditar(repo))["Calidad de los datos usados"].estado == FALLA


def test_casi_todo_por_timeout_avisa(repo):
    e = _con_dev(ev(), ["2020-01-01", "2025-09-08"], [0.01, 0.1])
    e["desarrollo"]["global"]["porMotivo"] = {"TIMEOUT": 30, "SL": 20}
    escribir_ev(repo, e)
    c = por_nombre(auditoria.auditar(repo))["La regla de salida actúa (no todo es timeout)"]
    assert c.estado == AVISO and "60%" in c.detalle[0]
    e["desarrollo"]["global"]["porMotivo"] = {"TIMEOUT": 10, "SL": 40}
    escribir_ev(repo, e)
    assert por_nombre(auditoria.auditar(repo))["La regla de salida actúa (no todo es timeout)"].estado == OK


def test_timeout_diagnosticado_no_avisa(repo):
    e = _con_dev(ev(), ["2020-01-01", "2025-09-08"], [0.01, 0.1])
    e["desarrollo"]["global"]["porMotivo"] = {"TIMEOUT": 30, "SL": 20}
    escribir_ev(repo, e)
    nombre = "La regla de salida actúa (no todo es timeout)"
    assert por_nombre(auditoria.auditar(repo))[nombre].estado == AVISO
    sid = next(iter(auditoria._evaluaciones(repo)))
    # Fuente 1: archivo aparte (para las specs ya evaluadas, que no se editan).
    ruta = repo / auditoria.DIAGNOSTICOS_TIMEOUT
    ruta.parent.mkdir(exist_ok=True)
    ruta.write_text(f'{sid}: "70% por timeout, esperado"\n', encoding="utf-8")
    assert por_nombre(auditoria.auditar(repo))[nombre].estado == OK
    # Una frase vacía no cuenta como diagnóstico.
    ruta.write_text(f'{sid}: ""\n', encoding="utf-8")
    assert por_nombre(auditoria.auditar(repo))[nombre].estado == AVISO
    ruta.unlink()
    # Fuente 2: campo `timeout_diagnosticado` en la spec.
    escribir_spec(repo, {**SPEC, "id": sid, "timeout_diagnosticado": "tope de 7 velas, esperado"})
    assert por_nombre(auditoria.auditar(repo))[nombre].estado == OK


def test_salida_tenencia_fija_no_avisa(repo):
    e = _con_dev(ev(), ["2020-01-01", "2025-09-08"], [0.01, 0.1])
    e["desarrollo"]["global"]["porMotivo"] = {"TIMEOUT": 30, "SL": 20}
    escribir_ev(repo, e)
    nombre = "La regla de salida actúa (no todo es timeout)"
    assert por_nombre(auditoria.auditar(repo))[nombre].estado == AVISO
    sid = next(iter(auditoria._evaluaciones(repo)))
    escribir_spec(repo, {**SPEC, "id": sid, "salida": "tenencia_fija"})
    assert por_nombre(auditoria.auditar(repo))[nombre].estado == OK
    # Spec de evento con 90 % de timeout: con tenencia_fija tampoco avisa; sin ella, sí.
    e["desarrollo"]["global"]["porMotivo"] = {"TIMEOUT": 90, "SL": 10}
    escribir_ev(repo, e)
    assert por_nombre(auditoria.auditar(repo))[nombre].estado == OK
    escribir_spec(repo, {**SPEC, "id": sid})
    assert por_nombre(auditoria.auditar(repo))[nombre].estado == AVISO


def test_otro_caso_sigue_avisando_si_otra_esta_diagnosticada():
    evs = {sid: {"desarrollo": {"global": {"n": 10, "porMotivo": {"TIMEOUT": 9, "SL": 1}}}} for sid in ("a", "b")}
    c = auditoria.chequear_salidas(evs, {"a"})
    assert c.estado == AVISO and len(c.detalle) == 1 and c.detalle[0].startswith("b:")


def test_calidad_de_datos(repo):
    malo = {"AUSDT": {"duplicadas": 2, "saltos": 0, "huecosPct": 0}}
    escribir_ev(repo, _con_dev(ev(), ["2020-01-01", "2025-09-08"], [0.01, 0.1], calidad=malo))
    assert por_nombre(auditoria.auditar(repo))["Calidad de los datos usados"].estado == FALLA
    huecos = {"AUSDT": {"duplicadas": 0, "saltos": 0, "huecosPct": 2.0, "huecos": 40}}
    escribir_ev(repo, _con_dev(ev(), ["2020-01-01", "2025-09-08"], [0.01, 0.1], calidad=huecos))
    assert por_nombre(auditoria.auditar(repo))["Calidad de los datos usados"].estado == AVISO


def test_rechazo_al_borde(repo):
    e = _con_dev(ev(), ["2020-01-01", "2025-09-08"], [-0.01, 0.2])
    e["criterios"] = [{"criterio": "avgR neto > 0 y ±2 EE fuera del cero", "valor": "", "ok": False},
                      {"criterio": "n ≥ 10", "valor": 50, "ok": True}]
    escribir_ev(repo, e)
    c = por_nombre(auditoria.auditar(repo))["Rechazos al borde (para revisión con criterio)"]
    assert c.estado == AVISO and "0.010R" in c.detalle[0]
    e["desarrollo"]["global"]["ic95"] = [-0.2, 0.2]  # lejos del borde
    escribir_ev(repo, e)
    assert por_nombre(auditoria.auditar(repo))["Rechazos al borde (para revisión con criterio)"].estado == OK


def test_desgaste_del_holdout(repo):
    for i in range(10):
        escribir_ev(repo, ev(sid=f"2026-11-{i + 10}-h{i}", veredicto="APROBADA", holdout={"global": {}}, dev_ok=True))
    c = por_nombre(auditoria.auditar(repo))["Desgaste del holdout"]
    assert c.estado == AVISO and "renovación" in c.detalle[1]


def test_desgaste_del_holdout_por_familia(repo):
    for i in range(3):
        escribir_ev(repo, ev(sid=f"2026-11-1{i}-t{i}", holdout={"global": {}}, modulo="tendencia_donchian"))
    escribir_ev(repo, ev(sid="2026-11-20-o", holdout={"global": {}}, modulo="otra"))
    c = por_nombre(auditoria.auditar(repo))["Desgaste del holdout"]
    assert c.estado == AVISO
    assert any("familia tendencia_donchian" in d and "3 veces" in d for d in c.detalle)
    assert not any("familia otra" in d for d in c.detalle)
    assert any("otra=1" in d for d in c.detalle)


def test_familia_usa_el_modulo_de_la_madre(repo):
    for i, mod in enumerate(["var_a", "var_b", "var_c"]):
        e = ev(sid=f"2026-11-1{i}-m{i}", holdout={"global": {}}, modulo=mod)
        e["spec"]["madre"] = {"modulo": "base"}
        escribir_ev(repo, e)
    c = por_nombre(auditoria.auditar(repo))["Desgaste del holdout"]
    assert c.estado == AVISO
    assert any("familia base" in d and "3 veces" in d for d in c.detalle)
    assert not any("var_a" in d and "familia var_a" in d for d in c.detalle)


def test_holdout_una_mirada_por_familia_no_avisa(repo):
    escribir_ev(repo, ev(sid="2026-11-10-a", holdout={"global": {}}, modulo="a"))
    escribir_ev(repo, ev(sid="2026-11-11-b", holdout={"global": {}}, modulo="b"))
    assert por_nombre(auditoria.auditar(repo))["Desgaste del holdout"].estado == OK


def test_clon_superficial_no_inventa_violaciones(repo, tmp_path_factory):
    escribir_spec(repo)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "spec")
    escribir_ev(repo, ev())
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "evaluación")
    clon = tmp_path_factory.mktemp("clon") / "r"
    subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{repo}", str(clon)], check=True)
    c = por_nombre(auditoria.auditar(clon))["Pre-registro antes de evaluar"]
    assert c.estado == AVISO and "no se pudo verificar" in c.detalle[0]


def test_robustez_avisa_si_depende_de_pocas_operaciones(repo):
    e = _con_dev(ev(), ["2020-01-01", "2025-09-08"], [0.02, 0.2])
    e["desarrollo"]["robustez"] = {"costosX": 1.5, "costos": {"avgRNeto": -0.01, "ic95": None},
                                   "sinMejores": 10, "sinTop": {"avgRNeto": 0.01, "ic95": [-0.05, 0.07]}}
    escribir_ev(repo, e)
    c = por_nombre(auditoria.auditar(repo))["Robustez: costos más altos y sin las mejores operaciones"]
    assert c.estado == AVISO and len(c.detalle) == 2


def test_robustez_de_metrics():
    from bt.engine import Trade
    from bt.metrics import robustez
    ts = [Trade(1, "d", "d", "d", 100, 95, None, None, "TP", r, 0.1, r - 0.1, 0, 1) for r in [5.0] + [0.1] * 20]
    rob = robustez(ts, sacar_mejores=1)
    assert rob["sinTop"]["n"] == 20 and rob["sinTop"]["avgRNeto"] == pytest.approx(0.0)
    assert rob["costos"]["avgRNeto"] == pytest.approx((5.0 + 0.1 * 20) / 21 - 0.15)


def test_ficha_avisa_si_falta_el_numero_sin_sesgo(tmp_path):
    from bt.auditoria import chequear_ficha

    base = {"id": "x", "nivel": "observacion", "n_pruebas": 1, "holdout_contaminado": False,
            "preregistro": {}, "max_drawdown_r": {}}
    (tmp_path / "results").mkdir()
    ruta = tmp_path / "results" / "approved.json"
    ruta.write_text(json.dumps({"estrategias": [base]}))
    c = chequear_ficha(tmp_path)
    assert c.estado == AVISO and "sin_sesgo" in " ".join(c.detalle)
    ruta.write_text(json.dumps({"estrategias": [{**base, "sin_sesgo": {"fuente": "s"}}]}))
    assert chequear_ficha(tmp_path).estado == OK


def test_madre_avisa_si_el_intervalo_contiene_el_cero(tmp_path):
    from bt.auditoria import chequear_madre

    def cmp(ic):
        return {"desarrollo": {"diferencia": 0.0, "ic95": ic}}

    (tmp_path / "results").mkdir()
    ruta = tmp_path / "results" / "approved.json"
    ruta.write_text(json.dumps({"estrategias": [{"id": "t7", "comparacion_madre": cmp([-0.137, 0.081])}]}))
    c = chequear_madre(tmp_path)
    assert c.estado == AVISO and "t7" in " ".join(c.detalle)
    ruta.write_text(json.dumps({"estrategias": [{"id": "t7", "comparacion_madre": cmp([0.02, 0.2])}]}))
    assert chequear_madre(tmp_path).estado == OK
    ruta.write_text(json.dumps({"estrategias": [{"id": "t7"}]}))
    assert chequear_madre(tmp_path).estado == OK


def test_pruebas_por_familia_avisa_con_5_sin_positivas(repo):
    for i in range(5):
        escribir_ev(repo, ev(sid=f"2026-11-1{i}-n{i}", modulo="flujo"))
    c = por_nombre(auditoria.auditar(repo))["Pruebas por familia"]
    assert c.estado == AVISO
    linea = next(d for d in c.detalle if d.startswith("flujo:"))
    for esperado in ("5 prueba(s)", "+0.100R", "z corregido 2.58", "sin ninguna positiva"):
        assert esperado in linea


def test_pruebas_por_familia_con_4_es_ok(repo):
    for i in range(4):
        escribir_ev(repo, ev(sid=f"2026-11-1{i}-n{i}", modulo="flujo"))
    c = por_nombre(auditoria.auditar(repo))["Pruebas por familia"]
    assert c.estado == OK and any("flujo: 4 prueba(s)" in d for d in c.detalle)


def test_pruebas_por_familia_con_una_positiva_es_ok(repo):
    for i in range(5):
        escribir_ev(repo, ev(sid=f"2026-11-1{i}-n{i}", modulo="flujo"))
    e = ev(sid="2026-11-20-p", modulo="flujo", veredicto="APROBADA", holdout={"global": {}}, dev_ok=True)
    escribir_ev(repo, e)
    assert por_nombre(auditoria.auditar(repo))["Pruebas por familia"].estado == OK


def test_pruebas_por_familia_ic_positivo_cuenta(repo):
    for i in range(5):
        e = ev(sid=f"2026-11-1{i}-n{i}", modulo="flujo")
        if i == 0:
            e["desarrollo"]["global"]["ic95"] = [0.05, 0.3]
        escribir_ev(repo, e)
    assert por_nombre(auditoria.auditar(repo))["Pruebas por familia"].estado == OK


def test_pruebas_por_familia_agrupa_modulos_distintos_de_la_misma_familia(repo):
    for i in range(5):
        e = ev(sid=f"2026-11-1{i}-n{i}", modulo=f"mod_{i}")
        e["spec"]["familia"] = "posicionamiento"
        escribir_ev(repo, e)
    c = por_nombre(auditoria.auditar(repo))["Pruebas por familia"]
    assert c.estado == AVISO
    assert any(d.startswith("posicionamiento: 5 prueba(s)") and "sin ninguna positiva" in d for d in c.detalle)


def test_cribado_madre_avisa_si_dice_pasa_y_no_supera(tmp_path):
    from bt.auditoria import chequear_cribado_madre

    sid = "2026-12-25-t7-salida7"
    e = {"id": sid, "spec": {"madre": {"modulo": "m"}},
         "comparacionMadre": {"desarrollo": {"diferencia": -0.042, "ic95": [-0.132, 0.048]}}}
    ok = {"id": "2026-12-26-b", "spec": {"madre": {"modulo": "m"}},
          "comparacionMadre": {"desarrollo": {"diferencia": 0.2, "ic95": [0.1, 0.3]}}}
    evs = {sid: e, ok["id"]: ok}
    docs = tmp_path / "02-DOCS"
    docs.mkdir()
    pasa = "→ **pasa el cribado: va a pre-registro completo**"
    (docs / "ideas.md").write_text(f"| 49 | x | {pasa} ({sid}) |\n| 50 | y | {pasa} ({ok['id']}) |\n",
                                   encoding="utf-8")
    (docs / "decisiones.md").write_text("", encoding="utf-8")
    c = chequear_cribado_madre(tmp_path, evs)
    assert c.estado == AVISO and len(c.detalle) == 1 and sid in c.detalle[0]
    (docs / "ideas.md").write_text(f"| 49 | x | → **no pasa el cribado** ({sid}) |\n", encoding="utf-8")
    assert chequear_cribado_madre(tmp_path, evs).estado == OK


def test_cribado_madre_control_negativo_con_las_4_variantes_de_t7():
    raiz = Path(__file__).resolve().parents[1]
    evs = auditoria._evaluaciones(raiz)
    ids = ["2026-12-25-t7-salida5", "2026-12-25-t7-salida7", "2026-12-25-t7-be1r", "2026-12-25-t7-salida7-be1r"]
    from bt.evaluar import supera_a_la_madre

    assert all(i in evs and not supera_a_la_madre(evs[i]) for i in ids)
    assert auditoria.chequear_cribado_madre(raiz, evs).estado == OK  # el texto vigente ya dice «no pasa»


_CUPO = """# Paridad del cupo con el paper del bot

Generado por `paridad-cupo.yml` el {fecha}. Sólo medición: no cambia veredictos.

### Paridad con el cupo del bot (3 por dirección)

- `2026-11-02-trend4h-tope-7d` (TREND_4H_T7), 2026-11-02 → 2026-12-28, cupo 3 por dirección: """ + (
    "backtest n=38 {bt} [-0.363, +0.739] · paper n=38 +0.224 [-0.379, +0.827]\n"
)


def _reporte_cupo(tmp_path, fecha="2026-12-28", bt="+0.188"):
    d = tmp_path / "results" / "reports"
    d.mkdir(parents=True)
    (d / "paridad-cupo.md").write_text(_CUPO.format(fecha=fecha, bt=bt))


def test_paridad_cupo_fresco_y_dentro_del_ic_ok(tmp_path):
    import datetime as dt
    _reporte_cupo(tmp_path)
    assert auditoria.chequear_paridad_cupo(tmp_path, hoy=dt.date(2026, 12, 31)).estado == OK


def test_paridad_cupo_viejo_avisa(tmp_path):
    import datetime as dt
    _reporte_cupo(tmp_path, fecha="2026-12-11")
    c = auditoria.chequear_paridad_cupo(tmp_path, hoy=dt.date(2026, 12, 31))
    assert c.estado == AVISO and "20 días" in c.detalle[0]


def test_paridad_cupo_backtest_fuera_del_ic_avisa(tmp_path):
    import datetime as dt
    _reporte_cupo(tmp_path, bt="+0.900")
    c = auditoria.chequear_paridad_cupo(tmp_path, hoy=dt.date(2026, 12, 31))
    assert c.estado == AVISO and "fuera del IC del paper" in c.detalle[0]


def test_paridad_cupo_sin_archivo_ok_y_formato_roto_avisa(tmp_path):
    assert auditoria.chequear_paridad_cupo(tmp_path).estado == OK
    d = tmp_path / "results" / "reports"
    d.mkdir(parents=True)
    (d / "paridad-cupo.md").write_text("otra cosa")
    assert auditoria.chequear_paridad_cupo(tmp_path).estado == AVISO


def _ev_adelante(sid="2026-12-31-a", **extra):
    e = ev(sid=sid, veredicto="NO_CONCLUYENTE", dev_ok=True)
    e["motivos"] = ["holdout no mirado (solo_desarrollo): sin holdout no hay veredicto de aprobación"]
    return e | {"soloDesarrollo": True, "soloMedicion": True} | extra


def test_observacion_adelante_entra_a_approved_sin_falla(repo):
    escribir_ev(repo, _ev_adelante())
    entrada = {"id": "2026-12-31-a", "nivel": "observacion", "confirmacion": "adelante"}
    (repo / "results" / "approved.json").write_text(json.dumps({"estrategias": [entrada]}))
    assert por_nombre(auditoria.auditar(repo))["approved.json coincide con las evaluaciones"].estado == OK


def test_observacion_adelante_exige_pasar_todo_y_sin_madre(repo):
    malo = _ev_adelante("2026-12-31-b")
    malo["criterios"].append({"criterio": "ajustado", "valor": "-0.01", "ok": False})
    escribir_ev(repo, malo)
    con_madre = _ev_adelante("2026-12-31-c")
    con_madre["spec"] = con_madre["spec"] | {"madre": {"nombre": "m"}}
    escribir_ev(repo, con_madre)
    entradas = [{"id": s, "nivel": "observacion", "confirmacion": "adelante"} for s in ("2026-12-31-b", "2026-12-31-c")]
    (repo / "results" / "approved.json").write_text(json.dumps({"estrategias": entradas}))
    c = por_nombre(auditoria.auditar(repo))["approved.json coincide con las evaluaciones"]
    assert c.estado == FALLA and len(c.detalle) == 2
    assert not auditoria.es_observacion_adelante(_ev_adelante() | {"veredicto": "RECHAZADA"})
