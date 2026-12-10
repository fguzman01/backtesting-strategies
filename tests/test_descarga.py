import datetime as dt
import io
import re
import zipfile

from bt import data


def _zip_mes(y, m):
    buf = io.BytesIO()
    filas = []
    d = dt.date(y, m, 1)
    while d.month == m:
        t = int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.UTC).timestamp() * 1000)
        filas.append(f"{t},1,2,0.5,1.5,10,0,0,0,0,0,0")
        d += dt.timedelta(days=1)
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.csv", "\n".join(filas))
    return buf.getvalue()


def test_descarga_incremental_y_completa(tmp_path, monkeypatch):
    pedidos = []
    hoy = dt.datetime.now(dt.UTC).date()

    def falso_get(url):
        pedidos.append(url)
        mm = re.search(r"-(\d{4})-(\d{2})\.zip$", url)
        if not mm or "/daily/" in url:
            return None
        y, m = int(mm[1]), int(mm[2])
        return None if (y, m) >= (hoy.year, hoy.month) else _zip_mes(y, m)  # el mes en curso aún no existe

    monkeypatch.setattr(data, "_get", falso_get)
    ruta = data.descargar("XUSDT", "1d", "2024-01", base=tmp_path)
    primera = len([u for u in pedidos if "/monthly/" in u])
    df = data.desde_csv(ruta)
    assert df.index[0].date() == dt.date(2024, 1, 1)
    assert not df.index.has_duplicates and df.index.is_monotonic_increasing

    pedidos.clear()
    data.descargar("XUSDT", "1d", "2024-01", base=tmp_path)
    segunda = len([u for u in pedidos if "/monthly/" in u])
    assert segunda <= 3 < primera  # sólo los últimos meses
    assert data.desde_csv(ruta).equals(df)


def test_calidad_detecta_huecos_duplicados_y_saltos():
    import pandas as pd
    idx = pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-02", "2024-01-05"], utc=True)
    df = pd.DataFrame({"close": [1.0, 1.1, 1.1, 2.0], "volume": [1, 0, 1, 1]}, index=idx)
    c = data.calidad(df, 1440)
    assert c["duplicadas"] == 1 and c["huecos"] == 2 and c["volumenCero"] == 1 and c["saltos"] == 1
    assert c["inconsistentes"] == 0  # sin OHLC no se puede juzgar


def test_velas_imposibles():
    import pandas as pd
    idx = pd.date_range("2024-01-01", periods=3, freq="1D", tz="UTC")
    df = pd.DataFrame({"open": [1, 1, 1], "high": [1.2, 0.9, 1.1], "low": [0.9, 0.8, 1.05],
                       "close": [1.1, 1, 1.0], "volume": 1.0}, index=idx)
    assert data.calidad(df, 1440)["inconsistentes"] == 2  # máximo bajo la apertura; mínimo sobre el cierre


def test_cargar_extendida_antepone_spot(tmp_path):
    import pandas as pd

    def escribir(mercado, desde, n, precio):
        idx = pd.date_range(desde, periods=n, freq="1D", tz="UTC")
        df = pd.DataFrame({"time": idx.as_unit("ms").asi8, "open": precio, "high": precio + 1,
                           "low": precio - 1, "close": precio, "volume": 1.0})
        ruta = data.ruta_local("XUSDT", "1d", mercado, tmp_path)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(ruta, index=False)

    escribir("futures", "2019-09-10", 10, 200.0)
    assert data.cargar_extendida("XUSDT", "1d", tmp_path).index[0] == pd.Timestamp("2019-09-10", tz="UTC")
    escribir("spot", "2019-09-01", 15, 100.0)  # se solapa con los futuros: manda futuros
    df = data.cargar_extendida("XUSDT", "1d", tmp_path)
    assert df.index[0] == pd.Timestamp("2019-09-01", tz="UTC") and len(df) == 19
    assert not df.index.has_duplicates
    assert float(df.loc["2019-09-09", "close"]) == 100 and float(df.loc["2019-09-10", "close"]) == 200
    assert df.attrs["inicio_futuros"].startswith("2019-09-10")


# --- #142: columnas de tomadores y premiumIndexKlines ---------------------------------------------------

def _zip_klines(y, m, prefijo_cols=("1", "2", "0.5", "1.5", "10")):
    buf = io.BytesIO()
    filas = []
    d = dt.date(y, m, 1)
    while d.month == m:
        t = int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.UTC).timestamp() * 1000)
        filas.append(",".join([str(t), *prefijo_cols, "0", "1000", "77", "6", "400", "0"]))
        d += dt.timedelta(days=1)
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.csv", "\n".join(filas))
    return buf.getvalue()


def test_parsear_zip_completo_trae_los_tomadores_y_el_simple_no():
    blob = _zip_klines(2024, 1)
    t = int(dt.datetime(2024, 1, 1, tzinfo=dt.UTC).timestamp() * 1000)
    assert data.parsear_zip(blob)[t] == [str(t), "1", "2", "0.5", "1.5", "10"]
    assert data.parsear_zip(blob, completo=True)[t] == [str(t), "1", "2", "0.5", "1.5", "10", "1000", "77", "6", "400"]


def test_descarga_guarda_columnas_nuevas_y_cache_vieja_se_regenera(tmp_path, monkeypatch):
    hoy = dt.datetime.now(dt.UTC).date()
    monkeypatch.setattr(data, "_get", lambda u: None if re.search(r"-(\d{4})-(\d{2})\.zip$", u) is None
                        or "/daily/" in u or (int(u[-11:-7]), int(u[-6:-4])) >= (hoy.year, hoy.month)
                        else _zip_klines(int(u[-11:-7]), int(u[-6:-4])))
    ruta = data.ruta_local("XUSDT", "1d", base=tmp_path)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("time,open,high,low,close,volume\n1704067200000,9,9,9,9,9\n")  # caché anterior a #142
    data.descargar("XUSDT", "1d", "2024-01", base=tmp_path)
    df = data.desde_csv(ruta)
    assert list(df.columns) == data.COLUMNAS[1:] + data.COLUMNAS_TOMADORES
    assert df["close"].iloc[0] == 1.5  # la fila vieja se reemplazó por la bajada completa
    assert df["taker_buy_base"].iloc[0] == 6 and df["trades"].iloc[0] == 77
    assert not (tmp_path / "futures-XUSDT-1d.nuevo").exists()


def test_cache_vieja_se_lee_igual(tmp_path):
    ruta = tmp_path / "v.csv"
    ruta.write_text("time,open,high,low,close,volume\n1704067200000,1,2,0.5,1.5,10\n")
    assert list(data.desde_csv(ruta).columns) == ["open", "high", "low", "close", "volume"]


def _velas_sinteticas():
    import numpy as np
    import pandas as pd

    rng = np.random.default_rng(3)
    idx = pd.date_range("2023-01-01", periods=400, freq="1D", tz="UTC", name="time")
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, len(idx))))
    open_ = np.concatenate([[close[0]], close[:-1]])
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.01,
                         "low": np.minimum(open_, close) * 0.99, "close": close,
                         "volume": rng.uniform(1, 2, len(idx))}, index=idx)


def test_evaluacion_con_columnas_nuevas_da_el_mismo_numero():
    """Regla 6: las columnas de tomadores no mueven ningún número de las evaluaciones existentes."""
    from bt import run

    base = _velas_sinteticas()
    ext = base.assign(quote_volume=1.0, trades=5.0, taker_buy_base=0.4, taker_buy_quote=40.0)
    a = run.correr("donchian_breakout", base, simbolo="BTCUSDT", intervalo="1d", desde="2023-01-01")
    b = run.correr("donchian_breakout", ext, simbolo="BTCUSDT", intervalo="1d", desde="2023-01-01")
    assert a.informe == b.informe


def _zip_premio(y, m):
    return _zip_klines(y, m)


def test_descargar_y_cargar_premio(tmp_path, monkeypatch):
    hoy = dt.datetime.now(dt.UTC).date()
    pedidos = []

    def falso_get(url):
        pedidos.append(url)
        mm = re.search(r"-(\d{4})-(\d{2})\.zip$", url)
        if not mm or "/daily/" in url or "premiumIndexKlines" not in url:
            return None
        y, m = int(mm[1]), int(mm[2])
        return None if (y, m) >= (hoy.year, hoy.month) else _zip_premio(y, m)

    monkeypatch.setattr(data, "_get", falso_get)
    ruta = data.descargar_premio("BTCUSDT", "1d", "2024-01", base=tmp_path)
    assert any("/monthly/premiumIndexKlines/BTCUSDT/1d/BTCUSDT-1d-2024-01.zip" in u for u in pedidos)
    df = data.cargar_premio("BTCUSDT", "1d", tmp_path)
    assert list(df.columns) == data.COLUMNAS_PREMIO and ruta.exists()
    assert df.index[0].date() == dt.date(2024, 1, 1)
    with __import__("pytest").raises(RuntimeError):
        monkeypatch.setattr(data, "_get", lambda u: None)
        data.descargar_premio("ZZZUSDT", "1d", "2024-01", base=tmp_path / "otro")


def test_premio_alineado_sin_look_ahead(tmp_path, monkeypatch):
    import numpy as np
    import pandas as pd
    import pytest

    from bt import strategies
    from bt.checks import chequear_lookahead

    velas = _velas_sinteticas()
    premio = pd.DataFrame({c: np.linspace(-0.01, 0.01, 380) for c in data.COLUMNAS_PREMIO}, index=velas.index[:380])
    al = data.premio_alineado(velas, premio)
    assert (al.index == velas.index).all() and al["close"].iloc[10] == premio["close"].iloc[10]
    assert al["close"].iloc[380:].isna().all()

    # Cambiar el premio posterior a `t` no mueve lo alineado hasta `t`.
    t = 200
    futuro = premio.copy()
    futuro.iloc[t + 1:] = 99.0
    pd.testing.assert_frame_equal(al.iloc[: t + 1], data.premio_alineado(velas, futuro).iloc[: t + 1])

    # Por la vía completa (`agregar_datos`) y con una estrategia que lo usa: pasa chequear_lookahead.
    monkeypatch.setattr(data, "cargar_premio", lambda s, i, *a, **k: premio)
    df = data.agregar_datos(velas, "BTCUSDT", "1d", ("premio",))
    assert list(df.columns) == list(velas.columns) + ["premio_" + c for c in data.COLUMNAS_PREMIO]

    def senales(d, **p):
        s = strategies.cargar("donchian_breakout")(d[["open", "high", "low", "close", "volume"]])
        s["direccion"] = np.where(d["premio_close"] > 0.005, 1, s["direccion"])
        return s

    assert (senales(df)["direccion"] != strategies.cargar("donchian_breakout")(velas)["direccion"]).any()
    assert chequear_lookahead(senales, df) == []
    with pytest.raises(FileNotFoundError):
        monkeypatch.undo()
        data.cargar_premio("NOEXISTE", "1d", tmp_path)



def test_cache_vieja_no_pierde_historia_si_desde_es_posterior(tmp_path, monkeypatch):
    hoy = dt.datetime.now(dt.UTC).date()
    monkeypatch.setattr(data, "_get", lambda u: None if re.search(r"-(\d{4})-(\d{2})\.zip$", u) is None
                        or "/daily/" in u or (int(u[-11:-7]), int(u[-6:-4])) >= (hoy.year, hoy.month)
                        else _zip_klines(int(u[-11:-7]), int(u[-6:-4])))
    ruta = data.ruta_local("XUSDT", "1d", base=tmp_path)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("time,open,high,low,close,volume\n1577836800000,9,9,9,9,9\n")  # 2020-01-01
    data.descargar("XUSDT", "1d", "2024-01", base=tmp_path)
    assert data.desde_csv(ruta).index[0].date() == dt.date(2020, 1, 1)
