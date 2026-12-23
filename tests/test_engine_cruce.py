"""Entrada al cruce con velas de 1m (#185): como el bot de btc-signal-web, detrás de Config.entrada_cruce."""

import numpy as np
import pytest

from bt.engine import Config, simular, simular_ambos
from conftest import senal, velas

SIN_FEE = Config(fee_pct_por_lado=0.0)
CRUCE = Config(fee_pct_por_lado=0.0, entrada_cruce=True)
DOS = Config(fee_pct_por_lado=0.0, entrada_cruce=True, puertas=2)
UNA = Config(fee_pct_por_lado=0.0, entrada_cruce=True, puertas=1)
tope = lambda x: Config(fee_pct_por_lado=0.0, entrada_cruce=True, max_desliz_r=x)  # noqa: E731


def _m1(filas, inicio):
    return velas(filas, inicio=inicio, freq="1min")


def _caso(cierre_senal=99.0, **extra):
    """Vela 0 (00:00) = señal, cierra en `cierre_senal`; vela 1 (00:05) = donde se entra; vela 2 = resto.
    Largo con nivel 100 y stop 95 (R del plan = 5)."""
    df = velas(
        [(99, 99.5, 98.5, cierre_senal), (99, 103, 98, 102), (102, 111, 101, 110)], freq="5min"
    )
    s = senal(df, {0: dict(direccion=1, stop=95, objetivo=110, **extra)})
    s["nivel_entrada"] = np.nan
    s.iloc[0, s.columns.get_loc("nivel_entrada")] = 100.0
    return df, s


# vela 1 de la estrategia = 00:05–00:10; sus 1m
M1_CRUCE = _m1(
    [(99, 99.5, 98, 99), (99, 100.5, 99, 100.2), (100.2, 101, 100, 101), (101, 103, 101, 102), (102, 102, 101, 102)],
    "2024-01-01 00:05",
)


def test_entra_al_nivel_cuando_el_1m_lo_cruza():
    df, s = _caso()
    tr = simular(df, s, CRUCE, intrabar=M1_CRUCE)[0]
    assert tr.entrada == 100.0  # el nivel, no la apertura (99) de la vela
    assert tr.abierto_en.startswith("2024-01-01T00:05")
    assert tr.motivo == "TP" and tr.r_bruto == pytest.approx(2.0)


def test_llena_al_peor_si_el_1m_abre_mas_alla_del_nivel():
    df, s = _caso()
    m1 = _m1([(99, 99.5, 98, 99), (101, 101.5, 100.8, 101.2), (101.2, 103, 101, 102)], "2024-01-01 00:05")
    tr = simular(df, s, CRUCE, intrabar=m1)[0]
    assert tr.entrada == 101.0  # abrió más allá: lo mejor que había era la apertura


def test_corto_cruza_hacia_abajo_y_llena_al_peor():
    df = velas([(101, 101.5, 100.5, 101), (101, 102, 97, 98), (98, 99, 90, 91)], freq="5min")
    s = senal(df, {0: dict(direccion=-1, stop=105, objetivo=90)})
    s["nivel_entrada"] = np.nan
    s.iloc[0, s.columns.get_loc("nivel_entrada")] = 100.0
    m1 = _m1([(101, 101.2, 100.5, 100.8), (100.8, 100.9, 99.5, 99.6), (99.6, 99.7, 97, 98)], "2024-01-01 00:05")
    tr = simular(df, s, CRUCE, intrabar=m1)[0]
    assert tr.entrada == 100.0 and tr.direccion == -1


def test_sin_cruce_en_la_vela_no_hay_trade():
    df, s = _caso()
    m1 = _m1([(99, 99.5, 98, 99), (99, 99.8, 98.5, 99.5)], "2024-01-01 00:05")
    tr = simular(df, s, CRUCE, intrabar=m1)
    assert [t.motivo for t in tr] == ["NO_ENTRA"] and not tr[0].resuelto and tr[0].r_neto == 0


def test_sin_1m_en_la_ventana_cae_al_supuesto_actual():
    df, s = _caso()
    lejos = _m1([(100, 101, 99, 100)], "2024-02-01")
    assert simular(df, s, CRUCE, intrabar=lejos) == simular(df, s, SIN_FEE)
    # sin intrabar tampoco se puede cruzar
    assert simular(df, s, CRUCE) == simular(df, s, SIN_FEE)


def test_sin_nivel_en_la_senal_cae_al_supuesto_actual():
    df, s = _caso()
    s["nivel_entrada"] = np.nan
    assert simular(df, s, CRUCE, intrabar=M1_CRUCE) == simular(df, s, SIN_FEE, intrabar=M1_CRUCE)


def test_deslizamiento_por_encima_del_tope_no_abre():
    df, s = _caso()
    m1 = _m1([(99, 99.5, 98, 99), (104, 104.5, 103.5, 104), (104, 105, 103, 104)], "2024-01-01 00:05")
    # llena en 104: 4/5 = 0.8R del plan
    assert simular(df, s, tope(0.6), intrabar=m1)[0].motivo == "NO_ENTRA"
    tr = simular(df, s, tope(0.9), intrabar=m1)[0]
    assert tr.entrada == 104.0 and tr.resuelto
    # sin tope no filtra
    assert simular(df, s, CRUCE, intrabar=m1)[0].entrada == 104.0


def test_una_puerta_espera_el_cruce_aunque_la_senal_haya_nacido_disparada():
    # cierra en 100.5 (ya más allá del nivel 100) pero la vela siguiente abre en 99 y cruza después.
    df, s = _caso(cierre_senal=100.5)
    tr = simular(df, s, UNA, intrabar=M1_CRUCE)[0]
    assert tr.entrada == 100.0


def test_dos_puertas_la_nacida_disparada_entra_al_mercado_en_la_apertura():
    df, s = _caso(cierre_senal=100.5)
    tr = simular(df, s, DOS, intrabar=M1_CRUCE)[0]
    assert tr.entrada == 99.0  # apertura de t+1 (puerta 1)
    # la que no nació disparada sigue esperando el cruce
    df2, s2 = _caso(cierre_senal=99.0)
    assert simular(df2, s2, DOS, intrabar=M1_CRUCE)[0].entrada == 100.0


def test_puertas_invalidas():
    df, s = _caso()
    with pytest.raises(ValueError):
        simular(df, s, Config(puertas=3))


def test_lo_anterior_a_la_entrada_dentro_de_la_vela_no_cuenta():
    # Antes del cruce el 1m toca 94 (bajo el stop 95); la vela de la estrategia tiene low 94 pero
    # eso pasó ANTES de entrar: no puede parar la posición.
    df = velas([(99, 99.5, 98.5, 99), (99, 103, 94, 102), (102, 111, 101, 110)], freq="5min")
    s = senal(df, {0: dict(direccion=1, stop=95, objetivo=110)})
    s["nivel_entrada"] = np.nan
    s.iloc[0, s.columns.get_loc("nivel_entrada")] = 100.0
    m1 = _m1([(99, 99, 94, 95), (95, 100.5, 95, 100.2), (100.2, 103, 100.2, 102)], "2024-01-01 00:05")
    tr = simular(df, s, CRUCE, intrabar=m1)[0]
    assert tr.entrada == 100.0 and tr.motivo == "TP"  # el stop de 95 sólo vale desde la entrada
    # y un stop DESPUÉS de entrar sí corta
    m2 = _m1([(99, 99, 98, 99), (99, 100.5, 99, 100.2), (100.2, 100.3, 94, 95)], "2024-01-01 00:05")
    assert simular(df, s, CRUCE, intrabar=m2)[0].motivo == "SL"


def test_sin_look_ahead_el_futuro_lejano_no_cambia_donde_se_entra():
    df, s = _caso()
    a = simular(df, s, CRUCE, intrabar=M1_CRUCE)[0]
    # cambiar el futuro lejano (vela 2) no cambia dónde se entra
    df2 = df.copy()
    df2.iloc[2] = [102, 500, 1, 3, 1]
    b = simular(df2, s, CRUCE, intrabar=M1_CRUCE)[0]
    assert (a.entrada, a.abierto_en, a.stop) == (b.entrada, b.abierto_en, b.stop)


def test_determinismo():
    df, s = _caso()
    assert simular_ambos(df, s, CRUCE, intrabar=M1_CRUCE) == simular_ambos(df, s, CRUCE, intrabar=M1_CRUCE)


def test_apagado_el_resultado_y_la_config_registrada_son_idénticos_a_hoy():
    df, s = _caso()
    con_nivel = simular(df, s, SIN_FEE, intrabar=M1_CRUCE)
    sin_nivel = simular(df, s.drop(columns="nivel_entrada"), SIN_FEE, intrabar=M1_CRUCE)
    assert con_nivel == sin_nivel
    assert set(Config().como_dict()) == {
        "fee_pct_por_lado", "deslizamiento_pct", "timeout_velas", "objetivo_r",
        "cerrar_al_final", "breakeven_r", "tp1_r", "tp1_cierre",
    }
    assert "entrada_cruce" in CRUCE.como_dict()
