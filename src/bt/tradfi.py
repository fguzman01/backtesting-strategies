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

# El resto de lo que `bt.universo.NO_CRIPTO` marca como no cripto (no entra en las listas de arriba).
OTROS_NO_CRIPTO = frozenset({
    "SAMSUNG", "SKHYNIX", "SKHY", "SOXL", "SOXS", "KORU", "SPCX", "DRAM", "SNXX",
})

SIMBOLOS_NO_CRIPTO = MATERIAS_Y_DIVISAS | ACCIONES_EEUU | OTROS_NO_CRIPTO


def base(simbolo: str) -> str:
    """`AAPLUSDT` → `AAPL` (los perpetuos TradFi cotizan en USDT)."""
    s = simbolo.upper()
    return s[: -len("USDT")] if s.endswith("USDT") else s


def es_no_cripto(simbolo: str) -> bool:
    return base(simbolo) in SIMBOLOS_NO_CRIPTO
