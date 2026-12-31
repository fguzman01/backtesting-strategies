"""Control positivo de la factory: ¿marca como rentable una ventaja que sí existe, y rechaza una que no?

Mercado sintético (14 símbolos 1d 2019–2026, retornos t(4), volatilidad GARCH, factor de mercado común,
regímenes alcista/bajista de ~1 año, OHLC desde 24 pasos horarios) con una ventaja plantada de tamaño
conocido: tras una marca en el día t, el precio deriva `k × σ diaria` a favor durante los 5 días siguientes.
La estrategia entra a favor de la marca, stop a 2 ATR, timeout 5 velas. Todo pasa por `bt.evaluar.evaluar`
completo con un id de spec nuevo (EE agrupado, 3 de 4 tramos, nulo, estabilidad, holdout una vez).

Medido el 2026-12-31 con 20 semillas por caso (`02-DOCS/decisiones.md`): sin ventaja pasa 0.8 % (1 de 120,
como observación); con +0.10R y ~1200 operaciones sueltas, 20 de 20; con señales agrupadas (muchos símbolos
el mismo día) hace falta ~+0.15R. Estos tests fijan los casos claros: si un cambio en los filtros deja a la
factory ciega a +0.2R, o deja pasar el control negativo, falla acá.
"""

from __future__ import annotations

import sys
import types

import numpy as np
import pandas as pd
import pytest

from bt import evaluar as ev
from bt import spec as bspec
from bt.indicadores import atr

SIMBOLOS = [f"S{i:02d}USDT" for i in range(14)]
H = 5  # días de deriva = timeout de la estrategia


def _t(rng, size, nu=4.0):
    return rng.standard_t(nu, size) / np.sqrt(nu / (nu - 2))


def mercado(seed: int, k: float, prob: float = 1 / 23, modo: str = "indep", frac: float = 0.5) -> dict:
    """Velas por símbolo con la columna `marca` (+1, −1, 0) y la ventaja plantada (k = 0: control negativo)."""
    rng = np.random.default_rng(seed)
    dias = pd.date_range("2019-01-01", "2026-12-31", freq="D", tz="UTC", inclusive="left", name="time")
    D, S = len(dias), len(SIMBOLOS)
    mu = np.zeros(D)
    i, alza = 0, bool(rng.integers(2))
    while i < D:
        largo = int(rng.integers(250, 450))
        mu[i:i + largo] = np.log1p(0.7 if alza else -0.5) / 365
        i += largo
        alza = not alza

    def garch(vol, n):
        w, a, b = vol**2 * 0.05, 0.1, 0.85
        s2, e = np.empty(n), _t(rng, n)
        s2[0] = vol**2
        for j in range(1, n):
            s2[j] = w + a * s2[j - 1] * e[j - 1] ** 2 + b * s2[j - 1]
        return np.sqrt(s2)

    sig_m = garch(0.03, D)
    beta = rng.uniform(0.8, 1.3, S)
    sig_e = np.stack([garch(0.035, D) for _ in range(S)], axis=1)
    sig = np.sqrt((beta[None, :] * sig_m[:, None]) ** 2 + sig_e**2)

    marca = np.zeros((D, S), dtype=int)
    if modo == "indep":
        for s in range(S):
            j = 30
            while j < D - H - 1:
                if rng.random() < prob:
                    marca[j, s] = 1 if rng.random() < 0.5 else -1
                    j += H + 1
                else:
                    j += 1
    else:  # eventos: el mismo día, ~`frac` de los símbolos, misma dirección
        ocupado = np.full(S, -1)
        for j in range(30, D - H - 1):
            if rng.random() < prob / frac:
                d = 1 if rng.random() < 0.5 else -1
                for s in range(S):
                    if j > ocupado[s] and rng.random() < frac:
                        marca[j, s] = d
                        ocupado[s] = j + H

    m_h = _t(rng, (D, 24)) * (sig_m[:, None] / np.sqrt(24)) + mu[:, None] / 24
    out = {}
    for s, sim in enumerate(SIMBOLOS):
        r = beta[s] * m_h + _t(rng, (D, 24)) * (sig_e[:, s][:, None] / np.sqrt(24))
        for j in np.flatnonzero(marca[:, s]):
            r[j + 1:j + 1 + H, :] += marca[j, s] * k * sig[j, s] / (24 * H)
        p0 = 100.0 * (1 + s)
        p = np.exp(np.log(p0) + np.cumsum(r.ravel())).reshape(D, 24)
        o = np.concatenate([[p0], p[:-1, -1]])
        out[sim] = pd.DataFrame({"open": o, "high": np.maximum(p.max(axis=1), o), "low": np.minimum(p.min(axis=1), o),
                                 "close": p[:, -1], "volume": 1.0, "marca": marca[:, s].astype(float)}, index=dias)
    return out


def senales(df: pd.DataFrame, atr_n: int = 14, atr_mult: float = 2.0) -> pd.DataFrame:
    a = atr(df, atr_n)
    out = pd.DataFrame(index=df.index)
    out["direccion"] = np.where(a.isna(), 0, df["marca"].fillna(0).astype(int))
    out["riesgo"] = atr_mult * a
    return out


@pytest.fixture
def estrategia(monkeypatch):
    """La estrategia del control vive en este test, no en `bt.strategies`: no es una candidata."""
    mod = types.ModuleType("bt.strategies.control_positivo")
    mod.senales = senales
    monkeypatch.setitem(sys.modules, "bt.strategies.control_positivo", mod)


def _evaluar(velas: dict, base) -> dict:
    (base / "evaluaciones").mkdir()
    sp = bspec.desde_dict({
        "id": "2026-12-31-control-positivo", "estado": "pre-registrada", "fuente": "test",
        "pregunta": "¿detecta la factory una ventaja plantada?", "hipotesis": "ventaja plantada",
        "ya_probado": "nada", "horizonte": {"tipo": "diario", "duracion_mediana_esperada": "5 días"},
        "familia": "control_positivo",
        "estrategia": {"modulo": "control_positivo", "params": {"atr_n": 14, "atr_mult": 2.0}},
        "universo": {"mercado": "futures", "simbolos": SIMBOLOS, "intervalo": "1d", "funding": False,
                     "historia_spot": False},
        "config": {"fee_pct_por_lado": 0.0005, "timeout_velas": H, "cerrar_al_final": True},
        "ventana_desarrollo": {"desde": "2019-03-01"},
        "criterio_aprobacion": {
            "n_minimo": 100, "ic95_excluye_cero": True, "ajuste_por_pruebas": True, "concluyente": True,
            "tramos_positivos_minimo": 3, "supera_nulo_p95": True, "estabilidad_minima": 0.5,
            "holdout": {"avgRNeto_positivo": True, "aguanta_costos": True, "sin_mejores_no_negativo": True,
                        "fraccion_desarrollo_minima": 0.33},
        },
    })
    return ev.evaluar(sp, cargar_velas=lambda s, i, m: velas[s], cargar_funding=lambda s: None, base=base)


def test_sin_ventaja_se_rechaza(estrategia, tmp_path):
    r = _evaluar(mercado(seed=0, k=0.0), tmp_path)
    assert r["veredicto"] == ev.RECHAZADA
    assert r["holdout"] is None  # no gasta el holdout
    assert abs(r["desarrollo"]["global"]["avgRNeto"]) < 0.05


def test_ventaja_de_02r_se_aprueba(estrategia, tmp_path):
    r = _evaluar(mercado(seed=0, k=0.6), tmp_path)  # ≈ +0.21R neto por operación
    g = r["desarrollo"]["global"]
    assert r["veredicto"] == ev.APROBADAS, r["motivos"]
    assert g["n"] > 1000 and 0.12 < g["avgRNeto"] < 0.30


def test_senales_agrupadas_ensanchan_el_error_y_se_detectan(estrategia, tmp_path):
    r = _evaluar(mercado(seed=0, k=0.6, modo="eventos"), tmp_path)
    g = r["desarrollo"]["global"]
    assert g["eeAgrupado"] > 1.5 * g["eeIngenuo"]  # el EE agrupado ve que abren juntas (#201)
    assert r["veredicto"] in (ev.APROBADAS, ev.OBSERVACION), r["motivos"]
