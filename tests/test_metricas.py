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
