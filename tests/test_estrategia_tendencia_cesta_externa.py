"""Idea 54: la regla de TREND_1D con tope de 7 velas, sin reoptimizar, en una cesta de ETF y divisas."""
from pathlib import Path

from bt.checks import chequear_lookahead
from bt.spec import cargar
from bt.strategies import tendencia_donchian

SPEC = Path(__file__).resolve().parents[1] / "specs" / "2027-01-02-tendencia-cesta-externa.yaml"


def test_sin_lookahead_con_los_params_de_la_spec(paseo):
    spec = cargar(SPEC)
    assert chequear_lookahead(tendencia_donchian.senales, paseo, **spec.params) == []


def test_misma_regla_y_costo_que_trend1d_tope_7d():
    spec = cargar(SPEC)
    madre = cargar(SPEC.parent / "2026-10-31-trend1d-tope-7d.yaml")
    assert spec.modulo == madre.modulo and spec.params == madre.params
    assert spec.intervalo == madre.intervalo == "1d"
    assert spec.cfg.timeout_velas == madre.cfg.timeout_velas == 7
    assert spec.cfg.fee_pct_por_lado == madre.cfg.fee_pct_por_lado
    assert spec.mercado == "externo" and spec.medicion and not spec.solo_desarrollo and not spec.funding
