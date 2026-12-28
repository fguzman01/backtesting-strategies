import pandas as pd
import pytest

from bt.engine import Trade
from bt.metrics import calcular, clave_semana, cuantos_tramos, ee_agrupado, ee_por_apertura, informe, intervalo
from bt.splits import HOLDOUT_DESDE, clasificar, resolver_ventana


def tr(r, dia, motivo="TP"):
    return Trade(1, dia, dia, dia, 100, 95, None, None, motivo, r, 0.0, r, 0.0, 1)


def test_intervalo_varianza_muestral():
    lo, hi = intervalo([1.0, -1.0, 1.0, -1.0])
    # media 0, sd muestral 1.1547, ee 0.5774
    assert lo == pytest.approx(-1.1547, abs=1e-3) and hi == pytest.approx(1.1547, abs=1e-3)
    assert intervalo([1.0]) is None


def test_no_resueltos_no_cuentan():
    m = calcular([tr(1, "2024-01-01"), tr(0, "2024-01-02", "SIN_RESOLVER")])
    assert m["n"] == 1 and m["avgRNeto"] == 1


def test_cuantos_tramos():
    assert [cuantos_tramos(n) for n in (2, 6, 9, 12, 100)] == [2, 2, 3, 4, 4]


def test_concluyente_y_no_concluyente():
    dias = [f"2024-{m:02d}-01" for m in range(1, 13)]
    buenos = [tr(0.5, d) for d in dias]
    bueno = informe({"conservador": buenos, "optimista": buenos})
    assert bueno["concluyente"] and bueno["global"]["n"] == 12

    mixtos = [tr(1.0 if i < 6 else -0.8, d) for i, d in enumerate(dias)]
    malo = informe({"conservador": mixtos, "optimista": mixtos})
    assert not malo["concluyente"]
    assert any("signo" in x for x in malo["porQueNoConcluyente"])

    corto = informe({"conservador": buenos[:5], "optimista": buenos[:5]})
    assert any("muestra corta" in x for x in corto["porQueNoConcluyente"])


def test_brecha_entre_modelos_mayor_que_avgR():
    dias = [f"2024-{m:02d}-01" for m in range(1, 13)]
    cons = [tr(0.05, d) for d in dias]
    opt = [tr(0.5, d) for d in dias]
    inf = informe({"conservador": cons, "optimista": opt})
    assert any("modelos de llenado" in x for x in inf["porQueNoConcluyente"])


def test_holdout_fijo():
    assert HOLDOUT_DESDE == pd.Timestamp("2025-09-09", tz="UTC")
    assert clasificar("2024-01-01", "2025-01-01") == "desarrollo"
    assert clasificar("2025-10-01", "2026-01-01") == "holdout"
    assert clasificar("2025-01-01", "2026-01-01") == "mixto"


def test_por_defecto_recorta_en_el_holdout_y_avisa():
    v = resolver_ventana("2024-01-01", "2026-06-01")
    assert v.hasta == HOLDOUT_DESDE and v.tramo == "desarrollo" and "recortada" in v.aviso


def test_holdout_pedido_a_proposito():
    v = resolver_ventana("2025-09-09", "2026-06-01", holdout=True)
    assert v.tramo == "holdout" and "UNA vez" in v.aviso
    with pytest.raises(ValueError):
        resolver_ventana("2025-10-01", "2026-06-01")


def test_ee_agrupado_igual_al_ingenuo_con_un_trade_por_grupo():
    rs = [1.0, -1.0, 0.5, -0.2, 0.3]
    ing = (intervalo(rs)[1] - intervalo(rs)[0]) / 4
    assert ee_agrupado(rs, list("abcde")) == pytest.approx(ing)


def test_ee_agrupado_mayor_con_trades_simultaneos():
    # 5 días, cada uno con 4 operaciones que ganan o pierden juntas: el ingenuo las cuenta como 20 independientes
    rs, dias = [], []
    for i, r in enumerate([1.0, -1.0, 1.0, -1.0, 1.0]):
        rs += [r] * 4
        dias += [f"2024-01-{i + 1:02d}"] * 4
    ing = (intervalo(rs)[1] - intervalo(rs)[0]) / 4
    assert ee_agrupado(rs, dias) > 1.5 * ing
    assert ee_agrupado(rs, ["x"] * len(rs)) is None  # un solo grupo: no hay con qué estimar


def test_clave_semana_iso():
    assert clave_semana("2024-01-01T00:00:00+00:00") == clave_semana("2024-01-07T12:00:00+00:00")
    assert clave_semana("2024-01-07") != clave_semana("2024-01-08")


def test_ee_por_apertura_decide_el_mayor_y_es_determinista():
    trades = [tr(r, f"2024-01-{d:02d}T00:00:00+00:00") for d, r in
              [(1, 1.0), (1, 1.0), (2, -1.0), (2, -1.0), (8, 1.0), (8, 1.0), (9, -1.0), (9, -1.0)]]
    a, b = ee_por_apertura(trades), ee_por_apertura(trades)
    assert a == b
    assert a["eeAgrupado"] == max(a["eeIngenuo"], a["eeDia"], a["eeSemana"])
    assert a["eeAgrupado"] > a["eeIngenuo"]
    lo, hi = a["ic95Agrupado"]
    assert hi - lo == pytest.approx(4 * a["eeAgrupado"])
    # calcular() lo reporta y NO cambia el ic95 de siempre
    g = calcular(trades)
    assert g["eeAgrupado"] == a["eeAgrupado"]
    assert g["ic95"] == intervalo([t.r_neto for t in trades])


def test_ee_por_apertura_sin_muestra():
    assert ee_por_apertura([tr(1, "2024-01-01")])["eeAgrupado"] is None
