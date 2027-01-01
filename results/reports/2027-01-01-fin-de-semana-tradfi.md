# 2027-01-01-fin-de-semana-tradfi — RECHAZADA

- **Estrategia:** `fin_de_semana_tradfi` {"atr_n": 120, "stop_atr": 4.0}
- **Universo:** futures · 1h · AAOIUSDT, AAPLUSDT, ABBVUSDT, ACNUSDT, ADBEUSDT, AKAMUSDT, ALABUSDT, AMATUSDT, AMCUSDT, AMDUSDT, AMGNUSDT, AMZNUSDT, ANETUSDT, APLDUSDT, APPUSDT, ARMUSDT, ASMLUSDT, ASTSUSDT, AVGOUSDT, AXTIUSDT, BABAUSDT, BACUSDT, BEUSDT, BMNRUSDT, BRKBUSDT, BXUSDT, CATUSDT, CCJUSDT, CEGUSDT, CIENUSDT, COHRUSDT, COINUSDT, COSTUSDT, CRCLUSDT, CRDOUSDT, CRMUSDT, CRWDUSDT, CRWVUSDT, CSCOUSDT, CVNAUSDT, DDOGUSDT, DELLUSDT, DISUSDT, DJTUSDT, DKNGUSDT, EBAYUSDT, EIDOUSDT, EQTUSDT, ETNUSDT, EWJUSDT, EWTUSDT, EWYUSDT, EWZUSDT, EWZSUSDT, FLEXUSDT, FLNCUSDT, FRHCUSDT, GDXUSDT, GEVUSDT, GLWUSDT, GMEUSDT, GOOGLUSDT, GPROUSDT, GSUSDT, GTLBUSDT, HDUSDT, HIMSUSDT, HOODUSDT, HPEUSDT, HUTUSDT, IBKRUSDT, IBMUSDT, IGVUSDT, INTCUSDT, IONQUSDT, IRENUSDT, IWMUSDT, JNJUSDT, JPMUSDT, KLACUSDT, KOUSDT, LITEUSDT, LLYUSDT, LRCXUSDT, MARAUSDT, MCDUSDT, MDBUSDT, MELIUSDT, METAUSDT, MPUSDT, MRKUSDT, MRNAUSDT, MRVLUSDT, MSFTUSDT, MSTRUSDT, MUUSDT, NBISUSDT, NETUSDT, NFLXUSDT, NIOUSDT, NKEUSDT, NOKUSDT, NOWUSDT, NVDAUSDT, NVOUSDT, OKLOUSDT, ONDSUSDT, ORCLUSDT, OXYUSDT, PANWUSDT, PATHUSDT, PDDUSDT, PFEUSDT, PLTRUSDT, PYPLUSDT, QCOMUSDT, QQQUSDT, RDDTUSDT, RDWUSDT, RIVNUSDT, RKLBUSDT, RUMUSDT, SHOPUSDT, SLXUSDT, SMCIUSDT, SMHUSDT, SMRUSDT, SNDKUSDT, SNOWUSDT, SNPSUSDT, SOFIUSDT, SONYUSDT, SOXXUSDT, SPYUSDT, STMUSDT, TEAMUSDT, TEMUSDT, TERUSDT, TSLAUSDT, TSMUSDT, TTWOUSDT, TWSTUSDT, TXNUSDT, UBERUSDT, UNHUSDT, URNMUSDT, VUSDT, VKTXUSDT, VRTUSDT, VSTUSDT, WDCUSDT, WMTUSDT, XBIUSDT, XLEUSDT, XOMUSDT, ZMUSDT, ZSUSDT
- **Evaluada:** 2027-01-01T17:18:01+00:00 · commit `1d4e777`

## Hipótesis

Con NYSE cerrada el índice de estos perpetuos queda congelado en el cierre del viernes y el precio del fin de semana lo pone sólo el libro de Binance, con poca liquidez y sin el mercado real. Si ese movimiento es más ruido que información, la apertura del lunes re-ancla el precio y lo corrige: pierde quien persiguió el movimiento del fin de semana. Es propio de Binance (en cripto no hay subyacente que cierre). La idea se escribió como medición de un coeficiente con el signo abierto. Acá va traducida a R con la dirección de la reversión (la que deduce el mecanismo de ideas.md) y se lee de forma BILATERAL, como pide la idea (una sola prueba de dos colas, no dos pruebas): (a) si pasa el criterio, el lunes revierte; (b) si el avgR BRUTO (antes de comisión) queda con su IC95 agrupado entero bajo cero (el IC agrupado del neto corrido en la comisión media, avgR − avgRNeto del reporte), el lunes CONTINÚA el movimiento del fin de semana, y eso habilita escribir la spec operable en ese sentido (2.ª prueba de la familia, con la misma regla y el signo invertido, nada afinado, que se juzga sólo con datos desde 2027-01-01 para no usar dos veces esta ventana); (c) si no, no hay efecto medible con estos datos. Regla fija antes de correr, sin barrido: rFS = cierre de la vela que cierra a las 09:00 ET del lunes / cierre de la que cierra a las 16:00 ET del viernes − 1; entrada en la apertura de las 09:00 ET del lunes con dirección −signo(rFS) (media hora antes que las 09:30 de la idea: con velas de 1h es lo más cerca sin mirar el futuro); salida por regla en la apertura de las 16:00 ET. Horario America/New_York con cambio de hora. No opera con feriado de NYSE el viernes o el lunes (lista fija en la estrategia) ni si falta la vela del viernes. Stop 4 ATR(120) de 1h sólo como protección de cola. Costo: 0.05% por lado (Binance cobra 0.04% taker en TradFi). El ATR(120) de 1h incluye ~48 velas casi planas del fin de semana, así que la distancia del stop va de ~1% (SPY, QQQ, KO, JNJ) a ~5% (acciones volátiles): la comisión ida y vuelta queda entre ~0.02R y ~0.1R, y el edge bruto tiene que superarla; en los ETF amplios el stop puede actuar más que como cola. La prueba de estabilidad sólo mueve atr_n y stop_atr (las horas son la definición de la pregunta): informa sobre el stop, no sobre el mecanismo. Universo: lista fija de 157 acciones y ETF de EE. UU. de bt.tradfi.ACCIONES_EEUU (clasificada a mano el 2027-01-01; sin apalancados, cripto ni pre-IPO); no es una lista de supervivientes de cripto: la pregunta es sobre estos mercados. Sin cupo (max_por_direccion) a propósito: es una medición y el cupo elegiría acciones al azar dentro de un mismo fin de semana; las operaciones de un mismo fin de semana están muy correlacionadas y el n efectivo son las semanas (~40–50), por eso decide el EE agrupado (el mayor entre ingenuo, por día y por semana). Ventana no cripto (reglas-de-medicion.md § Ventana no cripto): desarrollo = toda la historia hasta 2026-12-31, sin holdout propio; lo que pase el cribado se confirma hacia adelante. Riesgo central: evidencia C, pocas semanas; n_minimo cuenta operaciones pero el n efectivo son las semanas, y algunos símbolos sólo tienen velas desde 2026-10/11, así que las primeras semanas las pesan pocos activos.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 300 | 3187 | ✅ |
| avgR neto > 0 y ±2 EE (EE agrupado) fuera del cero | -0.065 [-0.194, +0.064] | ❌ |
| ajustado por 1 prueba(s) de la familia: avgR − 1.96 EE (EE agrupado) > 0 | -0.065 − 1.96×0.065 = -0.192 | ❌ |
| concluyente (muestra, modelos, tramos) | sí | ✅ |
| tramos positivos ≥ 3 | 2/4 | ❌ |
| supera el percentil 95 del control nulo | -0.065 vs p95 -0.026 | ❌ |
| alcance: duración mediana ≤ 14 días | 0.3 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE (EE agrupado) fuera del cero» (-0.065 [-0.194, +0.064]); desarrollo: falla «ajustado por 1 prueba(s) de la familia: avgR − 1.96 EE (EE agrupado) > 0» (-0.065 − 1.96×0.065 = -0.192); desarrollo: falla «tramos positivos ≥ 3» (2/4); desarrollo: falla «supera el percentil 95 del control nulo» (-0.065 vs p95 -0.026)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `base-perpetuo-indice`:** 1 (esta incluida)
- **Holdout contaminado:** no
- **Pre-registro:** commit `1d4e777` del 2027-01-01T14:14:28-03:00
- **Cupo de cartera:** sin cupo
- **Peor caída (desarrollo):** -296.75 R

## Desarrollo

Ventana 2026-01-28 → 2026-12-31 · n=3187 · avgR neto -0.065 [-0.099, -0.032] · EE ingenuo 0.017 / agrupado 0.065 [-0.194, +0.064] · bruto -0.020 · acierto 44% · duración mediana 0.3 días

Control nulo: media -0.045, p95 -0.026

**Robustez** (informativa, no decide): costos ×1.5 → -0.088 [-0.121, -0.054] · sin las 31 mejores → -0.098 [-0.130, -0.066]

| Tramo | n | avgR neto |
|---|---|---|
| 2026-02-02 → 2026-08-03 | 797 | +0.027 |
| 2026-08-03 → 2026-10-05 | 797 | -0.187 |
| 2026-10-05 → 2026-11-09 | 797 | +0.082 |
| 2026-11-09 → 2026-12-21 | 796 | -0.183 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| AAOIUSDT | 24 | -0.060 | [-0.491, +0.371] |
| AAPLUSDT | 32 | -0.267 | [-0.565, +0.031] |
| ABBVUSDT | 7 | -0.109 | [-0.717, +0.500] |
| ACNUSDT | 11 | +0.418 | [-0.115, +0.950] |
| ADBEUSDT | 23 | -0.183 | [-0.564, +0.198] |
| AKAMUSDT | 10 | +0.256 | [-0.556, +1.067] |
| ALABUSDT | 23 | -0.209 | [-0.642, +0.225] |
| AMATUSDT | 24 | +0.097 | [-0.268, +0.462] |
| AMCUSDT | 11 | -0.646 | [-0.989, -0.303] |
| AMDUSDT | 28 | -0.076 | [-0.453, +0.302] |
| AMGNUSDT | 6 | +0.180 | [-0.650, +1.010] |
| AMZNUSDT | 38 | -0.401 | [-0.666, -0.136] |
| ANETUSDT | 12 | -0.348 | [-0.834, +0.138] |
| APLDUSDT | 12 | +0.186 | [-0.486, +0.858] |
| APPUSDT | 21 | +0.037 | [-0.372, +0.446] |
| ARMUSDT | 26 | -0.208 | [-0.551, +0.135] |
| ASMLUSDT | 23 | +0.296 | [-0.115, +0.707] |
| ASTSUSDT | 25 | -0.145 | [-0.540, +0.250] |
| AVGOUSDT | 30 | -0.122 | [-0.364, +0.119] |
| AXTIUSDT | 24 | -0.477 | [-0.865, -0.088] |
| BABAUSDT | 30 | -0.150 | [-0.394, +0.093] |
| BACUSDT | 8 | -0.080 | [-0.804, +0.644] |
| BEUSDT | 26 | -0.184 | [-0.484, +0.116] |
| BMNRUSDT | 23 | -0.135 | [-0.446, +0.176] |
| BRKBUSDT | 26 | -0.015 | [-0.442, +0.411] |
| BXUSDT | 23 | -0.259 | [-0.633, +0.115] |
| CATUSDT | 22 | -0.080 | [-0.441, +0.281] |
| CCJUSDT | 4 | +0.305 | [-0.128, +0.738] |
| CEGUSDT | 8 | -0.055 | [-0.616, +0.505] |
| CIENUSDT | 23 | -0.015 | [-0.462, +0.433] |
| COHRUSDT | 26 | +0.028 | [-0.413, +0.469] |
| COINUSDT | 38 | +0.171 | [-0.169, +0.510] |
| COSTUSDT | 24 | -0.248 | [-0.582, +0.087] |
| CRCLUSDT | 37 | +0.102 | [-0.303, +0.507] |
| CRDOUSDT | 24 | -0.236 | [-0.609, +0.137] |
| CRMUSDT | 25 | +0.245 | [-0.095, +0.585] |
| CRWDUSDT | 24 | +0.179 | [-0.332, +0.690] |
| CRWVUSDT | 26 | +0.296 | [-0.156, +0.749] |
| CSCOUSDT | 26 | +0.033 | [-0.309, +0.375] |
| CVNAUSDT | 11 | +0.015 | [-0.588, +0.618] |
| DDOGUSDT | 14 | +0.071 | [-0.670, +0.813] |
| DELLUSDT | 25 | +0.068 | [-0.303, +0.438] |
| DISUSDT | 26 | -0.365 | [-0.687, -0.044] |
| DJTUSDT | 15 | +0.439 | [-0.304, +1.183] |
| DKNGUSDT | 23 | +0.030 | [-0.390, +0.450] |
| EBAYUSDT | 24 | -0.178 | [-0.578, +0.222] |
| EIDOUSDT | 6 | -0.190 | [-0.588, +0.208] |
| EQTUSDT | 7 | +0.145 | [-0.456, +0.747] |
| ETNUSDT | 4 | -0.104 | [-0.448, +0.241] |
| EWJUSDT | 33 | -0.021 | [-0.172, +0.130] |
| EWTUSDT | 25 | -0.196 | [-0.430, +0.038] |
| EWYUSDT | 34 | -0.016 | [-0.276, +0.243] |
| EWZUSDT | 24 | +0.049 | [-0.177, +0.275] |
| EWZSUSDT | 6 | -0.376 | [-0.645, -0.106] |
| FLEXUSDT | 22 | -0.114 | [-0.499, +0.272] |
| FLNCUSDT | 24 | +0.103 | [-0.296, +0.502] |
| FRHCUSDT | 4 | +0.400 | [-0.754, +1.555] |
| GDXUSDT | 16 | -0.187 | [-0.458, +0.083] |
| GEVUSDT | 21 | -0.210 | [-0.528, +0.109] |
| GLWUSDT | 23 | -0.305 | [-0.622, +0.012] |
| GMEUSDT | 23 | +0.259 | [-0.173, +0.691] |
| GOOGLUSDT | 32 | -0.282 | [-0.569, +0.005] |
| GPROUSDT | 14 | +0.012 | [-0.462, +0.486] |
| GSUSDT | 19 | -0.144 | [-0.514, +0.227] |
| GTLBUSDT | 14 | -0.106 | [-0.644, +0.433] |
| HDUSDT | 26 | +0.058 | [-0.309, +0.425] |
| HIMSUSDT | 22 | +0.115 | [-0.436, +0.665] |
| HOODUSDT | 39 | +0.180 | [-0.120, +0.479] |
| HPEUSDT | 24 | -0.039 | [-0.409, +0.332] |
| HUTUSDT | 12 | +0.290 | [-0.258, +0.838] |
| IBKRUSDT | 8 | -0.410 | [-1.073, +0.253] |
| IBMUSDT | 25 | -0.195 | [-0.535, +0.144] |
| IGVUSDT | 4 | +0.147 | [-0.746, +1.039] |
| INTCUSDT | 39 | -0.061 | [-0.379, +0.258] |
| IONQUSDT | 14 | +0.173 | [-0.391, +0.736] |
| IRENUSDT | 25 | +0.256 | [-0.127, +0.638] |
| IWMUSDT | 24 | -0.236 | [-0.496, +0.024] |
| JNJUSDT | 3 | +0.572 | [-0.283, +1.427] |
| JPMUSDT | 26 | -0.092 | [-0.455, +0.271] |
| KLACUSDT | 23 | +0.150 | [-0.225, +0.525] |
| KOUSDT | 16 | -0.188 | [-0.620, +0.243] |
| LITEUSDT | 26 | -0.079 | [-0.516, +0.358] |
| LLYUSDT | 25 | -0.103 | [-0.435, +0.229] |
| LRCXUSDT | 23 | -0.004 | [-0.391, +0.383] |
| MARAUSDT | 14 | +0.116 | [-0.447, +0.678] |
| MCDUSDT | 10 | -0.154 | [-0.726, +0.417] |
| MDBUSDT | 14 | -0.367 | [-0.935, +0.202] |
| MELIUSDT | 6 | -0.230 | [-0.990, +0.531] |
| METAUSDT | 32 | -0.255 | [-0.644, +0.134] |
| MPUSDT | 11 | -0.102 | [-0.794, +0.590] |
| MRKUSDT | 14 | +0.197 | [-0.395, +0.789] |
| MRNAUSDT | 15 | +0.250 | [-0.275, +0.774] |
| MRVLUSDT | 26 | -0.345 | [-0.665, -0.024] |
| MSFTUSDT | 30 | -0.161 | [-0.537, +0.216] |
| MSTRUSDT | 38 | -0.030 | [-0.303, +0.244] |
| MUUSDT | 32 | -0.191 | [-0.507, +0.124] |
| NBISUSDT | 26 | +0.134 | [-0.241, +0.508] |
| NETUSDT | 16 | -0.092 | [-0.632, +0.449] |
| NFLXUSDT | 24 | +0.091 | [-0.426, +0.608] |
| NIOUSDT | 3 | -0.257 | [-1.078, +0.563] |
| NKEUSDT | 11 | -0.130 | [-0.672, +0.413] |
| NOKUSDT | 25 | -0.176 | [-0.500, +0.148] |
| NOWUSDT | 25 | -0.218 | [-0.626, +0.190] |
| NVDAUSDT | 32 | +0.039 | [-0.378, +0.455] |
| NVOUSDT | 24 | -0.009 | [-0.267, +0.249] |
| OKLOUSDT | 11 | +0.532 | [-0.287, +1.351] |
| ONDSUSDT | 25 | +0.295 | [-0.172, +0.762] |
| ORCLUSDT | 26 | -0.398 | [-0.671, -0.124] |
| OXYUSDT | 6 | +0.373 | [-0.367, +1.114] |
| PANWUSDT | 20 | +0.275 | [-0.292, +0.841] |
| PATHUSDT | 11 | +0.363 | [-0.170, +0.896] |
| PDDUSDT | 14 | -0.253 | [-0.745, +0.240] |
| PFEUSDT | 6 | +0.121 | [-0.433, +0.675] |
| PLTRUSDT | 38 | -0.163 | [-0.459, +0.133] |
| PYPLUSDT | 19 | -0.037 | [-0.541, +0.467] |
| QCOMUSDT | 28 | +0.048 | [-0.271, +0.367] |
| QQQUSDT | 32 | -0.033 | [-0.336, +0.270] |
| RDDTUSDT | 17 | -0.441 | [-0.777, -0.105] |
| RDWUSDT | 9 | +0.032 | [-0.843, +0.906] |
| RIVNUSDT | 24 | -0.169 | [-0.525, +0.188] |
| RKLBUSDT | 26 | -0.204 | [-0.578, +0.171] |
| RUMUSDT | 11 | +0.231 | [-0.645, +1.107] |
| SHOPUSDT | 16 | -0.558 | [-0.866, -0.250] |
| SLXUSDT | 25 | -0.030 | [-0.151, +0.091] |
| SMCIUSDT | 23 | -0.002 | [-0.417, +0.414] |
| SMHUSDT | 19 | -0.287 | [-0.654, +0.080] |
| SMRUSDT | 6 | -0.639 | [-1.403, +0.125] |
| SNDKUSDT | 32 | +0.007 | [-0.319, +0.333] |
| SNOWUSDT | 21 | +0.044 | [-0.344, +0.432] |
| SNPSUSDT | 9 | -0.218 | [-0.917, +0.481] |
| SOFIUSDT | 20 | -0.069 | [-0.529, +0.392] |
| SONYUSDT | 23 | -0.052 | [-0.276, +0.172] |
| SOXXUSDT | 4 | -0.301 | [-0.792, +0.189] |
| SPYUSDT | 32 | -0.162 | [-0.467, +0.142] |
| STMUSDT | 7 | -0.404 | [-0.823, +0.016] |
| TEAMUSDT | 14 | -0.141 | [-0.651, +0.369] |
| TEMUSDT | 14 | -0.036 | [-0.792, +0.720] |
| TERUSDT | 22 | -0.127 | [-0.506, +0.252] |
| TSLAUSDT | 40 | -0.192 | [-0.604, +0.219] |
| TSMUSDT | 32 | -0.010 | [-0.315, +0.294] |
| TTWOUSDT | 22 | +0.005 | [-0.546, +0.555] |
| TWSTUSDT | 11 | +0.134 | [-0.782, +1.051] |
| TXNUSDT | 22 | -0.109 | [-0.455, +0.237] |
| UBERUSDT | 26 | -0.088 | [-0.494, +0.318] |
| UNHUSDT | 11 | +0.061 | [-0.491, +0.612] |
| URNMUSDT | 24 | -0.282 | [-0.656, +0.093] |
| VUSDT | 24 | -0.483 | [-0.774, -0.192] |
| VKTXUSDT | 9 | -0.565 | [-1.055, -0.075] |
| VRTUSDT | 21 | +0.003 | [-0.397, +0.403] |
| VSTUSDT | 16 | +0.052 | [-0.355, +0.459] |
| WDCUSDT | 26 | -0.240 | [-0.587, +0.108] |
| WMTUSDT | 26 | +0.151 | [-0.251, +0.552] |
| XBIUSDT | 20 | -0.022 | [-0.432, +0.388] |
| XLEUSDT | 24 | -0.040 | [-0.402, +0.323] |
| XOMUSDT | 11 | -0.034 | [-0.543, +0.474] |
| ZMUSDT | 24 | -0.373 | [-0.755, +0.009] |
| ZSUSDT | 14 | +0.369 | [-0.302, +1.041] |

## Holdout

No se miró: desarrollo no pasó el criterio.
