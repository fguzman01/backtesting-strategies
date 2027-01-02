"""Velas de Binance desde data.binance.vision.

Port de `btc-signal-web/scripts/bajar-klines-vision.py`: zips mensuales más los diarios del mes en
curso, porque la API REST tarda horas para años de velas finas y los zips minutos.

Uso:
    python -m bt.data BTCUSDT 1d 2020-01
    python -m bt.data PAXGUSDT 1d 2020-01 --mercado spot
    python -m bt.data BTCUSDT 1d 2020-01 --funding      # también data/funding/BTCUSDT.csv
    python -m bt.data BTCUSDT metrics 2021-12            # open interest, largos/cortos, volumen comprador
    python -m bt.data BTCUSDT premium 1h 2020-01         # premiumIndexKlines: base perpetuo–spot
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

BASES = {
    "futures": "https://data.binance.vision/data/futures/um",
    "spot": "https://data.binance.vision/data/spot",
}
COLUMNAS = ["time", "open", "high", "low", "close", "volume"]
DIR_DATOS = Path("data") / "klines"
DIR_FUNDING = Path("data") / "funding"
DIR_METRICAS = Path("data") / "metrics"
DIR_PREMIO = Path("data") / "premium"
# Columnas agregadas de las velas (#142): no entran en COLUMNAS ni en el motor; sólo las ven las estrategias.
# Posiciones en el zip de klines: 7 quote_volume, 8 trades, 9 taker_buy_base, 10 taker_buy_quote.
COLUMNAS_TOMADORES = ["quote_volume", "trades", "taker_buy_base", "taker_buy_quote"]
COLUMNAS_PREMIO = ["open", "high", "low", "close"]
# Columnas numéricas de las métricas diarias de futuros (cada 5 min). Se confirman en Actions
# (`metricas-confirmar.yml`): el parseo usa los nombres del encabezado, no posiciones.
COLUMNAS_METRICAS = [
    "sum_open_interest", "sum_open_interest_value", "count_toptrader_long_short_ratio",
    "sum_toptrader_long_short_ratio", "count_long_short_ratio", "sum_taker_long_short_vol_ratio",
]


def ruta_local(simbolo: str, intervalo: str, mercado: str = "futures", base: Path = DIR_DATOS) -> Path:
    return base / f"{mercado}-{simbolo.upper()}-{intervalo}.csv"


def _get(url: str) -> bytes | None:
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return r.read()
    except Exception:
        return None


def _a_ms(t: int) -> int:
    # Desde 2025 los zips de spot vienen en microsegundos.
    return t // 1000 if t > 10**14 else t


def parsear_zip(blob: bytes, completo: bool = False) -> dict[int, list[str]]:
    """Filas `time -> [time, o, h, l, c, v]` de un zip de klines. Ignora cabeceras.

    Con `completo=True` se suman `COLUMNAS_TOMADORES` (volumen en dólares, trades, volumen comprado por
    tomadores); si la fila no las trae quedan vacías (NaN al cargar).
    """
    filas: dict[int, list[str]] = {}
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for nombre in z.namelist():
            texto = z.read(nombre).decode()
            for fila in csv.reader(io.StringIO(texto)):
                if not fila or not fila[0].strip().isdigit():
                    continue
                t = _a_ms(int(fila[0]))
                fila_t = [str(t), *fila[1:6]]
                if completo:
                    fila_t += [fila[i] if len(fila) > i else "" for i in (7, 8, 9, 10)]
                filas[t] = fila_t
    return filas


def _meses(desde: dt.date, hasta: dt.date):
    y, m = desde.year, desde.month
    while (y, m) <= (hasta.year, hasta.month):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


HILOS = 8


def _desde_incremental(destino: Path, inicio: dt.date) -> tuple[dt.date, dict[int, list[str]]]:
    """Si ya hay un CSV local, se conservan sus filas y se rebaja sólo desde el mes anterior a la última.

    Rebajar el último mes (y el anterior) cubre el caso de un mes que la vez pasada vino por diarios
    incompletos. Lo de antes no cambia: los zips mensuales de Binance son históricos fijos.
    """
    if not destino.exists():
        return inicio, {}
    with destino.open() as f:
        filas = {int(r[0]): r for r in csv.reader(f) if r and r[0].isdigit()}
    if not filas:
        return inicio, {}
    primera = dt.datetime.fromtimestamp(min(filas) / 1000, dt.UTC).date()
    if primera > inicio.replace(day=1) + dt.timedelta(days=62):
        # El archivo empieza mucho después de lo pedido: puede que antes no se pidiera tan atrás.
        return inicio, filas
    ultima = dt.datetime.fromtimestamp(max(filas) / 1000, dt.UTC).date()
    y, m = _mes_anterior(ultima)
    return max(inicio, dt.date(y, m, 1)), filas


def _mes_klines(raiz: str, raiz_d: str, simbolo: str, intervalo: str, y: int, m: int, hoy: dt.date,
                completo: bool = False):
    blob = _get(f"{raiz}/{simbolo}-{intervalo}-{y}-{m:02d}.zip")
    if blob:
        return parsear_zip(blob, completo)
    filas: dict[int, list[str]] = {}
    if (y, m) >= (hoy.year, hoy.month) or (y, m) == _mes_anterior(hoy):
        # El mensual del mes en curso (y a veces del anterior) aún no existe: ir por diarios.
        d = dt.date(y, m, 1)
        while d.month == m and d < hoy:
            b = _get(f"{raiz_d}/{simbolo}-{intervalo}-{d.isoformat()}.zip")
            if b:
                filas.update(parsear_zip(b, completo))
            d += dt.timedelta(days=1)
    return filas


def _cache_completa(destino: Path) -> bool:
    """¿El CSV local ya trae las columnas de tomadores? Una caché vieja (6 columnas) se rebaja entera."""
    with destino.open() as f:
        return f.readline().strip().split(",") == COLUMNAS + COLUMNAS_TOMADORES


def descargar(
    simbolo: str, intervalo: str, desde: str = "2020-01", mercado: str = "futures", base: Path = DIR_DATOS
) -> Path:
    """Baja desde `desde` (AAAA-MM) hasta ayer, en paralelo por mes, y completa el CSV local.

    Si el CSV ya existe sólo se rebajan los últimos meses (ver `_desde_incremental`).
    """
    simbolo = simbolo.upper()
    raiz = f"{BASES[mercado]}/monthly/klines/{simbolo}/{intervalo}"
    raiz_d = f"{BASES[mercado]}/daily/klines/{simbolo}/{intervalo}"
    hoy = dt.datetime.now(dt.UTC).date()
    destino = ruta_local(simbolo, intervalo, mercado, base)
    if destino.exists() and not _cache_completa(destino):
        # Caché anterior a #142: sin columnas de tomadores. Se rebaja entera (las 6 primeras no cambian).
        previas = destino
        destino = destino.with_suffix(".nuevo")
        inicio, filas = dt.datetime.strptime(desde, "%Y-%m").date(), {}
        with previas.open() as f:
            t0 = [int(r[0]) for r in csv.reader(f) if r and r[0].isdigit()]
        if t0:  # no se pierde historia: se rebaja desde el inicio de la caché vieja si es anterior a `desde`
            inicio = min(inicio, dt.datetime.fromtimestamp(min(t0) / 1000, dt.UTC).date().replace(day=1))
    else:
        previas = None
        inicio, filas = _desde_incremental(destino, dt.datetime.strptime(desde, "%Y-%m").date())

    with ThreadPoolExecutor(HILOS) as ex:
        for parte in ex.map(lambda ym: _mes_klines(raiz, raiz_d, simbolo, intervalo, *ym, hoy, True),
                            list(_meses(inicio, hoy))):
            filas.update(parte)

    if not filas:
        raise RuntimeError(f"sin datos para {mercado} {simbolo} {intervalo} desde {desde}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLUMNAS + COLUMNAS_TOMADORES)
        for t in sorted(filas):
            w.writerow(filas[t])
    if previas is not None:
        destino.replace(previas)
        destino = previas
    return destino


def _mes_anterior(d: dt.date) -> tuple[int, int]:
    return (d.year - 1, 12) if d.month == 1 else (d.year, d.month - 1)


def descargar_funding(simbolo: str, desde: str = "2020-01", base: Path = DIR_FUNDING) -> Path:
    """Funding histórico de futuros USDⓈ-M → data/funding/<SIMBOLO>.csv (time,rate)."""
    simbolo = simbolo.upper()
    raiz = f"{BASES['futures']}/monthly/fundingRate/{simbolo}"
    hoy = dt.datetime.now(dt.UTC).date()
    destino = base / f"{simbolo}.csv"
    inicio, previas = _desde_incremental(destino, dt.datetime.strptime(desde, "%Y-%m").date())
    filas: dict[int, str] = {t: r[1] for t, r in previas.items()}

    def mes(ym):
        blob = _get(f"{raiz}/{simbolo}-fundingRate-{ym[0]}-{ym[1]:02d}.zip")
        if not blob:
            return {}
        out = {}
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            for fila in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())):
                if fila and fila[0].strip().isdigit():
                    # Un pago por minuto: distintas fuentes traen el mismo instante con ms de diferencia.
                    out.setdefault(int(fila[0]) // 60_000 * 60_000, fila[2])
        return out

    with ThreadPoolExecutor(HILOS) as ex:
        for parte in ex.map(mes, list(_meses(inicio, hoy))):
            filas.update(parte)
    if not filas:
        raise RuntimeError(f"sin funding para {simbolo} desde {desde}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "rate"])
        for t in sorted(filas):
            w.writerow([t, filas[t]])
    return destino


def cargar_funding(simbolo: str, base: Path = DIR_FUNDING) -> pd.Series:
    """Serie de tasas indexada por instante de pago (UTC). Vacía si no hay archivo."""
    ruta = base / f"{simbolo.upper()}.csv"
    if not ruta.exists():
        return pd.Series(dtype=float)
    df = pd.read_csv(ruta)
    indice = pd.to_datetime(df["time"], unit="ms", utc=True)
    return pd.Series(df["rate"].astype(float).to_numpy(), index=indice)


def descargar_premio(simbolo: str, intervalo: str, desde: str = "2020-01", base: Path = DIR_PREMIO) -> Path:
    """`premiumIndexKlines` de futuros USDⓈ-M → data/premium/<SIMBOLO>-<intervalo>.csv (time,open,high,low,close).

    El premio es (precio del perpetuo − índice spot) / índice: la base perpetuo–spot. Mismo patrón que las velas:
    zips mensuales y diarios del mes en curso, incremental. La URL se confirma en Actions (`metricas-confirmar.yml`).
    """
    simbolo = simbolo.upper()
    raiz = f"{BASES['futures']}/monthly/premiumIndexKlines/{simbolo}/{intervalo}"
    raiz_d = f"{BASES['futures']}/daily/premiumIndexKlines/{simbolo}/{intervalo}"
    hoy = dt.datetime.now(dt.UTC).date()
    destino = base / f"{simbolo}-{intervalo}.csv"
    inicio, previas = _desde_incremental(destino, dt.datetime.strptime(desde, "%Y-%m").date())
    filas: dict[int, list[str]] = {t: r[:5] for t, r in previas.items()}
    with ThreadPoolExecutor(HILOS) as ex:
        for parte in ex.map(lambda ym: _mes_klines(raiz, raiz_d, simbolo, intervalo, *ym, hoy),
                            list(_meses(inicio, hoy))):
            filas.update({t: r[:5] for t, r in parte.items()})
    if not filas:
        raise RuntimeError(f"sin premiumIndexKlines para {simbolo} {intervalo} desde {desde}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", *COLUMNAS_PREMIO])
        for t in sorted(filas):
            w.writerow(filas[t])
    return destino


def cargar_premio(simbolo: str, intervalo: str, base: Path = DIR_PREMIO) -> pd.DataFrame:
    """Premio indexado por la apertura de la vela (UTC). Error claro si no se bajó."""
    ruta = base / f"{simbolo.upper()}-{intervalo}.csv"
    if not ruta.exists():
        raise FileNotFoundError(f"{ruta} no existe. Bajalo con: python -m bt.data {simbolo} premium {intervalo}")
    return desde_csv(ruta)


def premio_alineado(df_velas: pd.DataFrame, premio: pd.DataFrame) -> pd.DataFrame:
    """Columnas `open/high/low/close` del premio para cada vela, sin look-ahead.

    Las `premiumIndexKlines` tienen el mismo intervalo que las velas y se alinean por apertura: la fila de la
    vela `t` cierra a la vez que la vela `t` y no trae nada posterior. NaN donde no hay premio.
    """
    return premio[COLUMNAS_PREMIO].reindex(df_velas.index)


def parsear_metricas(blob: bytes) -> dict[int, list[str]]:
    """Filas `create_time (ms UTC) -> valores de COLUMNAS_METRICAS` de un zip diario de métricas.

    Usa el encabezado para ubicar las columnas; las que falten quedan vacías (NaN al cargar).
    """
    filas: dict[int, list[str]] = {}
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for nombre in z.namelist():
            lector = csv.reader(io.StringIO(z.read(nombre).decode()))
            cab = next(lector, None)
            if not cab or "create_time" not in cab:
                raise ValueError(f"métricas sin columna create_time: {cab}")
            pos = {c: i for i, c in enumerate(cab)}
            for fila in lector:
                if not fila or not fila[pos["create_time"]].strip():
                    continue
                t = int(pd.Timestamp(fila[pos["create_time"]], tz="UTC").timestamp() * 1000)
                filas[t] = [fila[pos[c]] if c in pos and pos[c] < len(fila) else "" for c in COLUMNAS_METRICAS]
    return filas


def _dia_metricas(simbolo: str, d: dt.date) -> dict[int, list[str]]:
    from bt.universo import S3  # mismo host espejo que usa el universo

    nombre = f"metrics/{simbolo}/{simbolo}-metrics-{d.isoformat()}.zip"
    for raiz in (f"{BASES['futures']}/daily", f"{S3}/data/futures/um/daily"):
        blob = _get(f"{raiz}/{nombre}")
        if blob:
            return parsear_metricas(blob)
    return {}


def descargar_metricas(simbolo: str, desde: str = "2021-12", base: Path = DIR_METRICAS) -> Path:
    """Métricas diarias de futuros → data/metrics/<SIMBOLO>.csv (time en ms = create_time, cada 5 min).

    Incremental: con un CSV previo sólo se rebajan los últimos 3 días y lo que falte después. Un zip por día,
    en hilos. Error claro si no hay ningún dato, o si no hay desde la fecha pedida.
    """
    simbolo = simbolo.upper()
    hoy = dt.datetime.now(dt.UTC).date()
    inicio = dt.datetime.strptime(desde, "%Y-%m").date()
    destino = base / f"{simbolo}.csv"
    filas: dict[int, list[str]] = {}
    if destino.exists():
        with destino.open() as f:
            filas = {int(r[0]): r[1:] for r in csv.reader(f) if r and r[0].isdigit()}
        if filas:
            ultima = dt.datetime.fromtimestamp(max(filas) / 1000, dt.UTC).date()
            primera = dt.datetime.fromtimestamp(min(filas) / 1000, dt.UTC).date()
            if primera <= inicio + dt.timedelta(days=31):
                inicio = max(inicio, ultima - dt.timedelta(days=3))
    dias = []
    d = inicio
    while d < hoy:
        dias.append(d)
        d += dt.timedelta(days=1)
    with ThreadPoolExecutor(HILOS) as ex:
        for parte in ex.map(lambda d: _dia_metricas(simbolo, d), dias):
            filas.update(parte)
    if not filas:
        raise RuntimeError(f"sin métricas de futuros para {simbolo} desde {desde} (¿símbolo sin perpetuo USDⓈ-M?)")
    primera = dt.datetime.fromtimestamp(min(filas) / 1000, dt.UTC).date()
    if primera > dt.datetime.strptime(desde, "%Y-%m").date() + dt.timedelta(days=31):
        print(f"aviso: {simbolo} tiene métricas sólo desde {primera}, no desde {desde}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", *COLUMNAS_METRICAS])
        for t in sorted(filas):
            w.writerow([t, *filas[t]])
    return destino


def cargar_metricas(simbolo: str, base: Path = DIR_METRICAS) -> pd.DataFrame:
    """Métricas indexadas por `create_time` (UTC). Error claro si no se bajaron."""
    ruta = base / f"{simbolo.upper()}.csv"
    if not ruta.exists():
        raise FileNotFoundError(f"{ruta} no existe. Bajalo con: python -m bt.data {simbolo} metrics 2021-12")
    df = pd.read_csv(ruta)
    df.index = pd.to_datetime(df.pop("time"), unit="ms", utc=True)
    df.index.name = "create_time"
    return df.astype(float).sort_index()


def metricas_alineadas(df_velas: pd.DataFrame, metricas: pd.DataFrame, intervalo: str) -> pd.DataFrame:
    """Columnas de métricas alineadas con las velas, sin look-ahead.

    La vela `t` (índice = apertura) cierra en `t + intervalo`; recibe la ÚLTIMA fila con
    `create_time <= cierre de t`. Así sólo ve lo publicado hasta su cierre y se ejecuta en `t+1`.
    """
    from bt.spec import INTERVALOS

    cierre = df_velas.index + pd.Timedelta(minutes=INTERVALOS[intervalo])
    izq = pd.DataFrame({"cierre": cierre}, index=df_velas.index).reset_index()
    der = metricas.sort_index().reset_index().rename(columns={"create_time": "_pub"})
    m = pd.merge_asof(izq.sort_values("cierre"), der, left_on="cierre", right_on="_pub", direction="backward")
    m = m.sort_values(izq.columns[0]).set_index(izq.columns[0]).drop(columns=["cierre", "_pub"])
    m.index.name = df_velas.index.name
    return m


def metricas_agregadas_vela(df_velas: pd.DataFrame, metricas: pd.DataFrame, intervalo: str) -> pd.DataFrame:
    """Agrega TODAS las filas de métricas de cada vela (#152), sin look-ahead.

    Para la vela `t` (índice = apertura, cierra en `t + intervalo`) toma las filas con `create_time` en
    (cierre − duración de la vela, cierre]: excluye la fila del cierre anterior e incluye la del cierre.
    Columnas: `md_log_taker_media` (media de `log(sum_taker_long_short_vol_ratio)`; NaN si no entró ninguna fila)
    y `md_n_filas` (cuántas filas válidas entraron). Las filas con razón <= 0 o NaN no cuentan. El mínimo de
    filas para usar la vela lo fija la spec, no el motor.
    """
    from bt.spec import INTERVALOS

    paso = pd.Timedelta(minutes=INTERVALOS[intervalo])
    cierre = df_velas.index + paso
    m = metricas.sort_index()
    r = m["sum_taker_long_short_vol_ratio"].to_numpy(float)
    ok = np.isfinite(r) & (r > 0)
    lg = np.log(np.where(ok, r, 1.0))
    cs = np.concatenate([[0.0], np.cumsum(lg)])
    cn = np.concatenate([[0], np.cumsum(ok)])
    lo = m.index.searchsorted(cierre - paso, side="right")  # primera fila con create_time > cierre − paso
    hi = m.index.searchsorted(cierre, side="right")  # filas con create_time <= cierre
    n = cn[hi] - cn[lo]
    media = np.where(n > 0, (cs[hi] - cs[lo]) / np.maximum(n, 1), np.nan)
    return pd.DataFrame({"md_log_taker_media": media, "md_n_filas": n.astype(float)}, index=df_velas.index)


def agregar_datos(df: pd.DataFrame, simbolo: str, intervalo: str, datos) -> pd.DataFrame:
    """Suma al df de velas los datos auxiliares que pidió la spec (`universo.datos`), sin look-ahead.

    - `metricas`: columnas `m_<nombre>` (open interest, largos/cortos, tomadores) con la última fila
      publicada hasta el CIERRE de cada vela (`metricas_alineadas`).
    - `metricas_dia`: columnas `md_log_taker_media` y `md_n_filas` (media de log de la razón de tomadores y número
      de filas de las métricas con `create_time` en (cierre − duración de la vela, cierre]; `metricas_agregadas_vela`).
    - `spot`: columnas `spot_open/high/low/close/volume` de la vela spot con la misma apertura (cierra
      a la vez que la del perpetuo); NaN donde el spot no tiene vela.
    - `premio`: columnas `premio_open/high/low/close` de `premiumIndexKlines` (base perpetuo–spot), de la vela
      con la misma apertura (`premio_alineado`).
    Sin `datos` devuelve el mismo df: las estrategias que no los piden dan el mismo número.
    """
    if not datos:
        return df
    extra = []
    if "metricas" in datos:
        m = metricas_alineadas(df, cargar_metricas(simbolo), intervalo)
        extra.append(m.add_prefix("m_"))
    if "metricas_dia" in datos:
        extra.append(metricas_agregadas_vela(df, cargar_metricas(simbolo), intervalo))
    if "spot" in datos:
        sp = cargar(simbolo, intervalo, "spot")[["open", "high", "low", "close", "volume"]]
        extra.append(sp.reindex(df.index).add_prefix("spot_"))
    if "premio" in datos:
        extra.append(premio_alineado(df, cargar_premio(simbolo, intervalo)).add_prefix("premio_"))
    out = pd.concat([df, *extra], axis=1)
    out.attrs.update(df.attrs)
    return out


def calidad(df: pd.DataFrame, minutos: int, desde=None, hasta=None, habiles: bool = False) -> dict:
    """Problemas de datos dentro de una ventana: lo que el auditor revisa antes de creerle a un número.

    `habiles`: mercados que cierran el fin de semana (velas diarias de `bt.externos`): las velas esperadas son
    los días de lunes a viernes, así que un hueco es un día hábil sin vela (casi siempre un feriado)."""
    if desde is not None:
        df = df[df.index >= pd.Timestamp(desde)]
    if hasta is not None:
        df = df[df.index <= pd.Timestamp(hasta)]
    if len(df) < 2:
        return {"velas": len(df), "huecos": 0, "huecosPct": 0.0, "duplicadas": 0, "volumenCero": 0, "saltos": 0,
                "inconsistentes": 0}
    paso = pd.Timedelta(minutes=minutos)
    if habiles:
        esperadas = len(pd.bdate_range(df.index[0].normalize(), df.index[-1].normalize()))
    else:
        esperadas = int((df.index[-1] - df.index[0]) / paso) + 1
    unicas = df.index.nunique()
    ret = df["close"].pct_change().abs()
    return {
        "velas": len(df),
        "huecos": max(0, esperadas - unicas),
        "huecosPct": round(100 * max(0, esperadas - unicas) / esperadas, 3),
        "duplicadas": int(len(df) - unicas),
        "volumenCero": int((df["volume"] <= 0).sum()) if "volume" in df else 0,
        # Más de 50% en una vela. En cripto diario pasa de verdad (DOGE, SOL, XRP en 2021): es un dato
        # para mirar, NO un error. Los errores de dato son las inconsistencias de abajo.
        "saltos": int((ret > 0.5).sum()),
        "inconsistentes": _inconsistentes(df),
    }


def _inconsistentes(df: pd.DataFrame) -> int:
    """Velas imposibles: máximo por debajo de la apertura/cierre, mínimo por encima, o precios ≤ 0."""
    if not {"open", "high", "low", "close"} <= set(df.columns):
        return 0
    o, h, lo, c = df["open"], df["high"], df["low"], df["close"]
    malas = (h < o.combine(c, max)) | (lo > o.combine(c, min)) | (df[["open", "high", "low", "close"]] <= 0).any(axis=1)
    return int(malas.sum())


def cargar(simbolo: str, intervalo: str, mercado: str = "futures", base: Path = DIR_DATOS) -> pd.DataFrame:
    """DataFrame indexado por la apertura de la vela (UTC), columnas open/high/low/close/volume."""
    ruta = ruta_local(simbolo, intervalo, mercado, base)
    if not ruta.exists():
        raise FileNotFoundError(f"{ruta} no existe. Bajalo con: python -m bt.data {simbolo} {intervalo}")
    return desde_csv(ruta)


def cargar_extendida(simbolo: str, intervalo: str, base: Path = DIR_DATOS) -> pd.DataFrame:
    """Futuros, precedidos por spot en las fechas en que los futuros todavía no existían.

    Los perpetuos USDⓈ-M empiezan en 2019-09 (BTC, ETH) o 2020 (alts); el spot de varios tokens viene
    desde 2017-2018 y agrega el bajista de 2018 y el lateral de 2019 (mejora 5 de la auditoría del
    2026-11-01). En el tramo de spot no hay funding: no existía. En la unión puede haber un salto
    chico (la base entre spot y futuro). `df.attrs["inicio_futuros"]` dice dónde empiezan los futuros.
    """
    fut = cargar(simbolo, intervalo, "futures", base)
    ruta_spot = ruta_local(simbolo, intervalo, "spot", base)
    if not ruta_spot.exists():
        fut.attrs["inicio_futuros"] = fut.index[0].isoformat()
        return fut
    spot = desde_csv(ruta_spot)
    df = pd.concat([spot[spot.index < fut.index[0]], fut]).sort_index()
    df.attrs["inicio_futuros"] = fut.index[0].isoformat()
    return df


def desde_csv(ruta: Path | str) -> pd.DataFrame:
    df = pd.read_csv(ruta)
    df.index = pd.to_datetime(df.pop("time"), unit="ms", utc=True)
    df.index.name = "time"
    return df.astype(float).sort_index()


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("simbolo")
    p.add_argument("intervalo")
    p.add_argument("desde", nargs="?", default="2020-01", help="AAAA-MM")
    p.add_argument("mes", nargs="?", default=None, help=argparse.SUPPRESS)  # sólo para `premium <intervalo> <desde>`
    p.add_argument("--mercado", choices=sorted(BASES), default="futures")
    p.add_argument("--funding", action="store_true", help="bajar también el funding (sólo futuros)")
    a = p.parse_args(argv)
    if a.intervalo == "premium":
        # python -m bt.data BTCUSDT premium 1h 2020-01: el intervalo cae en `desde` y el mes en `mes`
        if not a.mes and a.desde == "2020-01":
            raise SystemExit("uso: python -m bt.data <SIMBOLO> premium <intervalo> <desde>")
        ruta = descargar_premio(a.simbolo, a.desde, a.mes or "2020-01")
        df = cargar_premio(a.simbolo, a.desde, ruta.parent)
        print(f"{ruta}: {len(df)} velas de premio, {df.index[0]} → {df.index[-1]}")
        return
    if a.intervalo == "metrics":
        ruta = descargar_metricas(a.simbolo, a.desde)
        df = cargar_metricas(a.simbolo, ruta.parent)
        print(f"{ruta}: {len(df)} filas, {df.index[0]} → {df.index[-1]}")
        return
    if a.funding:
        print(descargar_funding(a.simbolo, a.desde))
    ruta = descargar(a.simbolo, a.intervalo, a.desde, a.mercado)
    df = desde_csv(ruta)
    print(f"{ruta}: {len(df)} velas, {df.index[0]} → {df.index[-1]}")


if __name__ == "__main__":
    main()
