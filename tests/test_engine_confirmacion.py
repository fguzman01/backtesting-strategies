"""Cooldown por motivo y confirmación de ruptura con deslizamiento extra (#186 paso 4).

Referencia: tests/referencia/btc_signal_web_scalp_1h/src/lib/backtest/{replay,outcome}.ts."""

import numpy as np
import pandas as pd
import pytest

from bt.engine import COOLDOWN_POR_MOTIVO_MIN, Config, simular
from conftest import senal, velas

PASO = 5
BASE = dict(fee_pct_por_lado=0.0, entrada_cruce=True, cerrar_al_final=True)
CONF = Config(**BASE, confirmacion_ruptura_r=0.25, deslizamiento_extra_r=0.12, tp1_r=1.5, tp1_cierre=1.0)
CD = Config(**BASE, cooldown_por_motivo=True)


def _serie(n_velas, precio=99.0):
    return velas([(precio, precio + 0.5, precio - 0.5, precio)] * n_velas, freq=f"{PASO}min")


def _m1(n_velas, eventos):
    """1m llano en 99 salvo `eventos` {minuto: (o, h, l, c)} (minuto desde el inicio de la serie)."""
    filas = [(99.0, 99.1, 98.9, 99.0)] * (n_velas * PASO)
    for k, v in eventos.items():
        filas[k] = v
    return velas(filas, inicio="2024-01-01 00:00", freq="1min")


def _par(n_velas, eventos):
    """(velas de la estrategia, 1m) coherentes: las de 5m salen de agregar las de 1m."""
    m1 = _m1(n_velas, eventos)
    df = m1.resample(f"{PASO}min").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    )
    return df, m1


def _senales(df, **por_vela):
    s = senal(df, {})
    s["riesgo"] = np.nan
    s["nivel_entrada"] = np.nan
    for pos, v in por_vela.items():
        for k, val in v.items():
            s.iloc[int(pos[1:]), s.columns.get_loc(k)] = val
    return s


LARGO = dict(direccion=1, riesgo=5.0, nivel_entrada=100.0)  # stop del plan = 95, confirmación en 101.25
CRUCE = (99.0, 100.2, 98.9, 100.0)  # toca el nivel 100


# ── Confirmación de ruptura ────────────────────────────────────────────────────────────────────────────


def test_confirmada_llena_en_nivel_mas_confirmacion_mas_extra_con_stop_y_tp1_del_plan():
    df = _serie(10)
    s = _senales(df, p0=LARGO)
    # cruce en el minuto 7 (vela 1); confirma en el 8 (high 101.5 ≥ 101.25); más tarde llega a 108 (≥ TP1 107.5)
    df, m1 = _par(10, {7: CRUCE, 8: (100.0, 101.5, 99.9, 101.0), 20: (101.0, 108.0, 100.9, 107.9)})
    tr = simular(df, s, CONF, intrabar=m1)
    assert len(tr) == 1 and tr[0].motivo == "TP"
    # llenado: 101.25 + 0.12 × (101.25 − 95) = 102.0; stop del plan (95); TP1 del plan (100 + 1.5 × 5 = 107.5)
    assert tr[0].entrada == pytest.approx(102.0)
    assert tr[0].stop == 95.0 and tr[0].objetivo == pytest.approx(107.5)
    assert tr[0].r_bruto == pytest.approx((107.5 - 102.0) / 7.0)
    assert tr[0].abierto_en.startswith("2024-01-01T00:05")


def test_sin_confirmacion_no_hay_trade_y_no_cuenta():
    df = _serie(10)
    s = _senales(df, p0=LARGO)
    # cruza y nunca llega a 101.25; después toca el stop del plan
    df, m1 = _par(10, {7: CRUCE, 12: (99.0, 99.5, 94.0, 94.5)})
    tr = simular(df, s, CONF, intrabar=m1)
    assert [t.motivo for t in tr] == ["NO_CONFIRMADA"]
    assert tr[0].r_neto == 0 and not tr[0].resuelto


def test_en_la_misma_vela_de_1m_manda_el_stop_en_el_modelo_conservador():
    df = _serie(10)
    s = _senales(df, p0=LARGO)
    # la vela de 1m del minuto 8 confirma y toca el stop a la vez
    df, m1 = _par(10, {7: CRUCE, 8: (100.0, 101.5, 94.0, 99.0), 30: (99.0, 110.0, 98.9, 109.0)})
    assert [t.motivo for t in simular(df, s, CONF, "conservador", intrabar=m1)] == ["NO_CONFIRMADA"]
    assert simular(df, s, CONF, "optimista", intrabar=m1)[0].resuelto  # el optimista la toma


def test_la_confirmacion_vence_con_el_timeout():
    df = _serie(30)
    cfg = Config(**BASE, confirmacion_ruptura_r=0.25, timeout_velas=2)  # 2 velas = 10 min desde el cruce
    s = _senales(df, p0=LARGO)
    df, tarde = _par(30, {7: CRUCE, 40: (100.0, 102.0, 99.9, 101.5)})  # confirma 33 min después
    assert [t.motivo for t in simular(df, s, cfg, intrabar=tarde)] == ["NO_CONFIRMADA"]
    df, a_tiempo = _par(30, {7: CRUCE, 12: (100.0, 102.0, 99.9, 101.5)})
    assert simular(df, s, cfg, intrabar=a_tiempo)[0].motivo != "NO_CONFIRMADA"


def test_confirmar_en_una_vela_posterior_abre_en_esa_vela():
    df = _serie(12)
    s = _senales(df, p0=LARGO)
    df, m1 = _par(12, {7: CRUCE, 27: (100.0, 101.5, 99.9, 101.0)})  # confirma en la vela 5 (minuto 27)
    tr = simular(df, s, CONF, intrabar=m1)
    assert len(tr) == 1 and tr[0].abierto_en.startswith("2024-01-01T00:25")
    assert tr[0].senal_en.startswith("2024-01-01T00:00")


def test_el_token_sigue_ocupado_hasta_que_falla_la_confirmacion():
    df = _serie(14)
    # la 1ª cruza y falla (stop) en el minuto 22 = vela 4; una 2ª señal emitida en la vela 3 se ignora
    # (ocupado); una 3ª emitida en la vela 6 (después del fallo) sí entra
    s = _senales(df, p0=LARGO, p3=LARGO, p6=LARGO)
    df, m1 = _par(14, {7: CRUCE, 22: (99.0, 99.5, 94.0, 94.5),
                  37: CRUCE, 38: (100.0, 101.5, 99.9, 101.0), 50: (101.0, 108.0, 100.9, 107.9)})
    tr = simular(df, s, CONF, intrabar=m1)
    assert [t.senal_en[11:16] for t in tr] == ["00:00", "00:30"]
    assert [t.motivo for t in tr] == ["NO_CONFIRMADA", "TP"]


def test_nace_disparada_con_puertas_no_pasa_por_la_confirmacion():
    df = velas([(99, 99.5, 98.5, 100.5)] + [(99, 99.5, 98.5, 99)] * 9, freq=f"{PASO}min")  # cierra sobre 100
    s = _senales(df, p0=LARGO)
    cfg = Config(**BASE, puertas=2, confirmacion_ruptura_r=0.25, deslizamiento_extra_r=0.12)
    tr = simular(df, s, cfg, intrabar=_m1(10, {}))
    assert tr and tr[0].entrada == 99.0 and tr[0].motivo != "NO_CONFIRMADA"  # al mercado en la apertura de t+1
    assert tr[0].stop == 94.0  # puerta 1: el stop se mide desde la entrada real, como siempre


def test_tope_de_deslizamiento_sobre_el_plan_con_la_confirmacion():
    df = _serie(10)
    s = _senales(df, p0=LARGO)
    # 0.25 + 0.12 = 0.37 R de deslizamiento: entra con el tope en 0.6, no entra con el tope en 0.3
    df, m1 = _par(10, {7: CRUCE, 8: (100.0, 101.5, 99.9, 101.0), 30: (101.0, 110.0, 100.9, 109.0)})
    ok = Config(**BASE, puertas=2, max_desliz_r=0.6, confirmacion_ruptura_r=0.25, deslizamiento_extra_r=0.12)
    assert simular(df, s, ok, intrabar=m1)[0].resuelto
    corto = Config(**BASE, puertas=2, max_desliz_r=0.3, confirmacion_ruptura_r=0.25, deslizamiento_extra_r=0.12)
    assert simular(df, s, corto, intrabar=m1)[0].motivo == "NO_ENTRA"


def test_el_corto_es_simetrico():
    df = _serie(10)
    s = _senales(df, p0=dict(direccion=-1, riesgo=5.0, nivel_entrada=98.0))  # stop del plan = 103
    df, m1 = _par(10, {7: (99.0, 99.1, 97.8, 98.0), 8: (98.0, 98.1, 96.5, 97.0), 20: (97.0, 97.1, 90.0, 91.0)})
    tr = simular(df, s, Config(**BASE, confirmacion_ruptura_r=0.25, deslizamiento_extra_r=0.12, tp1_r=1.5), intrabar=m1)
    # confirma en 98 − 1.25 = 96.75; llenado 96.75 − 0.12 × (103 − 96.75) = 96.0
    assert tr[0].entrada == pytest.approx(96.0) and tr[0].stop == 103.0
    assert tr[0].objetivo == pytest.approx(98.0 - 1.5 * 5.0)


def test_sin_los_parametros_nada_cambia():
    df = _serie(10)
    s = _senales(df, p0=LARGO)
    df, m1 = _par(10, {7: CRUCE, 8: (100.0, 101.5, 99.9, 101.0), 20: (101.0, 108.0, 100.9, 107.9)})
    base = Config(**BASE, tp1_r=1.5, tp1_cierre=1.0)
    tr = simular(df, s, base, intrabar=m1)
    assert tr[0].entrada == 100.0 and tr[0].stop == 95.0  # el nivel del cruce, sin confirmación
    assert "confirmacion_ruptura_r" not in base.como_dict() and "cooldown_por_motivo" not in base.como_dict()
    assert CONF.como_dict()["confirmacion_ruptura_r"] == 0.25


def test_negativos_se_rechazan():
    df = _serie(3)
    with pytest.raises(ValueError):
        simular(df, _senales(df), Config(confirmacion_ruptura_r=-0.1))
    with pytest.raises(ValueError):
        simular(df, _senales(df), Config(deslizamiento_extra_r=-0.1))


# ── Cooldown por motivo ────────────────────────────────────────────────────────────────────────────────


def _escenario_sl(segunda, cfg, extra=None):
    """Un largo que cruza en la vela 1 y toca el stop (95) en la vela 2; luego `segunda` (vela, dict señal)."""
    df = _serie(20)
    pos, sig = segunda
    s = _senales(df, p0=LARGO, **{f"p{pos}": sig})
    eventos = {7: CRUCE, 10: (99.0, 99.2, 94.0, 94.5)}  # el SL cierra en la vela 2 (00:10 → 00:12:30 de cierre)
    eventos.update(extra or {})
    df, m1 = _par(20, eventos)
    return simular(df, s, cfg, intrabar=m1)


def test_el_cooldown_tabla_de_minutos():
    assert COOLDOWN_POR_MOTIVO_MIN == {"SL": 30, "TP1+SL": 20, "TIMEOUT": 30}


def test_cooldown_bloquea_la_misma_direccion_y_zona_tras_un_sl():
    # señal en la vela 2 → entra en la vela 3 (00:15 < 00:42:30): bloqueada, no deja trade
    tr = _escenario_sl((2, dict(LARGO, nivel_entrada=100.3)), CD, {17: (99.0, 100.5, 98.9, 100.0)})
    assert [t.motivo for t in tr] == ["SL"]
    # sin el cooldown, la misma señal sí entra
    tr = _escenario_sl((2, dict(LARGO, nivel_entrada=100.3)), Config(**BASE), {17: (99.0, 100.5, 98.9, 100.0)})
    assert len(tr) == 2


def test_cooldown_no_bloquea_otra_zona_ni_otra_direccion():
    otra_zona = dict(LARGO, nivel_entrada=104.0)  # fuera de ±0.5 %
    tr = _escenario_sl((2, otra_zona), CD, {17: (99.0, 104.5, 98.9, 104.2)})
    assert len(tr) == 2
    contraria = dict(direccion=-1, riesgo=5.0, nivel_entrada=98.0)
    tr = _escenario_sl((2, contraria), CD, {17: (99.0, 99.1, 97.8, 98.0)})
    assert len(tr) == 2 and tr[1].direccion == -1


def test_cooldown_vence_a_los_30_minutos():
    # señal en la vela 8 → entra en la vela 9 (00:45 ≥ 00:42:30): ya no bloquea
    tr = _escenario_sl((8, LARGO), CD, {47: (99.0, 100.5, 98.9, 100.0)})
    assert len(tr) == 2


def test_cooldown_tras_tp_no_bloquea():
    df = _serie(20)
    s = _senales(df, p0=dict(LARGO, objetivo=102.0), p2=LARGO)
    df, m1 = _par(20, {7: CRUCE, 8: (100.0, 102.5, 99.9, 102.0), 17: (99.0, 100.5, 98.9, 100.0)})
    tr = simular(df, s, CD, intrabar=m1)
    assert [t.motivo for t in tr][0] == "TP" and len(tr) == 2


def test_cooldown_motivos_de_la_tabla():
    from bt.engine import _cooldown_min

    assert [_cooldown_min(m) for m in ("SL", "TP1+SL", "TIMEOUT")] == [30, 20, 30]
    # como la referencia: TP, FIN y TP1+TIMEOUT (TP2_TIMEOUT en el bot) no bloquean
    assert [_cooldown_min(m) for m in ("TP", "TP1+TP", "TP1+TIMEOUT", "SALIDA", "FIN")] == [0] * 5


def test_una_no_confirmada_limpia_el_cooldown_vigente():
    cfg = Config(**BASE, cooldown_por_motivo=True, confirmacion_ruptura_r=0.25)
    df = _serie(30)
    # 1ª: SL en la vela 2 (cooldown hasta 00:42:30). 2ª (señal en 2, otra zona): cruza en la vela 3 y no
    # confirma (NO_CONFIRMADA) → limpia el cooldown. 3ª (señal en 7, zona de la 1ª) entra en la vela 8
    # (00:40 < 00:42:30): sin la limpieza estaría bloqueada.
    s = _senales(df, p0=dict(LARGO, nivel_entrada=100.0), p2=dict(LARGO, nivel_entrada=104.0), p7=LARGO)
    ev = {7: CRUCE, 8: (100.0, 101.5, 99.9, 101.0), 10: (99.0, 99.2, 94.0, 94.5),
          17: (99.0, 104.2, 98.9, 104.0), 18: (104.0, 104.1, 98.0, 99.0), 41: CRUCE,
          42: (100.0, 101.5, 99.9, 101.0)}
    df, m1 = _par(30, ev)
    tr = simular(df, s, cfg, intrabar=m1)
    assert [t.motivo for t in tr][:2] == ["SL", "NO_CONFIRMADA"]
    assert len(tr) == 3 and tr[2].senal_en.startswith("2024-01-01T00:35")


def test_cooldown_apagado_por_defecto_en_config():
    assert "cooldown_por_motivo" not in Config().como_dict()
    assert Config(cooldown_por_motivo=True).como_dict()["cooldown_por_motivo"] is True


def test_cooldown_sin_entrada_al_cruce_usa_la_apertura_de_t_mas_1():
    # sin 1m: el SL cierra y una señal de la misma zona dos velas después queda bloqueada
    df = velas([(100, 100.5, 99.5, 100)] * 2 + [(100, 100.2, 90, 91)] + [(100, 101, 99.5, 100)] * 6, freq=f"{PASO}min")
    s = senal(df, {0: dict(direccion=1, stop=95.0), 2: dict(direccion=1, stop=95.0)})
    s["nivel_entrada"] = 100.0
    n_sin = len(simular(df, s, Config(fee_pct_por_lado=0.0, cerrar_al_final=True)))
    n_con = len(simular(df, s, Config(fee_pct_por_lado=0.0, cerrar_al_final=True, cooldown_por_motivo=True)))
    assert n_con < n_sin


def test_pandas_importado():  # evita el aviso de import sin uso si se quitan tests
    assert pd.__name__ == "pandas"
