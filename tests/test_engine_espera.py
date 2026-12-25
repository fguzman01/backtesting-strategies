"""Espera del cruce como el bot (#186 paso 3): `Config.espera_velas`, modelo de `replayConEspera`
(tests/referencia/btc_signal_web_scalp_1h/src/lib/backtest/replay.ts)."""

import numpy as np
import pandas as pd
import pytest

from bt import validacion
from bt.engine import Config, simular
from conftest import senal, velas

BASE = dict(fee_pct_por_lado=0.0, entrada_cruce=True, cerrar_al_final=True)
UNA = Config(**BASE)  # espera de una vela (lo de siempre)
ESPERA = Config(**BASE, espera_velas=9)
ESPERA_2P = Config(**BASE, espera_velas=9, puertas=2)
PASO = 5  # minutos por vela de la estrategia en estos tests


def _m1(filas, inicio="2024-01-01 00:05"):
    return velas(filas, inicio=inicio, freq="1min")


def _llano(precio, minutos, inicio):
    """1m sin movimiento relevante (no toca nada)."""
    return [(precio, precio + 0.1, precio - 0.1, precio)] * minutos


def _serie(n_velas, precio=99.0):
    return velas([(precio, precio + 0.5, precio - 0.5, precio)] * n_velas, freq=f"{PASO}min")


def _con(df, **senales):
    """senales: {posición: dict(direccion, riesgo/stop, nivel)}"""
    s = senal(df, {})
    s["riesgo"] = np.nan
    s["nivel_entrada"] = np.nan
    for pos, v in senales.items():
        pos = int(pos[1:])
        for k, val in v.items():
            s.iloc[pos, s.columns.get_loc(k)] = val
    return s


def _m1_con_toque(n_velas, vela_toque, minuto=2, precio_toque=101.0):
    """1m para n_velas de 5 minutos: llano en 99 salvo un 1m que toca 100+ en `vela_toque`."""
    filas = _llano(99.0, n_velas * PASO, "")
    k = vela_toque * PASO + minuto
    filas[k] = (99.0, precio_toque, 98.9, 100.5)
    for m in range(k + 1, min(k + 10, len(filas))):
        filas[m] = (100.5, 103.0, 100.4, 102.0)  # sigue arriba: el trade llega al objetivo
    return _m1(filas, "2024-01-01 00:00")


def test_la_espera_entra_varias_velas_despues_del_emision():
    df = _serie(12)
    s = _con(df, p0=dict(direccion=1, riesgo=5.0, nivel_entrada=100.0, objetivo=104.0))
    m1 = _m1_con_toque(12, vela_toque=5)  # el toque ocurre en la vela 5, no en la 1
    # con una sola vela de espera, NO_ENTRA; con 9, entra en la vela del toque
    assert [t.motivo for t in simular(df, s, UNA, intrabar=m1)] == ["NO_ENTRA"]
    tr = simular(df, s, ESPERA, intrabar=m1)
    assert len(tr) == 1 and tr[0].entrada == 100.0 and tr[0].resuelto
    assert tr[0].abierto_en.startswith("2024-01-01T00:25")  # vela 5 = 00:25


def test_vence_a_las_nueve_velas():
    df = _serie(20)
    s = _con(df, p0=dict(direccion=1, riesgo=5.0, nivel_entrada=100.0, objetivo=104.0))
    # vela 9 (la novena después de la emisión: 1..9) todavía entra; la 10 ya no
    assert len(simular(df, s, ESPERA, intrabar=_m1_con_toque(20, 9))) == 1
    assert simular(df, s, ESPERA, intrabar=_m1_con_toque(20, 10)) == []


def test_el_mismo_setup_refresca_el_vencimiento_y_no_crea_otra():
    df = _serie(30)
    # emite en 0 y vuelve a emitir el MISMO setup (a menos de 0.5 %) en 8: la espera vive hasta la vela 17
    s = _con(
        df,
        p0=dict(direccion=1, riesgo=5.0, nivel_entrada=100.0, objetivo=104.0),
        p8=dict(direccion=1, riesgo=5.0, nivel_entrada=100.2, objetivo=104.0),
    )
    tr = simular(df, s, ESPERA, intrabar=_m1_con_toque(30, 15))
    assert len(tr) == 1 and tr[0].entrada == 100.0  # entra al nivel original, no al refresco
    # y no entra después del vencimiento extendido
    assert simular(df, s, ESPERA, intrabar=_m1_con_toque(30, 18)) == []


def test_otro_nivel_reemplaza_a_la_espera_anterior():
    df = _serie(20)
    s = _con(
        df,
        p0=dict(direccion=1, riesgo=5.0, nivel_entrada=100.0, objetivo=104.0),
        p3=dict(direccion=1, riesgo=5.0, nivel_entrada=104.0, objetivo=110.0),
    )
    # el 1m toca 100.5 en la vela 6 (> 100 pero < 104): la espera de 100 ya fue reemplazada en la vela 3
    assert simular(df, s, ESPERA, intrabar=_m1_con_toque(20, 6)) == []
    # si el toque llega ANTES del reemplazo (vela 2), entra al nivel viejo
    tr = simular(df, s, ESPERA, intrabar=_m1_con_toque(20, 2))
    assert len(tr) == 1 and tr[0].entrada == 100.0


def test_largo_y_corto_conviven():
    df = _serie(12)
    s = _con(
        df,
        p0=dict(direccion=1, riesgo=5.0, nivel_entrada=100.0, objetivo=104.0),
        p1=dict(direccion=-1, riesgo=5.0, nivel_entrada=98.0, objetivo=94.0),
    )
    filas = _llano(99.0, 12 * PASO, "")
    filas[3 * PASO + 1] = (99.0, 99.2, 97.5, 97.9)  # el corto cruza en la vela 3
    for m in range(3 * PASO + 2, 3 * PASO + 12):
        filas[m] = (97.9, 98.0, 93.0, 94.0)
    tr = simular(df, s, ESPERA, intrabar=_m1(filas, "2024-01-01 00:00"))
    assert len(tr) == 1 and tr[0].direccion == -1  # el largo sigue esperando y nunca cruza


def test_se_valida_la_posicion_abierta_al_disparar():
    df = _serie(30)
    # una señal sin espera (puerta 1) abre y queda posicionada; otra espera y dispara con la posición abierta
    s = _con(
        df,
        p0=dict(direccion=1, riesgo=5.0, nivel_entrada=100.0, objetivo=130.0),  # trade largo, objetivo lejano
        p1=dict(direccion=-1, riesgo=5.0, nivel_entrada=98.0, objetivo=80.0),
    )
    filas = _llano(99.0, 30 * PASO, "")
    filas[1 * PASO + 1] = (99.0, 100.5, 98.9, 100.2)  # el largo entra en la vela 1
    for m in range(1 * PASO + 2, 30 * PASO):
        filas[m] = (100.2, 100.4, 99.8, 100.2)
    filas[4 * PASO] = (100.2, 100.4, 97.5, 98.0)  # el corto toca su nivel (98) con el largo abierto
    tr = simular(df, s, ESPERA, intrabar=_m1(filas, "2024-01-01 00:00"))
    assert [t.direccion for t in tr] == [1]  # el corto se abandona: había una posición abierta


def test_puerta_1_no_espera():
    df = velas([(99, 99.5, 98.5, 100.5)] + [(99, 99.5, 98.5, 99)] * 9, freq=f"{PASO}min")
    s = _con(df, p0=dict(direccion=1, riesgo=5.0, nivel_entrada=100.0, objetivo=104.0))  # nace disparada
    filas = _llano(99.0, 10 * PASO, "")
    tr = simular(df, s, ESPERA_2P, intrabar=_m1(filas, "2024-01-01 00:00"))
    assert tr and tr[0].entrada == 99.0  # al mercado, en la apertura de t+1
    assert len(tr) == len(simular(df, s, Config(**BASE, puertas=2), intrabar=_m1(filas, "2024-01-01 00:00")))


def test_apagada_no_cambia_nada_y_la_config_registrada_es_la_de_siempre():
    df = _serie(12)
    s = _con(df, p0=dict(direccion=1, riesgo=5.0, nivel_entrada=100.0, objetivo=104.0))
    m1 = _m1_con_toque(12, 1)
    assert simular(df, s, UNA, intrabar=m1) == simular(df, s, Config(**BASE, espera_velas=0), intrabar=m1)
    assert "espera_velas" not in UNA.como_dict()
    assert "espera_velas" not in Config().como_dict()
    assert ESPERA.como_dict()["espera_velas"] == 9


def test_sin_look_ahead_el_futuro_lejano_no_cambia_la_entrada():
    df = _serie(12)
    s = _con(df, p0=dict(direccion=1, riesgo=5.0, nivel_entrada=100.0, objetivo=104.0))
    m1 = _m1_con_toque(12, 5)
    a = simular(df, s, ESPERA, intrabar=m1)[0]
    df2 = df.copy()
    df2.iloc[10:] = [99.0, 500.0, 1.0, 3.0, 1.0]
    b = simular(df2, s, ESPERA, intrabar=m1)[0]
    assert (a.entrada, a.abierto_en, a.stop) == (b.entrada, b.abierto_en, b.stop)


def test_espera_negativa_es_invalida():
    df = _serie(3)
    with pytest.raises(ValueError):
        simular(df, _con(df), Config(**BASE, espera_velas=-1), intrabar=_m1(_llano(99, 15, ""), "2024-01-01 00:00"))


# ---- contra un oráculo ingenuo de replayConEspera, vela de 1m por vela de 1m ------------------------

def _oraculo(df, s, m1, n_espera, puertas=1):
    """Transcripción directa de `replayConEspera` (sin posición abierta: sólo las entradas y su orden)."""
    t_ms = pd.DatetimeIndex(df.index).as_unit("ms").asi8
    paso = t_ms[1] - t_ms[0]
    tm = pd.DatetimeIndex(m1.index).as_unit("ms").asi8
    hi, lo = m1["high"].to_numpy(), m1["low"].to_numpy()
    vivas, entradas = {}, []
    for i in range(len(df) - 1):
        ahora = t_ms[i] + paso
        for d in list(vivas):
            w = vivas[d]
            for k in range(np.searchsorted(tm, w["cursor"]), len(tm)):
                if tm[k] >= min(w["expira"], ahora):
                    break
                if (hi[k] >= w["nivel"]) if d > 0 else (lo[k] <= w["nivel"]):
                    entradas.append((tm[k], d, w["nivel"]))
                    del vivas[d]
                    break
            else:
                pass
            if d in vivas:
                if w["expira"] <= ahora:
                    del vivas[d]
                else:
                    w["cursor"] = ahora
        d = int(s["direccion"].iloc[i])
        if d == 0:
            continue
        nivel = float(s["nivel_entrada"].iloc[i])
        if puertas == 2 and (df["close"].iloc[i] - nivel) * d >= 0:
            continue
        p = vivas.get(d)
        if p and abs(nivel - p["nivel"]) / p["nivel"] < 0.005:
            p["expira"] = max(p["expira"], ahora + n_espera * paso)
            continue
        vivas[d] = dict(nivel=nivel, cursor=ahora, expira=ahora + n_espera * paso)
    return sorted(entradas)


@pytest.mark.parametrize("semilla", range(8))
def test_coincide_con_el_oraculo_ingenuo(semilla):
    rng = np.random.default_rng(semilla)
    n = 60
    precio = 100 * np.exp(np.cumsum(rng.normal(0, 0.002, n * PASO)))
    m1 = _m1([(p, p * 1.001, p * 0.999, p) for p in precio], "2024-01-01 00:00")
    df = velas(
        [(precio[k * PASO], precio[k * PASO : (k + 1) * PASO].max() * 1.001,
          precio[k * PASO : (k + 1) * PASO].min() * 0.999, precio[(k + 1) * PASO - 1]) for k in range(n)],
        freq=f"{PASO}min",
    )
    s = _con(df)
    for i in range(0, n - 1):
        if rng.random() < 0.25:
            d = 1 if rng.random() < 0.5 else -1
            nivel = float(df["close"].iloc[i] * (1 + d * rng.uniform(0.0005, 0.006)))
            s.iloc[i, s.columns.get_loc("direccion")] = d
            s.iloc[i, s.columns.get_loc("riesgo")] = nivel * 0.01
            s.iloc[i, s.columns.get_loc("nivel_entrada")] = nivel
    # Posición de una vela (timeout 1): el bloqueo es el de «una posición a la vez, validada al disparar».
    cfg = Config(**BASE, espera_velas=9, timeout_velas=1)
    obtenido = [
        (pd.Timestamp(t.abierto_en).as_unit("ms").value // 10**6, t.direccion)
        for t in simular(df, s, cfg, intrabar=m1) if t.motivo != "NO_ENTRA"
    ]
    t_ms = pd.DatetimeIndex(df.index).as_unit("ms").asi8
    esperado, libre = [], 0
    for toque, d, _ in _oraculo(df, s, m1, 9):
        if toque < libre:
            continue  # disparó con una posición abierta: abandonada
        j = int(np.searchsorted(t_ms, toque, "right")) - 1
        esperado.append((int(t_ms[j]), d))
        libre = int(t_ms[j]) + PASO * 60_000  # la posición dura la vela de entrada
    assert obtenido == esperado
    assert len(esperado) >= 2  # la muestra no es trivial


def test_la_paridad_scalp_1h_activa_la_espera_con_las_tolerancias_de_antes():
    caso = next(c for c in validacion.CASOS if c.estrategia == "scalp_1h")
    assert caso.cfg.espera_velas == 9
    assert (caso.tol_n, caso.tol_avg) == (0.05, 0.03)
    assert (caso.esperado_n, caso.esperado_avg) == (6250, -0.128)
