"""Universo sin sesgo de supervivencia: los futuros USDT más operados de CADA mes, incluidos los que
después Binance retiró.

Medir sólo en los tokens que siguen vivos hoy infla cualquier estrategia que compre: los que
murieron (LUNA, FTT, SRM...) no aparecen. data.binance.vision conserva su historia, así que se puede
reconstruir el universo como era en cada fecha.

Regla (fija, sin mirar resultados): para el mes M, los `TOP_MAX` perpetuos USDT con más volumen en
dólares en el mes M-1, entre los que tienen al menos `MESES_MINIMOS` meses completos de historia
(para que los indicadores estén calientes) y no son monedas estables. Sólo usa datos anteriores a M:
no hay look-ahead. Una spec elige `top` ≤ `TOP_MAX`.

    python -m bt.universo --construir     # baja volúmenes mensuales (incremental) y escribe la tabla
    python -m bt.universo --listados      # fecha de listado (primera vela diaria) de cada perpetuo

La tabla se versiona en `results/universo/futures-usdt.json`: misma tabla, mismo universo
(determinismo). La actualiza cada mes el workflow `adelante`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import re
import sys
import time
import urllib.parse
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bt.data import _get

S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
DESCARGA = S3  # el mismo contenido que data.binance.vision; responde también donde ese dominio no llega
PREFIJO = "data/futures/um/monthly/klines/"
DIR_VOL = Path("data") / "universo" / "volumen"
TABLA = Path("results") / "universo" / "futures-usdt.json"
LISTADOS = Path("results") / "universo" / "listados.json"
TOP_MAX = 50
MESES_MINIMOS = 3
PRIMER_MES = "2019-12"  # los perpetuos USDT empiezan en sep-2019
# Monedas estables y pares que no son un activo con riesgo propio.
ESTABLES = {"USDC", "BUSD", "TUSD", "FDUSD", "USDP", "DAI", "EUR", "GBP", "AEUR", "USDE", "PYUSD", "UST", "USTC"}


# Perpetuos de activos tradicionales (acciones, ETF, materias primas, oro tokenizado) que Binance lista
# desde 2025: cotizan con horario de mercado y otra dinámica. El universo por defecto es CRIPTO; una
# pregunta sobre estos va con lista fija. Lista a mano (no hay un campo en los datos históricos que lo
# diga): revisarla cuando aparezcan nuevos en el top. Revisados el 2026-11-20 (fuentes):
# SPCX = SpaceX, pre-IPO y luego perpetuo TradFi sobre Nasdaq (crypto.news, 2026-05/06);
# SNXX = ETF 2x sobre SNDK de Tradr (crypto.news, lanzamiento de perpetuos de acciones);
# DRAM = índice TradFi del ETF de memoria de Roundhill (DefiLlama RWA perps «binance:dramusdt»,
# Coinalyze); es la evidencia menos directa, pero igual no es cripto.
NO_CRIPTO = {
    "XAU", "XAG", "PAXG", "XAUT", "CL", "BZ",                              # metales y petróleo
    "NVDA", "TSLA", "GOOGL", "INTC", "MRVL", "MSTR", "MU", "CRCL", "SNDK",  # acciones EE. UU.
    "SAMSUNG", "SKHYNIX", "SKHY",                                           # acciones Corea
    "QQQ", "SOXL", "SOXS", "EWY", "KORU",                                   # ETF
    "SPCX", "DRAM", "SNXX",                                                 # SpaceX, ETF memoria, ETF 2x SNDK
}


def es_candidato(simbolo: str) -> bool:
    if not simbolo.endswith("USDT") or "_" in simbolo:  # los trimestrales llevan fecha: BTCUSDT_230331
        return False
    base = simbolo[: -len("USDT")]
    return bool(base) and base not in ESTABLES and base not in NO_CRIPTO


def _listar(prefijo: str) -> tuple[list[str], list[str]]:
    """(subcarpetas, archivos) de un prefijo del bucket, con paginación."""
    carpetas, archivos, marca = [], [], ""
    while True:
        url = f"{S3}?prefix={urllib.parse.quote(prefijo)}&delimiter=/&marker={urllib.parse.quote(marca)}"
        blob = None
        for intento in range(4):  # el bucket a veces corta con muchas peticiones en paralelo
            blob = _get(url)
            if blob is not None:
                break
            time.sleep(2 ** intento)
        if blob is None:
            raise RuntimeError(f"no se pudo listar {prefijo}")
        texto = blob.decode()
        carpetas += re.findall(r"<Prefix>([^<]+/)</Prefix>", texto)[1 if prefijo else 0:]
        archivos += re.findall(r"<Key>([^<]+)</Key>", texto)
        if "<IsTruncated>true</IsTruncated>" not in texto:
            return [c for c in carpetas if c != prefijo], archivos
        marca = (re.findall(r"<NextMarker>([^<]+)</NextMarker>", texto) or [(carpetas or archivos)[-1]])[-1]


def listar_simbolos() -> list[str]:
    carpetas, _ = _listar(PREFIJO)
    return sorted(c[len(PREFIJO):].strip("/") for c in carpetas if es_candidato(c[len(PREFIJO):].strip("/")))


def _volumen_zip(blob: bytes) -> float | None:
    """Suma del volumen en la moneda cotizada (USDT, columna 7) de las velas diarias del mes."""
    total, filas = 0.0, 0
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for nombre in z.namelist():
            for linea in z.read(nombre).decode().splitlines():
                campos = linea.split(",")
                if campos and campos[0].strip().isdigit() and len(campos) > 7:
                    total += float(campos[7])
                    filas += 1
    return total if filas else None


def volumen_mensual(simbolo: str, hoy: dt.date | None = None, base: Path = DIR_VOL) -> dict[str, float]:
    """{AAAA-MM: volumen en USDT} de un símbolo, incremental: sólo baja los meses que faltan."""
    hoy = hoy or dt.date.today()
    ruta = base / f"{simbolo}.json"
    actual: dict[str, float] = json.loads(ruta.read_text()) if ruta.exists() else {}
    _, archivos = _listar(f"{PREFIJO}{simbolo}/1d/")  # las velas 1mo dejaron de publicarse en 2024
    mes_actual = f"{hoy.year:04d}-{hoy.month:02d}"
    for clave in archivos:
        m = re.search(r"-1d-(\d{4}-\d{2})\.zip$", clave)
        if not m or m.group(1) in actual or m.group(1) >= mes_actual:
            continue
        blob = _get(f"{DESCARGA}/{clave}") or _get(f"{DESCARGA}/{clave}")
        v = _volumen_zip(blob) if blob else None
        if v is not None:
            actual[m.group(1)] = v
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(dict(sorted(actual.items()))))
    return actual


def _primera_vela(blob: bytes) -> str | None:
    """Fecha (AAAA-MM-DD, UTC) de la primera vela diaria de un zip mensual."""
    primera = None
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for nombre in z.namelist():
            for linea in z.read(nombre).decode().splitlines():
                campo = linea.split(",")[0].strip()
                if campo.isdigit():
                    t = int(campo)
                    primera = t if primera is None else min(primera, t)
    if primera is None:
        return None
    if primera > 10**14:  # microsegundos (spot desde 2025); futuros publican milisegundos
        primera //= 1000
    return dt.datetime.fromtimestamp(primera / 1000, dt.UTC).strftime("%Y-%m-%d")


def fecha_listado(simbolo: str) -> str | None:
    """Primera vela diaria publicada de un símbolo (el primer zip mensual `1d`)."""
    _, archivos = _listar(f"{PREFIJO}{simbolo}/1d/")
    meses = sorted(
        (m.group(1), k) for k in archivos if (m := re.search(r"-1d-(\d{4}-\d{2})\.zip$", k))
    )
    for _, clave in meses:
        blob = None
        for intento in range(4):
            blob = _get(f"{DESCARGA}/{clave}")
            if blob is not None:
                break
            time.sleep(2 ** intento)
        if blob is None:  # falló la bajada: no saltar a un mes posterior (la fecha quedaría corrida)
            return None
        fecha = _primera_vela(blob)
        if fecha:  # un zip vacío sí se saltea
            return fecha
    return None


def fechas_listado(
    simbolos: list[str] | None = None, existentes: dict[str, str] | None = None, hilos: int = 16
) -> dict[str, str]:
    """{símbolo: fecha de listado} de todos los perpetuos USDT candidatos (vivos y retirados).

    Es una tabla aparte del universo dinámico: no exige historia mínima. Incremental: la primera vela de
    un símbolo ya conocido no cambia, así que no se vuelve a bajar. Si un par se relistó con historia
    partida se toma la primera vela publicada. Salida ordenada (determinista). Los símbolos cuyo primer mes falla
    en la bajada quedan fuera y se reintentan en la próxima corrida. Los listados del mes en curso aún
    no tienen zip mensual y entran el mes siguiente."""
    simbolos = listar_simbolos() if simbolos is None else [s for s in simbolos if es_candidato(s)]
    out = dict(existentes or {})
    faltan = [s for s in simbolos if s not in out]
    with ThreadPoolExecutor(hilos) as ex:
        for s, f in zip(faltan, ex.map(fecha_listado, faltan), strict=True):
            if f:
                out[s] = f
    return dict(sorted(out.items()))


def cargar_listados(ruta: Path = LISTADOS) -> dict[str, str]:
    """{símbolo: fecha de listado (primera vela diaria)} de `results/universo/listados.json`."""
    if not ruta.exists():
        raise FileNotFoundError(
            f"falta {ruta}; generalo con `python -m bt.universo --listados` (o el workflow listados.yml)"
        )
    return json.loads(ruta.read_text(encoding="utf-8"))


def construir_listados(ruta: Path = LISTADOS) -> Path:
    existentes = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    tabla = fechas_listado(existentes=existentes)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(tabla, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    return ruta


def _mes(s: str, delta: int) -> str:
    y, m = int(s[:4]), int(s[5:7]) + delta
    y, m = y + (m - 1) // 12, (m - 1) % 12 + 1
    return f"{y:04d}-{m:02d}"


def armar_tabla(volumenes: dict[str, dict[str, float]], hasta: str, top: int = TOP_MAX) -> dict[str, list[str]]:
    """{mes M: los `top` con más volumen en M-1 y al menos MESES_MINIMOS meses de historia}. Puro."""
    tabla, m = {}, PRIMER_MES
    while m <= hasta:
        previo = _mes(m, -1)
        historia = [_mes(m, -k) for k in range(1, MESES_MINIMOS + 1)]
        candidatos = [(v[previo], s) for s, v in volumenes.items() if all(h in v for h in historia)]
        candidatos.sort(key=lambda x: (-x[0], x[1]))
        if candidatos:
            tabla[m] = [s for _, s in candidatos[:top]]
        m = _mes(m, 1)
    return tabla


def construir(hoy: dt.date | None = None, hilos: int = 16) -> Path:
    hoy = hoy or dt.date.today()
    simbolos = listar_simbolos()
    with ThreadPoolExecutor(hilos) as ex:
        volumenes = dict(zip(simbolos, ex.map(lambda s: volumen_mensual(s, hoy), simbolos), strict=True))
    tabla = armar_tabla(volumenes, f"{hoy.year:04d}-{hoy.month:02d}")
    TABLA.parent.mkdir(parents=True, exist_ok=True)
    TABLA.write_text(json.dumps({
        "regla": f"top {TOP_MAX} perpetuos USDT de cripto por volumen en USDT del mes anterior; ≥ {MESES_MINIMOS} "
                 "meses de historia; sin monedas estables, trimestrales ni activos tradicionales. Incluye los "
                 "retirados después.",
        "excluidosNoCripto": sorted(NO_CRIPTO),
        "simbolosConsiderados": len(simbolos),
        "meses": tabla,
    }, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    return TABLA


def cargar_tabla(ruta: Path = TABLA) -> dict[str, list[str]]:
    if not ruta.exists():
        raise FileNotFoundError(f"{ruta}: falta la tabla del universo; correr `python -m bt.universo --construir`")
    return json.loads(ruta.read_text(encoding="utf-8"))["meses"]


def miembros(top: int, tabla: dict[str, list[str]], desde: str | None = None) -> dict[str, set[str]]:
    """{símbolo: meses en que estuvo entre los `top`} (desde el mes `desde`, AAAA-MM, si se da)."""
    out: dict[str, set[str]] = {}
    for mes, lista in tabla.items():
        if desde and mes < desde:
            continue
        for s in lista[:top]:
            out.setdefault(s, set()).add(mes)
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--construir", action="store_true")
    p.add_argument("--listados", action="store_true", help="escribe results/universo/listados.json")
    a = p.parse_args(argv)
    if a.listados:
        ruta = construir_listados()
        print(f"{ruta}: {len(json.loads(ruta.read_text(encoding='utf-8')))} perpetuos con fecha de listado")
    if a.construir:
        ruta = construir()
        meses = cargar_tabla(ruta)
        ultimo = max(meses)
        print(f"{ruta}: {len(meses)} meses; {ultimo}: {', '.join(meses[ultimo][:10])}...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
