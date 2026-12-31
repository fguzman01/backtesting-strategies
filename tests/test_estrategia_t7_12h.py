"""T7 en 12h (idea 50): la misma regla de TREND_4H_T7 en otra escala, sin reoptimizar."""
from pathlib import Path

from bt.checks import chequear_lookahead
from bt.spec import cargar
from bt.strategies import tendencia_donchian

SPEC = Path(__file__).resolve().parents[1] / "specs" / "2026-12-31-t7-12h.yaml"
BASE = dict(entrada=20, salida=10, atr_n=20, ema_n=200, stop_atr=2.0)


def test_sin_lookahead_con_los_params_de_la_spec(paseo):
    spec = cargar(SPEC)
    assert chequear_lookahead(tendencia_donchian.senales, paseo, **spec.params) == []


def test_misma_regla_que_t7_en_otra_escala():
    spec = cargar(SPEC)
    t7 = cargar(SPEC.parent / "2026-11-02-trend4h-tope-7d.yaml")
    assert spec.params == BASE == t7.params
    assert spec.simbolos == t7.simbolos
    assert spec.intervalo == "12h" and spec.cfg.timeout_velas == 14  # 14 x 12h = 7 días
    assert spec.cfg.fee_pct_por_lado == t7.cfg.fee_pct_por_lado
    assert spec.medicion and spec.solo_desarrollo
