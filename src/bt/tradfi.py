"""Perpetuos no cripto (TradFi) de Binance: listas fijas y su ventana de desarrollo propia (#240).

Binance lista desde fines de 2025 perpetuos sobre metales, petróleo, acciones, ETF y divisas. Toda su
historia es posterior al corte del holdout (2025-09-09, `bt.splits`), así que con la regla de siempre no
tienen desarrollo. Felipe decidió el 2027-01-01 (`02-DOCS/decisiones.md`, `reglas-de-medicion.md`
§ Ventana no cripto) que para estos mercados el desarrollo es **toda la historia hasta el 2026-12-31**:
corte fijo `CORTE_NO_CRIPTO`, no relativo a hoy. No hay holdout propio; lo posterior al corte queda para
la prueba hacia adelante. El corte no se corre para sumar datos.

Las listas son a mano: los datos históricos de data.binance.vision no dicen qué perpetuo es TradFi.
"""

from __future__ import annotations

import pandas as pd

CORTE_NO_CRIPTO = pd.Timestamp("2027-01-01", tz="UTC")
# Primer perpetuo TradFi de Binance (oro, dic-2025; PAXG y XAUT son tokens más viejos y ya están en la lista).
# Lo listado desde acá puede ser una acción: el auditor exige que esté clasificado antes de entrar al top.
INICIO_TRADFI = "2025-12-01"

# Metales, energía y divisas (los de `bt.universo.NO_CRIPTO` más los listados después de su revisión).
MATERIAS_Y_DIVISAS = frozenset({
    "XAU", "XAG", "XPT", "XPD", "PAXG", "XAUT", "COPPER", "CL", "BZ", "NATGAS", "USDBRL",
})

# Acciones y ETF que cotizan en bolsas de EE. UU. (NYSE/Nasdaq, ADR incluidos), con velas de 1h en
# data.binance.vision. Clasificadas a mano por ticker el 2027-01-01 (el primer mes con velas va de 2026-01
# a 2026-11). Quedan FUERA a propósito:
# - ETF apalancados o inversos (TQQQ, SQQQ, SOXL, SOXS, TZA, UVXY, TBT, TMF, KORU, NVDL, TSLL, MSTU, AMDL,
#   MUU): repiten a su subyacente con otra escala.
# - ETF y fideicomisos de cripto (IBIT, BITO, ZCSH): su subyacente opera el fin de semana.
# - Pre-IPO (SPCX, OPENAI, ANTHROPIC, CXMT, UNITREE, MOONSHOT, OURA): no hay bolsa que re-ancle el lunes.
# - Bolsas de Asia (HK…, Corea, China): otro horario.
# - Tickers dudosos que pueden ser tokens cripto (O, CAP, ARX, RE, STAR, WEN, CT, CTR…): ante la duda, fuera.
ACCIONES_EEUU = frozenset({
    # Tecnología y semiconductores
    "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "AVGO", "AMD", "INTC", "QCOM", "TXN", "MU",
    "MRVL", "ARM", "TSM", "ASML", "AMAT", "LRCX", "KLAC", "TER", "STM", "SMCI", "DELL", "HPE", "IBM",
    "CSCO", "ORCL", "CRM", "NOW", "ADBE", "SNOW", "DDOG", "MDB", "TEAM", "ZS", "CRWD", "PANW", "NET", "SNPS",
    "PLTR", "APP", "PATH", "GTLB", "AKAM", "ANET", "CIEN", "GLW", "COHR", "LITE", "AAOI", "AXTI", "CRDO",
    "ALAB", "WDC", "SNDK", "FLEX", "NOK", "SONY", "ZM", "ACN", "IONQ", "CRWV", "NBIS", "APLD", "IREN",
    # Consumo, internet y medios
    "NFLX", "DIS", "UBER", "SHOP", "EBAY", "PYPL", "MELI", "BABA", "PDD", "NIO", "RIVN", "CVNA", "NKE", "MCD",
    "KO", "WMT", "COST", "HD", "TTWO", "RDDT", "DKNG", "GME", "AMC", "RUM", "DJT", "GPRO", "HIMS",
    # Finanzas
    "JPM", "BAC", "GS", "BX", "V", "IBKR", "SOFI", "HOOD", "COIN", "MSTR", "CRCL", "MARA", "HUT", "BMNR",
    "FRHC", "BRKB",
    # Salud
    "LLY", "NVO", "JNJ", "PFE", "MRK", "ABBV", "AMGN", "UNH", "MRNA", "VKTX", "TEM", "TWST",
    # Energía, industria y materiales
    "XOM", "OXY", "EQT", "CEG", "VST", "GEV", "ETN", "VRT", "CAT", "BE", "FLNC", "OKLO", "SMR", "CCJ", "MP",
    "RKLB", "ASTS", "RDW", "ONDS",
    # ETF sin apalancamiento
    "SPY", "QQQ", "IWM", "SMH", "SOXX", "IGV", "XLE", "XBI", "GDX", "URNM", "SLX",
    "EWJ", "EWT", "EWY", "EWZ", "EWZS", "EIDO",
})

# El resto de los perpetuos no cripto: tampoco son cripto, pero no entran en las listas de arriba (ver el
# comentario de `ACCIONES_EEUU`). Sólo nombres seguros; los tickers dudosos los frena el chequeo del auditor
# cuando entran al top (`bt.auditoria.chequear_universo_tradfi`).
APALANCADOS = frozenset({  # ETF apalancados o inversos
    "TQQQ", "SQQQ", "SOXL", "SOXS", "TZA", "UVXY", "TBT", "TMF", "KORU", "NVDL", "TSLL", "MSTU", "AMDL", "MUU",
    "SNXX", "CSOPSAMSUNG2L", "CSOPSKHYNIX2L",
    "INTW", "MVLL",  # GraniteShares 2x INTC y 2x MRVL (DefiLlama RWA perps; entraban al top de 2026-12)
})
ETF_CRIPTO = frozenset({"IBIT", "BITO", "ZCSH"})  # ETF y fideicomisos sobre cripto: cotizan en bolsa
PRE_IPO = frozenset({"SPCX", "OPENAI", "ANTHROPIC", "CXMT", "UNITREE", "MOONSHOT", "OURA", "MINIMAX", "ZHIPU"})
ASIA = frozenset({  # bolsas de Hong Kong, China y Corea
    "HK0700", "HK1810", "HK0625", "HK0992", "HK1888", "TENCENT", "XIAOMI", "POPMART", "BYD", "KUAISHOU",
    "MEITUAN", "ZHONGJI", "GIGADEV", "SAMSUNG", "SAMSUNGEM", "SKHYNIX", "SKHY", "HANMI", "HYUNDAI",
    "KODEX200", "LGELECTRONICS", "NAVER",
})
# DRAM: índice TradFi; STRC: preferente de Strategy; WEN: Wendy's (el WEN de Solana nunca tuvo perpetuo
# en Binance: este se listó en 2026 con las acciones).
OTROS_NO_CRIPTO = APALANCADOS | ETF_CRIPTO | PRE_IPO | ASIA | frozenset({"DRAM", "STRC", "WEN"})

# Perpetuos listados desde `INICIO_TRADFI` que sí son cripto, revisados uno por uno (anuncio de listado de
# Binance o prensa cripto) el 2027-01-01. Junto con `SIMBOLOS_NO_CRIPTO` forman lo ya clasificado: lo
# listado desde `INICIO_TRADFI` que entra al top sin estar en ninguna de las dos lo frena el auditor.
CRIPTO_REVISADOS = frozenset({
    "POWER", "CYS", "US", "RAVE", "GUA", "BREV", "SKR", "FIGHT", "OPN", "BSB", "BTW",
})

# La única lista de perpetuos no cripto: `bt.universo` la excluye del universo cripto.
SIMBOLOS_NO_CRIPTO = MATERIAS_Y_DIVISAS | ACCIONES_EEUU | OTROS_NO_CRIPTO


def base(simbolo: str) -> str:
    """`AAPLUSDT` → `AAPL` (los perpetuos TradFi cotizan en USDT)."""
    s = simbolo.upper()
    return s[: -len("USDT")] if s.endswith("USDT") else s


def es_no_cripto(simbolo: str) -> bool:
    return base(simbolo) in SIMBOLOS_NO_CRIPTO


def sin_clasificar(tabla: dict[str, list[str]], listados: dict[str, str]) -> dict[str, list[str]]:
    """{símbolo: meses} de los que entran a la tabla del universo, se listaron desde `INICIO_TRADFI` y no
    están clasificados (ni no cripto ni cripto revisado). Un símbolo sin fecha de listado cuenta como nuevo."""
    out: dict[str, list[str]] = {}
    for mes, lista in sorted(tabla.items()):
        for s in lista:
            b = base(s)
            if b in SIMBOLOS_NO_CRIPTO or b in CRIPTO_REVISADOS:
                continue
            if listados.get(s, INICIO_TRADFI) >= INICIO_TRADFI:
                out.setdefault(s, []).append(mes)
    return out

