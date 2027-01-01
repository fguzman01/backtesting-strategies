"""TREND_1D con tope de 28 días (idea 54): la regla de TREND_1D sin tocar, con el tope máximo del alcance."""
from pathlib import Path

from bt.checks import chequear_lookahead
from bt.spec import cargar
from bt.strategies import tendencia_donchian

SPEC = Path(__file__).resolve().parents[1] / "specs" / "2027-01-01-trend1d-tope-28d.yaml"
BASE = dict(entrada=20, salida=10, atr_n=20, ema_n=200, stop_atr=2.0)


def test_sin_lookahead_con_los_params_de_la_spec(paseo):
    spec = cargar(SPEC)
    assert chequear_lookahead(tendencia_donchian.senales, paseo, **spec.params) == []


def test_misma_regla_y_ventana_que_las_variantes_de_trend1d():
    spec = cargar(SPEC)
    t7 = cargar(SPEC.parent / "2026-10-31-trend1d-tope-7d.yaml")
    assert spec.params == BASE == t7.params
    assert spec.simbolos == t7.simbolos and spec.intervalo == "1d"
    assert spec.cfg.timeout_velas == 28  # el tope máximo del alcance
    assert spec.cfg.fee_pct_por_lado == t7.cfg.fee_pct_por_lado
    assert spec.medicion and spec.solo_desarrollo and spec.holdout_contaminado


def test_excepcion_de_alcance_de_felipe_solo_para_esta_spec():
    spec = cargar(SPEC)
    assert spec.mediana_max_dias == 28 and spec.excepcion_alcance["decidio"] == "Felipe"
    t7 = cargar(SPEC.parent / "2026-10-31-trend1d-tope-7d.yaml")
    assert t7.excepcion_alcance is None and t7.mediana_max_dias == 14
