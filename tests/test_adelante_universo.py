import json

import numpy as np
import pandas as pd
import yaml

from bt import adelante, universo
from bt import evaluar as ev_mod
from bt.spec import SpecInvalida, desde_dict


def test_tabla_del_universo_sin_lookahead_y_con_historia_minima():
    vol = {
        "AAAUSDT": {"2019-09": 5, "2019-10": 5, "2019-11": 5, "2019-12": 5, "2020-01": 1},
        "BBBUSDT": {"2019-09": 1, "2019-10": 1, "2019-11": 1, "2019-12": 9, "2020-01": 9},
        "NUEVOUSDT": {"2019-11": 100, "2019-12": 100, "2020-01": 100},  # menos de 3 meses de historia en dic
    }
    t = universo.armar_tabla(vol, "2020-02", top=1)
    assert t["2019-12"] == ["AAAUSDT"]      # manda el volumen de NOVIEMBRE, no el de diciembre
    assert t["2020-01"] == ["BBBUSDT"]      # diciembre: BBB 9 > AAA 5; NUEVO todavía sin historia
    assert t["2020-02"] == ["NUEVOUSDT"]    # ya tiene nov, dic, ene
    assert universo.miembros(1, t, "2020-01") == {"BBBUSDT": {"2020-01"}, "NUEVOUSDT": {"2020-02"}}


def test_candidatos():
    assert universo.es_candidato("LUNAUSDT") and not universo.es_candidato("USDCUSDT")
    assert not universo.es_candidato("BTCUSDT_230331") and not universo.es_candidato("BTCBUSD")


def _spec(**cambios):
    d = {"id": "2026-11-03-din", "estado": "pre-registrada", "hipotesis": "x", "horizonte": {"tipo": "diario"},
         "estrategia": {"modulo": "tendencia_donchian", "params": {"entrada": 20, "salida": 10}},
         "universo": {"mercado": "futures", "dinamico": {"top": 1}, "intervalo": "1d", "funding": False},
         "config": {"fee_pct_por_lado": 0.001, "timeout_velas": 7}, "ventana_desarrollo": {"desde": "2020-01-01"},
         "criterio_aprobacion": {"n_minimo": 5, "ic95_excluye_cero": False, "concluyente": False,
                                 "supera_nulo_p95": False,
                                 "holdout": {"avgRNeto_positivo": True, "sin_mejores_no_negativo": False,
                                             "aguanta_costos": False, "fraccion_desarrollo_minima": 0}}}
    d.update(cambios)
    return d


def test_spec_dinamica_se_valida():
    s = desde_dict(_spec())
    assert s.dinamico_top == 1 and s.simbolos == []
    malo = _spec()
    malo["universo"] = {"mercado": "futures", "dinamico": {"top": 99}, "intervalo": "1d"}
    try:
        desde_dict(malo)
        raise AssertionError("tenía que fallar")
    except SpecInvalida:
        pass


def _mercado(semilla, fin="2026-10-30"):
    rng = np.random.default_rng(semilla)
    idx = pd.date_range("2019-06-01", fin, freq="1D", tz="UTC", name="time")
    close = 100 * np.exp(np.cumsum(rng.normal(0.002, 0.03, len(idx))))
    open_ = np.concatenate([[100.0], close[:-1]])
    r = np.abs(rng.normal(0, 0.015, len(idx))) * close
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) + r, "low": np.minimum(open_, close) - r,
                         "close": close, "volume": 1.0}, index=idx)


def test_universo_dinamico_solo_cuenta_los_meses_de_miembro_y_tolera_retirados(tmp_path):
    datos = {"AAAUSDT": _mercado(1), "MUERTOUSDT": _mercado(2, fin="2022-05-10")}
    meses = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13) if f"{y}-{m:02d}" <= "2026-11"]
    tabla = {m: (["MUERTOUSDT"] if m <= "2022-05" else ["AAAUSDT"]) for m in meses}
    spec = ev_mod.resolver_universo(desde_dict(_spec()), tabla)
    assert spec.simbolos == ["AAAUSDT", "MUERTOUSDT"]
    t = ev_mod._tramo(spec, lambda s, i, m: datos[s], lambda s: None, holdout=True)
    assert "MUERTOUSDT" not in t["porSimbolo"]                # en el holdout ya no existía
    assert any("MUERTOUSDT" in x for x in t["simbolosSinDatos"])
    d = ev_mod._tramo(spec, lambda s, i, m: datos[s], lambda s: None, holdout=False)
    assert d["porSimbolo"]["MUERTOUSDT"]["n"] > 0 and d["porSimbolo"]["AAAUSDT"]["n"] > 0


def test_prueba_hacia_adelante(tmp_path):
    from bt.evaluar import _tramo
    base, specs = tmp_path / "results", tmp_path / "specs"
    (base / "evaluaciones").mkdir(parents=True)
    specs.mkdir()
    d = _spec(id="2026-11-03-fija")
    d["universo"] = {"mercado": "futures", "simbolos": ["AAAUSDT"], "intervalo": "1d", "funding": False}
    (specs / "2026-11-03-fija.yaml").write_text(yaml.safe_dump(d))
    df = _mercado(3)
    cv = lambda s, i, m: df  # noqa: E731
    spec = desde_dict(d)
    ho = _tramo(spec, cv, lambda s: None, holdout=True)
    ho["ventana"][1] = "2026-03-01T00:00:00+00:00"  # como si se hubiera evaluado en marzo
    ev = {"id": "2026-11-03-fija", "desarrollo": {"global": {"avgRNeto": 0.2}}, "holdout": ho}
    (base / "evaluaciones" / "2026-11-03-fija.json").write_text(json.dumps(ev, default=str))
    foto = adelante.correr({"id": "2026-11-03-fija", "nivel": "observacion"}, base, specs, cv, lambda s: None)
    assert foto["desde"].startswith("2026-03-02") and foto["ventana"][0] >= "2026-03-02"
    assert foto["lectura"] in {"muestra_chica", "positiva", "incierta", "negativa", "positiva_peor_que_desarrollo",
                               "incierta_peor_que_desarrollo"}
    adelante.guardar("2026-11-03-fija", "observacion", foto, base)
    adelante.guardar("2026-11-03-fija", "observacion", dict(foto, filas=[]), base)  # misma fecha: reemplaza
    h = json.loads((base / "adelante" / "2026-11-03-fija.json").read_text())["historial"]
    assert len(h) == 1 and "filas" not in h[0]
    assert "2026-11-03-fija" in adelante.resumen_md(base)


def test_lectura():
    assert adelante.lectura(10, 0.5, [0.1, 0.9], 0.2, "observacion")[0] == "muestra_chica"
    assert adelante.lectura(50, 0.3, [0.1, 0.5], 0.2, "observacion") == ("positiva", "candidata a subir a aprobada")
    assert adelante.lectura(50, -0.3, [-0.5, -0.1], 0.2, "aprobada")[1].startswith("candidata a bajar")
    assert adelante.lectura(50, 0.0, [-0.1, 0.1], 0.3, "aprobada")[0] == "incierta_peor_que_desarrollo"


def test_no_cripto_confirmados_quedan_excluidos():
    for sim in ("SPCXUSDT", "DRAMUSDT", "SNXXUSDT"):
        assert not universo.es_candidato(sim)
    assert universo.es_candidato("SOLUSDT")


# --- universo «listados» (#129) ---

def _spec_listados(desde_dia=1, hasta_dia=14, **uni):
    d = _spec()
    d["universo"] = {"mercado": "futures", "listados": {"desde_dia": desde_dia, "hasta_dia": hasta_dia},
                     "intervalo": "1d", "funding": False, **uni}
    return d


def test_spec_listados_valida():
    s = desde_dict(_spec_listados(2, 5))
    assert s.listados_ventana == (2, 5) and s.simbolos == [] and s.dinamico_top is None
    for malo in (_spec_listados(0, 5), _spec_listados(6, 5), _spec_listados(1, 2.5), _spec_listados(True, 5)):
        try:
            desde_dict(malo)
        except SpecInvalida:
            continue
        raise AssertionError("debía rechazar la ventana")
    for extra in ({"dinamico": {"top": 5}}, {"historia_spot": True}, {"mercado": "spot", "funding": False}):
        try:
            desde_dict(_spec_listados(**extra))
        except SpecInvalida:
            continue
        raise AssertionError(f"debía rechazar {extra}")


def test_spec_sin_listados_queda_igual():
    s = ev_mod.resolver_universo(desde_dict(_spec(universo={"mercado": "futures", "simbolos": ["AAAUSDT"],
                                                            "intervalo": "1d", "funding": False})))
    assert s.listados is None and s.listados_ventana is None and not s.tolerante and s.simbolos == ["AAAUSDT"]


def test_listados_falta_el_archivo_da_error_claro(tmp_path):
    try:
        universo.cargar_listados(tmp_path / "no_existe.json")
    except FileNotFoundError as e:
        assert "python -m bt.universo --listados" in str(e)
    else:
        raise AssertionError("debía fallar")


def _vela_desde(listado, fin="2021-03-31", semilla=0):
    return _mercado(semilla, fin=fin).loc[listado:]


def test_listados_cada_perpetuo_solo_cuenta_en_su_ventana_y_el_retirado_cuenta(monkeypatch):
    tabla = {"AAAUSDT": "2020-01-10", "BBBUSDT": "2020-06-20", "MUERTOUSDT": "2020-03-01"}
    monkeypatch.setattr(universo, "cargar_listados", lambda ruta=universo.LISTADOS: tabla)
    spec = ev_mod.resolver_universo(desde_dict(_spec_listados(2, 30)))
    assert spec.simbolos == ["AAAUSDT", "BBBUSDT", "MUERTOUSDT"]
    # El motor necesita historia previa para la señal: con entrada=20 las primeras señales llegan tarde, así
    # que se prueba el filtro directamente con trades sintéticos en los bordes de la ventana.
    from bt.engine import Trade
    campos = Trade.__dataclass_fields__
    base = {k: None for k in campos}
    def tr(f):
        return Trade(**{**base, "senal_en": f, "abierto_en": f})
    fechas = ["2020-01-09", "2020-01-10", "2020-01-11", "2020-02-08", "2020-02-09", "2020-02-10"]
    out = ev_mod._en_universo(spec, "AAAUSDT", [tr(f) for f in fechas])
    # días 2–30 desde el 2020-01-10 (día 1): 2020-01-11 … 2020-02-08 (el día 30)
    assert [t.senal_en for t in out] == ["2020-01-11", "2020-02-08"]
    assert ev_mod._en_universo(spec, "BBBUSDT", [tr("2020-01-11")]) == []          # BBB aún no existía
    assert len(ev_mod._en_universo(spec, "BBBUSDT", [tr("2020-06-21")])) == 1
    assert len(ev_mod._en_universo(spec, "MUERTOUSDT", [tr("2020-03-02")])) == 1    # el retirado sigue contando
    assert ev_mod._en_universo(spec, "OTROUSDT", [tr("2020-03-02")]) == []          # fuera de la tabla


def test_listados_tramo_completo_tolera_retirados_y_filtra(monkeypatch):
    tabla = {"AAAUSDT": "2020-01-10", "MUERTOUSDT": "2020-03-01"}
    datos = {"AAAUSDT": _mercado(1, fin="2026-10-30"), "MUERTOUSDT": _vela_desde("2020-03-01", "2020-12-31", 3)}
    monkeypatch.setattr(universo, "cargar_listados", lambda ruta=universo.LISTADOS: tabla)
    spec = ev_mod.resolver_universo(desde_dict(_spec_listados(1, 400)))
    assert spec.tolerante
    t = ev_mod._tramo(spec, lambda s, i, m: datos[s], lambda s: None, holdout=False)
    assert "MUERTOUSDT" in t["porSimbolo"] and t["porSimbolo"]["MUERTOUSDT"]["n"] > 0
    # AAA cuenta sólo hasta 400 días tras el listado: todo su trade abre antes de 2021-02-14
    h = ev_mod._tramo(spec, lambda s, i, m: datos[s], lambda s: None, holdout=True)
    assert h["porSimbolo"].get("AAAUSDT", {"n": 0})["n"] == 0
    assert any("MUERTOUSDT" in x for x in h["simbolosSinDatos"])


def test_listados_el_filtro_usa_solo_fecha_de_listado_y_de_senal(monkeypatch):
    """Cada trade se decide con SU fecha de señal y la fecha de listado: lo que pase después no cuenta."""
    from bt.engine import Trade
    base = {k: None for k in Trade.__dataclass_fields__}

    def tr(f):
        return Trade(**{**base, "senal_en": f, "abierto_en": f})
    monkeypatch.setattr(universo, "cargar_listados", lambda ruta=universo.LISTADOS: {"AAAUSDT": "2020-05-01"})
    spec = ev_mod.resolver_universo(desde_dict(_spec_listados(1, 3)))
    t0, t1, t2 = tr("2020-04-30"), tr("2020-05-01"), tr("2020-05-04")
    solo = ev_mod._en_universo(spec, "AAAUSDT", [t1])
    con_futuro = ev_mod._en_universo(spec, "AAAUSDT", [t0, t1, t2, tr("2021-01-01")])
    assert solo == [t1] and con_futuro == [t1]          # antes del listado y después de la ventana: fuera
    assert ev_mod._en_universo(spec, "AAAUSDT", []) == []


def test_entrada_aprobada_con_listados_lleva_simbolos_y_no_se_marca_como_vivos(monkeypatch):
    ev = {"id": "x", "spec": {"estrategia": {"modulo": "m"}, "universo": {"intervalo": "1d"}, "config": {}},
          "universoListados": {"desde_dia": 1, "hasta_dia": 5, "simbolos": ["AAAUSDT", "BBBUSDT"]},
          "desarrollo": {"ventana": ["a", "b"], "global": {"n": 1, "avgRNeto": 0.1, "ic95": [0, 1]}},
          "holdout": {"ventana": ["a", "b"], "global": {"n": 1, "avgRNeto": 0.1, "ic95": [0, 1]}},
          "fecha": "2026-12-04", "commit": "c"}
    e = ev_mod._entrada_aprobada(ev)
    assert e["simbolos"] == ["AAAUSDT", "BBBUSDT"] and e["universo_listados"] == {"desde_dia": 1, "hasta_dia": 5}
    assert not (not e.get("universo_dinamico_top") and not e.get("universo_listados"))


def test_prueba_hacia_adelante_sin_holdout_cuenta_desde_la_evaluacion(tmp_path):
    """confirmacion adelante (#202): sin holdout, la prueba arranca en la fecha de la evaluación."""
    base, specs = tmp_path / "results", tmp_path / "specs"
    (base / "evaluaciones").mkdir(parents=True)
    specs.mkdir()
    d = _spec(id="2026-11-04-sinho")
    d["universo"] = {"mercado": "futures", "simbolos": ["AAAUSDT"], "intervalo": "1d", "funding": False}
    (specs / "2026-11-04-sinho.yaml").write_text(yaml.safe_dump(d))
    df = _mercado(4)
    cv = lambda s, i, m: df  # noqa: E731
    ev = {"id": "2026-11-04-sinho", "fecha": "2026-03-01T06:42:57+00:00",
          "desarrollo": {"global": {"avgRNeto": 0.2}}, "holdout": None}
    (base / "evaluaciones" / "2026-11-04-sinho.json").write_text(json.dumps(ev))
    foto = adelante.correr({"id": "2026-11-04-sinho", "nivel": "observacion", "confirmacion": "adelante"},
                           base, specs, cv, lambda s: None)
    assert foto["desde"].startswith("2026-03-02")
    if foto["n"]:
        assert foto["referencia"]["holdout"] is None
