"""El universo cripto no lleva acciones, ETF ni materias primas (2027-01-01): una sola lista en `bt.tradfi`,
y el auditor falla si entra al top algo listado desde dic-2025 sin clasificar."""

import json

from bt import auditoria, tradfi, universo
from bt.auditoria import FALLA, OK


def test_una_sola_lista_no_cripto():
    assert universo.NO_CRIPTO is tradfi.SIMBOLOS_NO_CRIPTO


def test_las_que_se_colaron_en_2026_quedan_fuera():
    # Entraron al top-50 de 2026-08 a 2026-12 con la lista vieja (y las dos últimas al rearmar la tabla).
    for s in ("AMD", "NBIS", "AAOI", "META", "SPY", "LITE", "AAPL", "CRWV", "TQQQ", "SQQQ", "MUU", "INTW", "MVLL"):
        assert not universo.es_candidato(f"{s}USDT"), s
    for s in ("BTCUSDT", "SOLUSDT", "1000PEPEUSDT", "LUNAUSDT", "BTWUSDT"):
        assert universo.es_candidato(s), s


def test_clasificadas_no_se_pisan():
    assert not tradfi.SIMBOLOS_NO_CRIPTO & tradfi.CRIPTO_REVISADOS


def test_tabla_y_listados_versionados_sin_no_cripto():
    tabla = universo.cargar_tabla()
    assert not [s for lista in tabla.values() for s in lista if tradfi.es_no_cripto(s)]
    assert not [s for s in universo.cargar_listados() if tradfi.es_no_cripto(s)]
    assert tradfi.sin_clasificar(tabla, universo.cargar_listados()) == {}


def test_sin_clasificar_solo_mira_lo_listado_desde_inicio_tradfi():
    tabla = {"2026-12": ["BTCUSDT", "NUEVOUSDT", "VIEJOUSDT", "BSBUSDT", "SPYUSDT"]}
    listados = {"BTCUSDT": "2019-09-08", "NUEVOUSDT": "2026-07-01", "VIEJOUSDT": "2024-01-01", "BSBUSDT": "2026-03-25"}
    assert tradfi.sin_clasificar(tabla, listados) == {"NUEVOUSDT": ["2026-12"]}
    assert tradfi.sin_clasificar({"2026-12": ["SINFECHAUSDT"]}, {}) == {"SINFECHAUSDT": ["2026-12"]}


def test_listados_viejos_que_pasan_a_no_cripto_se_sacan():
    out = universo.fechas_listado(simbolos=[], existentes={"SPYUSDT": "2026-04-06", "BTCUSDT": "2019-09-08"})
    assert out == {"BTCUSDT": "2019-09-08"}


def _escribir(raiz, tabla, listados):
    d = raiz / "results" / "universo"
    d.mkdir(parents=True)
    (d / "futures-usdt.json").write_text(json.dumps({"meses": tabla}))
    (d / "listados.json").write_text(json.dumps(listados))


def test_auditor_falla_con_nuevo_sin_clasificar(tmp_path):
    _escribir(tmp_path, {"2027-01": ["BTCUSDT", "NUEVOUSDT"]}, {"BTCUSDT": "2019-09-08", "NUEVOUSDT": "2026-09-01"})
    c = auditoria.chequear_universo_tradfi(tmp_path)
    assert c.estado == FALLA and "NUEVOUSDT" in c.detalle[0]


def test_auditor_falla_si_la_tabla_trae_un_no_cripto(tmp_path):
    _escribir(tmp_path, {"2026-12": ["BTCUSDT", "SPYUSDT"]}, {"BTCUSDT": "2019-09-08"})
    c = auditoria.chequear_universo_tradfi(tmp_path)
    assert c.estado == FALLA and any("SPYUSDT" in d for d in c.detalle)


def test_auditor_pasa_con_todo_clasificado(tmp_path):
    _escribir(tmp_path, {"2026-12": ["BTCUSDT", "BSBUSDT"]}, {"BTCUSDT": "2019-09-08", "BSBUSDT": "2026-03-25"})
    assert auditoria.chequear_universo_tradfi(tmp_path).estado == OK
    assert auditoria.chequear_universo_tradfi(tmp_path / "vacio").estado == OK
