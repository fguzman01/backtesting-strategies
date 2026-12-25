"""Salidas alternativas de TREND_4H_T7 (idea 49): sólo cambia `salida` y el break-even, la entrada no."""
from pathlib import Path

import pytest

from bt.checks import chequear_lookahead
from bt.spec import cargar
from bt.strategies import tendencia_donchian

SPECS = sorted((Path(__file__).resolve().parents[1] / "specs").glob("2026-12-25-t7-*.yaml"))
BASE = dict(entrada=20, salida=10, atr_n=20, ema_n=200, stop_atr=2.0)


def test_estan_las_cuatro_variantes():
    assert [s.stem[len("2026-12-25-t7-"):] for s in SPECS] == ["be1r", "salida5", "salida7-be1r", "salida7"]


@pytest.mark.parametrize("ruta", SPECS, ids=lambda r: r.stem)
def test_sin_lookahead_con_los_params_de_la_spec(ruta, paseo):
    spec = cargar(ruta)
    assert chequear_lookahead(tendencia_donchian.senales, paseo, **spec.params) == []


@pytest.mark.parametrize("ruta", SPECS, ids=lambda r: r.stem)
def test_solo_cambia_la_salida(ruta):
    spec = cargar(ruta)
    assert {k: v for k, v in spec.params.items() if k != "salida"} == {k: v for k, v in BASE.items() if k != "salida"}
    assert spec.params["salida"] in (5, 7, 10)
    assert spec.madre["params"] == BASE and spec.cfg.timeout_velas == 42
    assert spec.max_por_direccion is None and spec.solo_desarrollo and spec.medicion
    # la madre nunca lleva break-even: es T7 tal cual
    assert not spec.madre["config"].get("breakeven_r")
    # la variante cambia algo respecto de la madre
    assert spec.params["salida"] != 10 or spec.cfg.breakeven_r == 1.0
