import datetime as dt
import io
import zipfile

import numpy as np
import pandas as pd
import pytest

from bt import data
from bt.checks import chequear_metricas_sin_futuro

CAB = ("create_time,symbol,sum_open_interest,sum_open_interest_value,count_toptrader_long_short_ratio,"
       "sum_toptrader_long_short_ratio,count_long_short_ratio,sum_taker_long_short_vol_ratio")


def zip_dia(dia: dt.date, valor=1.0) -> bytes:
    filas = [CAB]
    t = pd.Timestamp(dia, tz="UTC")
    for i in range(1, 289):
        ts = (t + pd.Timedelta(minutes=5 * i)).strftime("%Y-%m-%d %H:%M:%S")
        filas.append(f"{ts},BTCUSDT,{valor + i},{valor * 10},1.1,1.2,1.3,{valor}")
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("m.csv", "\n".join(filas) + "\n")
    return b.getvalue()


def test_parseo_columnas():
    filas = data.parsear_metricas(zip_dia(dt.date(2024, 1, 2)))
    assert len(filas) == 288
    primera = filas[min(filas)]
    assert primera == ["2.0", "10.0", "1.1", "1.2", "1.3", "1.0"]


def test_sin_create_time():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("m.csv", "a,b\n1,2\n")
    with pytest.raises(ValueError, match="create_time"):
        data.parsear_metricas(b.getvalue())


def test_sin_datos_error_claro(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "_get", lambda url: None)
    with pytest.raises(RuntimeError, match="sin métricas"):
        data.descargar_metricas("XXXUSDT", "2024-01", tmp_path)


def test_descarga_incremental(tmp_path, monkeypatch):
    hoy = dt.datetime.now(dt.UTC).date()
    ini = hoy - dt.timedelta(days=60)
    pedidos = []

    def falso(url):
        d = dt.date.fromisoformat(url.rsplit("metrics-", 1)[1][:10])
        pedidos.append(d)
        return zip_dia(d) if d >= ini else None

    monkeypatch.setattr(data, "_get", falso)
    desde = f"{ini.year}-{ini.month:02d}"
    ruta = data.descargar_metricas("btcusdt", desde, tmp_path)
    df = data.cargar_metricas("BTCUSDT", tmp_path)
    assert ruta.name == "BTCUSDT.csv" and len(df) == 288 * (hoy - ini).days
    ultima = (df.index[-1] - pd.Timedelta(minutes=5)).date()  # el último zip trae hasta 00:00 del día siguiente
    pedidos.clear()
    data.descargar_metricas("BTCUSDT", desde, tmp_path)
    assert min(pedidos) >= ultima - dt.timedelta(days=3)
    assert len(set(pedidos)) <= 6
    assert len(data.cargar_metricas("BTCUSDT", tmp_path)) == len(df)


def _velas(n=60):
    idx = pd.date_range("2024-01-01", periods=n, freq="1h", tz="UTC", name="time")
    return pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1.0}, index=idx)


def _metricas(n=60):
    idx = pd.date_range("2024-01-01 00:05", periods=n * 12, freq="5min", tz="UTC", name="create_time")
    return pd.DataFrame({c: np.arange(len(idx), dtype=float) for c in data.COLUMNAS_METRICAS}, index=idx)


def test_alineacion_ultima_fila_hasta_el_cierre():
    v, m = _velas(), _metricas()
    al = data.metricas_alineadas(v, m, "1h")
    # vela 00:00 cierra 01:00 → última fila publicada <= 01:00 es la de 01:00 (posición 11)
    assert al["sum_open_interest"].iloc[0] == 11
    assert len(al) == len(v) and (al.index == v.index).all()


def test_cambiar_metrica_futura_no_cambia_t():
    v, m = _velas(), _metricas()
    base = data.metricas_alineadas(v, m, "1h")
    m2 = m.copy()
    m2.loc[m2.index > v.index[20] + pd.Timedelta(hours=1), :] = -999.0
    cambiada = data.metricas_alineadas(v, m2, "1h")
    assert (base.iloc[:21] == cambiada.iloc[:21]).all().all()


def test_chequeo_pasa_y_detecta():
    v, m = _velas(), _metricas()
    al = data.metricas_alineadas(v, m, "1h")
    assert chequear_metricas_sin_futuro(v, m, al, "1h") == []
    # alineación tramposa: usa la fila de una hora después del cierre
    mal = data.metricas_alineadas(v, m, "1h").shift(-12)
    assert chequear_metricas_sin_futuro(v, m, mal, "1h")


# ---- #152: metricas_dia (todas las filas de la vela, no sólo la última) ----

from bt.checks import chequear_metricas_dia_sin_futuro  # noqa: E402


def _taker(n=60, valor=None):
    """Métricas cada 5 min desde 00:05; la razón de tomadores es `valor` o crece con la fila."""
    idx = pd.date_range("2024-01-01 00:05", periods=n * 12, freq="5min", tz="UTC", name="create_time")
    r = np.full(len(idx), valor, float) if valor is not None else 1.0 + np.arange(len(idx)) / 100
    df = pd.DataFrame({c: 1.0 for c in data.COLUMNAS_METRICAS}, index=idx)
    df["sum_taker_long_short_vol_ratio"] = r
    return df


def test_agregada_media_y_conteo_a_mano():
    v, m = _velas(), _taker()
    ag = data.metricas_agregadas_vela(v, m, "1h")
    # vela 00:00 (cierra 01:00): filas 00:05..01:00 = posiciones 0..11
    esperado = np.mean(np.log(1.0 + np.arange(12) / 100))
    assert ag["md_n_filas"].iloc[0] == 12
    assert ag["md_log_taker_media"].iloc[0] == pytest.approx(esperado)
    # vela 03:00: filas 03:05..04:00 = posiciones 36..47
    assert ag["md_log_taker_media"].iloc[3] == pytest.approx(np.mean(np.log(1.0 + np.arange(36, 48) / 100)))
    assert len(ag) == len(v) and (ag.index == v.index).all()


def test_ventana_bordes():
    v = _velas(3)
    idx = pd.to_datetime(
        ["2024-01-01 01:00:00", "2024-01-01 01:00:01", "2024-01-01 02:00:00", "2024-01-01 02:00:01"], utc=True)
    m = pd.DataFrame({c: 1.0 for c in data.COLUMNAS_METRICAS}, index=idx)
    m["sum_taker_long_short_vol_ratio"] = [2.0, 3.0, 5.0, 7.0]
    ag = data.metricas_agregadas_vela(v, m, "1h")
    # vela 01:00 cierra 02:00: excluye 01:00 exacto (cierre anterior), incluye 02:00 exacto, excluye 02:00:01
    assert ag["md_n_filas"].iloc[1] == 2
    assert ag["md_log_taker_media"].iloc[1] == pytest.approx((np.log(3.0) + np.log(5.0)) / 2)
    # la vela 00:00 cierra 01:00: incluye la fila de 01:00 exacto
    assert ag["md_n_filas"].iloc[0] == 1 and ag["md_log_taker_media"].iloc[0] == pytest.approx(np.log(2.0))


def test_dia_con_huecos_n_bajo_y_sin_filas_nan():
    v = _velas(5)
    m = _taker(5)
    m = m[(m.index < "2024-01-01 02:00") | (m.index > "2024-01-01 02:30")]  # hueco de 30 min en la vela 01:00
    m = m[(m.index <= "2024-01-01 03:00") | (m.index > "2024-01-01 04:00")]  # vela 03:00 sin filas
    ag = data.metricas_agregadas_vela(v, m, "1h")
    assert ag["md_n_filas"].iloc[1] < 12 and ag["md_n_filas"].iloc[1] > 0
    assert ag["md_n_filas"].iloc[3] == 0 and np.isnan(ag["md_log_taker_media"].iloc[3])


def test_filas_invalidas_no_cuentan():
    v = _velas(2)
    m = _taker(2, valor=2.0)
    m.iloc[0:3, m.columns.get_loc("sum_taker_long_short_vol_ratio")] = [0.0, -1.0, np.nan]
    ag = data.metricas_agregadas_vela(v, m, "1h")
    assert ag["md_n_filas"].iloc[0] == 9
    assert ag["md_log_taker_media"].iloc[0] == pytest.approx(np.log(2.0))


def test_cortar_historia_en_el_cierre_no_cambia():
    v, m = _velas(), _taker()
    ag = data.metricas_agregadas_vela(v, m, "1h")
    assert chequear_metricas_dia_sin_futuro(v, m, ag, "1h") == []
    m2 = m.copy()
    m2.loc[m2.index > v.index[20] + pd.Timedelta(hours=1), :] = -999.0
    assert (ag.iloc[:21] == data.metricas_agregadas_vela(v, m2, "1h").iloc[:21]).all().all()
    # agregación tramposa: mira una hora hacia adelante
    assert chequear_metricas_dia_sin_futuro(v, m, ag.shift(-1), "1h")


def test_ventana_de_la_vela_diaria_24h():
    m = _taker(72)
    idx = pd.date_range("2024-01-01", periods=3, freq="1D", tz="UTC", name="time")
    vd = pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1.0}, index=idx)
    ag = data.metricas_agregadas_vela(vd, m, "1d")
    assert list(ag["md_n_filas"]) == [288, 288, 288]
