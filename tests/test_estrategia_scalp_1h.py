"""SCALP_1H (paso 1/3 de #179): paridad de señales contra la transcripción del motor de btc-signal-web,
sin look-ahead, determinismo y los parámetros apagados por defecto."""

import numpy as np
import pandas as pd
import pytest

from bt.checks import chequear_lookahead
from bt.engine import Config, simular
from bt.strategies import scalp_1h
from referencia import scalp_1h_ref as ref


def _velas(n=9500, seed=7) -> pd.DataFrame:
    """Velas de 1h sintéticas: regímenes de 300 horas (baja / lateral / alza) con ruido y volumen variable.
    9500 velas ≈ 56 semanas: alcanza para la EMA50 semanal y la EMA200 de 4h."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2024-01-01", periods=n, freq="1h", tz="UTC", name="time")
    deriva = np.repeat(rng.choice([-0.0006, 0.0, 0.0006], size=n // 300 + 1), 300)[:n]
    c = 100 * np.exp(np.cumsum(deriva + rng.normal(0, 0.004, n)))
    o = np.concatenate([[100.0], c[:-1]])
    r = np.abs(rng.normal(0, 0.002, n)) * c
    return pd.DataFrame(
        {"open": o, "high": np.maximum(o, c) + r, "low": np.minimum(o, c) - r, "close": c,
         "volume": rng.lognormal(3, 0.5, n)},
        index=idx,
    )


@pytest.fixture(scope="module")
def df():
    return _velas()


@pytest.fixture(scope="module")
def sen(df):
    return scalp_1h.senales(df)


@pytest.fixture(scope="module")
def oraculo(df):
    velas = [(int(t.timestamp() * 1000), r.open, r.high, r.low, r.close, r.volume)
             for t, r in zip(df.index, df.itertuples(), strict=True)]
    return ref.senales_ref(velas)


def test_paridad_vela_a_vela_con_el_oraculo(sen, oraculo):
    """Misma vela, misma dirección y mismo puntaje; y los mismos niveles de entrada, stop y riesgo."""
    dire = np.array([0 if o is None else o["direccion"] for o in oraculo])
    assert (sen["direccion"].to_numpy() == dire).all()
    con = dire != 0
    assert con.sum() > 500  # el caso sintético tiene que ejercitar la señal, no ser un cero igual a otro cero
    for col, clave in [("puntaje", "score"), ("nivel_entrada", "entrada"), ("nivel_stop", "stop"),
                       ("riesgo", "riesgo")]:
        esperado = np.array([o[clave] for o in oraculo if o is not None], dtype=float)
        np.testing.assert_allclose(sen[col].to_numpy()[con], esperado, rtol=1e-12, atol=0, err_msg=col)
    disp = np.array([int(o["disparada"]) for o in oraculo if o is not None])
    assert (sen["disparada"].to_numpy()[con] == disp).all()
    assert (sen["puntaje"].to_numpy()[~con] == 0).all() and np.isnan(sen["riesgo"].to_numpy()[~con]).all()


def test_el_caso_cubre_lo_que_la_paridad_tiene_que_probar(oraculo):
    """Sin esto la paridad podría pasar sin tocar una rama: largos y cortos, disparadas y en espera,
    y puntajes por encima y por debajo del bono (los que sólo llegan a 70 gracias al +10 del disparo)."""
    validas = [o for o in oraculo if o is not None]
    assert {o["direccion"] for o in validas} == {1, -1}
    assert {o["disparada"] for o in validas} == {True, False}
    assert any(o["score"] < 70 for o in validas)  # entra por el bono de espera
    assert any(o["score"] >= 80 for o in validas)


def test_puntaje_minimo_filtra(df, sen):
    estricto = scalp_1h.senales(df, min_puntaje=80)
    assert (estricto["direccion"] != 0).sum() < (sen["direccion"] != 0).sum()
    assert ((estricto["direccion"] != 0) <= (sen["direccion"] != 0)).all()  # sólo quita, nunca agrega


def test_las_primeras_299_velas_no_dan_senal(sen):
    assert (sen["direccion"].iloc[:299] == 0).all()


def test_sin_lookahead(df):
    # Cortar la historia en varios puntos no puede cambiar la señal de las velas anteriores.
    assert chequear_lookahead(scalp_1h.senales, df) == []
    assert chequear_lookahead(scalp_1h.senales, df, lados="corto") == []


def test_determinismo(df):
    a, b = scalp_1h.senales(df), scalp_1h.senales(df)
    pd.testing.assert_frame_equal(a, b)


def test_lados_apagado_por_defecto_y_filtra(df, sen):
    assert {-1, 1} <= set(sen["direccion"])
    cortos = scalp_1h.senales(df, lados="corto")
    largos = scalp_1h.senales(df, lados="largo")
    assert set(cortos["direccion"]) <= {0, -1} and set(largos["direccion"]) <= {0, 1}
    # Apagar los largos sólo puede agregar cortos (los que un largo de mayor puntaje tapaba), nunca quitarlos.
    assert ((sen["direccion"] == -1) <= (cortos["direccion"] == -1)).all()
    assert ((sen["direccion"] == 1) <= (largos["direccion"] == 1)).all()
    assert (sen["direccion"] == -1).sum() > 0
    with pytest.raises(ValueError):
        scalp_1h.senales(df, lados="otro")


def test_regimen_btc_apagado_por_defecto_y_exige_los_datos(df, sen):
    with pytest.raises(ValueError):
        scalp_1h.senales(df, regimen_btc=True)
    # Con BTC siempre alcista el filtro lo apaga todo; con BTC en caída sostenida deja pasar todo.
    alza = pd.Series(np.exp(np.linspace(0, 1, len(df))), index=df.index)
    baja = pd.Series(np.exp(np.linspace(2, 0, len(df))), index=df.index)
    assert (scalp_1h.senales(df, regimen_btc=True, btc_1h=alza)["direccion"] == 0).all()
    f = scalp_1h.senales(df, regimen_btc=True, btc_1h=baja)
    # los primeros 31 días no tienen retorno a 30 días: no hay régimen, no hay señal
    corte = df.index[0] + pd.Timedelta(days=32)
    assert (f["direccion"][f.index < corte] == 0).all()
    despues = f.index >= corte
    assert (f["direccion"][despues] == sen["direccion"][despues]).all()


def test_regimen_btc_sin_lookahead(df):
    rng = np.random.default_rng(3)
    btc = pd.Series(100 * np.exp(np.cumsum(rng.normal(-0.0004, 0.004, len(df)))), index=df.index)
    # el filtro de BTC usa sólo cierres diarios ya cerrados: cortar la historia no cambia lo anterior
    problemas = chequear_lookahead(
        lambda d, **kw: scalp_1h.senales(d, regimen_btc=True, btc_1h=btc.loc[d.index]), df
    )
    assert problemas == []


def test_corre_con_el_motor_con_la_gestion_del_bot(df, sen):
    """TP1 a 1.5 R con cierre total y timeout de 8 velas (480 min) son una Config del motor."""
    cfg = Config(tp1_r=scalp_1h.TP1_R, tp1_cierre=1.0, timeout_velas=scalp_1h.TIMEOUT_VELAS)
    trades = simular(df, sen, cfg)
    assert len(trades) > 100
    assert {t.motivo for t in trades} <= {"SL", "TP1", "TIMEOUT", "TP1+SL", "TP1+TP", "TP", "FIN", "SIN_RESOLVER"}
    assert simular(df, sen, cfg) == trades
