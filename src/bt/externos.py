"""Velas diarias de fuera de Binance, sólo para medir (excepción de Felipe del 2027-01-02, idea 54).

`alcance.md` pide historia en data.binance.vision. La idea 54 (tendencia en una cesta de ETF y divisas con
15–20 años de historia) necesita otra fuente, y Felipe aprobó la excepción sólo para medir: una spec con
`universo.mercado: externo` tiene que ser `medicion: true` (nunca va a `approved.json`, `bt.spec`).

Fuente fija: la API pública de gráficos de Yahoo Finance (`/v8/finance/chart`), velas de 1d. Los ETF vienen
ajustados por dividendos y splits: apertura, máximo, mínimo y cierre se multiplican por `adjclose / close`
de cada día (el retorno total, como el de quien tiene el ETF; el perpetuo no cobra dividendos pero paga
funding, ver la spec). Las divisas no tienen dividendos y el factor es 1.

Se guardan como `data/klines/externo-<SIMBOLO>-1d.csv`, el mismo formato que las velas de Binance, así que
`bt.data.cargar(s, "1d", "externo")` las lee sin cambios. La fecha de cada vela es el día de negociación a
las 00:00 UTC. Las velas imposibles (máximo bajo la apertura o el cierre, mínimo sobre ellos: pasa en las
divisas viejas de Yahoo) se corrigen llevando el máximo y el mínimo a cubrir apertura y cierre, y la cuenta
queda en `results/externos/<SIMBOLO>.json` junto con la fuente y el rango de fechas.

    python -m bt.externos GLD EURUSD       # baja y resume
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from bt.data import DIR_DATOS, ruta_local

MERCADO = "externo"
INTERVALO = "1d"
FUENTE = "Yahoo Finance, API pública de gráficos (v8/finance/chart), velas 1d ajustadas por dividendos y splits"
# Símbolo interno → ticker de Yahoo. Lista cerrada: agregar uno es parte de una spec nueva.
TICKERS = {
    "GLD": "GLD",  # oro
    "SLV": "SLV",  # plata
    "USO": "USO",  # petróleo (futuros de WTI, con el costo de roll adentro)
    "CPER": "CPER",  # cobre (futuros; desde 2011-11)
    "SPY": "SPY",
    "QQQ": "QQQ",
    "IEF": "IEF",  # bonos del Tesoro de EE. UU. a 7–10 años
    "EURUSD": "EURUSD=X",
    "USDJPY": "JPY=X",
    "GBPUSD": "GBPUSD=X",
    "AUDUSD": "AUDUSD=X",
    "USDBRL": "BRL=X",
}
URL = ("https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?period1={p1}&period2={p2}"
       "&interval=1d&events=div%2Csplit&includeAdjustedClose=true")
DESDE = "2000-01-01"
DIR_RESUMEN = Path("results") / "externos"
# Nombre de cliente genérico: la API rechaza el de urllib por defecto.
AGENTE = "Mozilla/5.0 (compatible; backtesting-factory)"


def es_externo(simbolo: str) -> bool:
    return simbolo.upper() in TICKERS


def parsear(respuesta: dict, hoy: dt.date | None = None) -> tuple[pd.DataFrame, int]:
    """JSON de la API → (velas ajustadas indexadas por día a las 00:00 UTC, velas imposibles corregidas).

    Descarta la vela de `hoy` o posterior (puede estar a medio formar), las filas sin apertura o cierre y
    los días repetidos (se queda con la última)."""
    res = (respuesta.get("chart") or {}).get("result") or []
    if not res:
        err = (respuesta.get("chart") or {}).get("error")
        raise ValueError(f"la API no devolvió velas: {err}")
    r = res[0]
    ts = r.get("timestamp") or []
    if not ts:
        raise ValueError("la API devolvió una serie vacía")
    meta = r.get("meta") or {}
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame({k: pd.to_numeric(pd.Series(q.get(k), dtype="object"), errors="coerce")
                       for k in ("open", "high", "low", "close", "volume")})
    adj = ((r["indicators"].get("adjclose") or [{}])[0]).get("adjclose")
    factor = (pd.to_numeric(pd.Series(adj, dtype="object"), errors="coerce") / df["close"]) if adj else 1.0
    if not isinstance(factor, float):
        factor = factor.where(np.isfinite(factor) & (factor > 0), 1.0)
    for k in ("open", "high", "low", "close"):
        df[k] = df[k] * factor
    # El día de cada vela se lee en la hora local de su bolsa, con el cambio de hora de CADA fecha: las
    # divisas de Yahoo marcan la medianoche de Londres (23:00 UTC en verano), y un solo desfase para toda la
    # serie las correría un día hacia atrás la mitad del año.
    hora = pd.to_datetime(pd.Series(ts, dtype="int64"), unit="s", utc=True)
    zona = meta.get("exchangeTimezoneName")
    if zona:
        dia = hora.dt.tz_convert(zona).dt.normalize().dt.tz_localize(None)
    else:
        dia = (hora + pd.to_timedelta(int(meta.get("gmtoffset") or 0), unit="s")).dt.normalize().dt.tz_localize(None)
    df.index = pd.DatetimeIndex(dia).tz_localize("UTC").as_unit("ns")
    df.index.name = "time"
    df["volume"] = df["volume"].fillna(0.0)
    df = df.dropna(subset=["open", "close"])
    df = df[(df["open"] > 0) & (df["close"] > 0)]
    df["high"] = df["high"].fillna(df[["open", "close"]].max(axis=1))
    df["low"] = df["low"].fillna(df[["open", "close"]].min(axis=1))
    df = df[~df.index.duplicated(keep="last")].sort_index()
    hoy = hoy or dt.datetime.now(dt.UTC).date()
    df = df[df.index < pd.Timestamp(hoy, tz="UTC")]
    alto = df[["open", "high", "close"]].max(axis=1)
    bajo = df[["open", "low", "close"]].min(axis=1)
    malas = int(((alto != df["high"]) | (bajo != df["low"]) | (df["low"] <= 0)).sum())
    df["high"], df["low"] = alto, bajo.where(bajo > 0, df[["open", "close"]].min(axis=1))
    return df[["open", "high", "low", "close", "volume"]].astype(float), malas


def _bajar_json(ticker: str, desde: str) -> dict:
    p1 = int(pd.Timestamp(desde, tz="UTC").timestamp())
    p2 = int(time.time())
    req = urllib.request.Request(URL.format(ticker=ticker, p1=p1, p2=p2), headers={"User-Agent": AGENTE})
    ultimo: Exception | None = None
    for intento in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001 — se reintenta y, si sigue, se informa el último error
            ultimo = e
            time.sleep(5 * (intento + 1))
    raise RuntimeError(f"{ticker}: no se pudo bajar de Yahoo ({ultimo})")


def guardar(simbolo: str, df: pd.DataFrame, malas: int, base: Path = DIR_DATOS,
            base_resumen: Path = DIR_RESUMEN) -> Path:
    destino = ruta_local(simbolo, INTERVALO, MERCADO, base)
    destino.parent.mkdir(parents=True, exist_ok=True)
    out = df.copy()
    out.insert(0, "time", out.index.as_unit("ns").asi8 // 1_000_000)
    out.to_csv(destino, index=False)
    base_resumen.mkdir(parents=True, exist_ok=True)
    resumen = {"simbolo": simbolo, "ticker": TICKERS[simbolo], "fuente": FUENTE, "velas": len(df),
               "desde": df.index[0].date().isoformat(), "hasta": df.index[-1].date().isoformat(),
               "velasImposiblesCorregidas": malas,
               "bajado": dt.datetime.now(dt.UTC).isoformat(timespec="seconds")}
    (base_resumen / f"{simbolo}.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1) + "\n",
                                                  encoding="utf-8")
    return destino


def descargar(simbolo: str, desde: str = DESDE, base: Path = DIR_DATOS, base_resumen: Path = DIR_RESUMEN) -> Path:
    """Baja la serie completa (no incremental: el ajuste por dividendos cambia hacia atrás) y la guarda."""
    simbolo = simbolo.upper()
    if simbolo not in TICKERS:
        raise ValueError(f"{simbolo}: no está en bt.externos.TICKERS")
    df, malas = parsear(_bajar_json(TICKERS[simbolo], desde))
    return guardar(simbolo, df, malas, base, base_resumen)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("simbolos", nargs="*", help="por defecto, todos los de TICKERS")
    p.add_argument("--desde", default=DESDE)
    a = p.parse_args(argv)
    for s in a.simbolos or list(TICKERS):
        ruta = descargar(s, a.desde)
        r = json.loads((DIR_RESUMEN / f"{s.upper()}.json").read_text(encoding="utf-8"))
        print(f"{ruta}: {r['velas']} velas, {r['desde']} → {r['hasta']}, "
              f"{r['velasImposiblesCorregidas']} imposibles corregidas", flush=True)


if __name__ == "__main__":
    main()
