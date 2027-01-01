"""excepcion_alcance: Felipe permite a UNA spec una mediana mayor que la del alcance (2027-01-01)."""
import copy
from pathlib import Path

import pytest
import yaml

from bt.spec import SpecInvalida, desde_dict

BASE = yaml.safe_load((Path(__file__).resolve().parents[1] / "specs" / "2027-01-01-trend1d-tope-28d.yaml").read_text())


def _con(exc):
    d = copy.deepcopy(BASE)
    if exc is None:
        d.pop("excepcion_alcance", None)
    else:
        d["excepcion_alcance"] = exc
    return d


def test_sin_excepcion_rige_el_alcance():
    assert desde_dict(_con(None)).mediana_max_dias == 14


@pytest.mark.parametrize("exc, msg", [
    ({"mediana_max_dias": 40, "decidio": "Felipe", "fecha": "2027-01-01", "motivo": "m"}, "entre"),
    ({"mediana_max_dias": 10, "decidio": "Felipe", "fecha": "2027-01-01", "motivo": "m"}, "entre"),
    ({"mediana_max_dias": 28, "decidio": "la rutina", "fecha": "2027-01-01", "motivo": "m"}, "Felipe"),
    ({"mediana_max_dias": 28, "decidio": "Felipe", "fecha": "2027-01-01"}, "motivo"),
    ("28", "diccionario"),
])
def test_excepcion_invalida(exc, msg):
    with pytest.raises(SpecInvalida, match=msg):
        desde_dict(_con(exc))
