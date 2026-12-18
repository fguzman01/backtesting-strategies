# 2026-12-18-base-transversal-1d — RECHAZADA

- **Estrategia:** `base_transversal` {"k": 3, "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · dinámico: los 20 más operados de cada mes, incluidos los retirados (208 símbolos en total)
- **Evaluada:** 2026-12-18T06:48:57+00:00 · commit `e95f1c9`

## Hipótesis

Mecanismo: la base (perpetuo − spot) resume el apalancamiento direccional de cada moneda. Quien pierde es el que toma la otra pata de la demanda apalancada sin cobrarla bien. Sentido: signo deducido del mecanismo escrito en la fila de la idea 33, la fuente no se pudo leer (LARGO la base alta, como Chi et al.; PERP3 sugiere el signo contrario en perpetuos pero no se pudo confirmar). Un solo signo: el contrario NO se prueba aparte, hacerlo sería snooping.
Regla, UNA sola configuración fijada antes de correr: en el cierre diario (00:00 UTC) de cada símbolo vigente del top 20 dinámico, B = `premio_close` de la vela de 1d (la base al cierre del día; se fija la vela de 1d y no la media de las de 1h). LARGO los 3 de mayor B y CORTO los 3 de menor B (sólo si hay al menos 6 símbolos con B y ATR). Entrada en la apertura siguiente, stop 2 ATR(14) de 1d, sin objetivo ni trailing, tope 7 velas diarias, una posición por símbolo, cupo 3 por dirección. Costos 0.1 % por lado (comisión + deslizamiento) y funding. No se prueban otras ventanas, k, stops ni topes.
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla y los mismos parámetros. Ventana desde 2020-04; los símbolos sin `premio_close` fallan visiblemente o no rankean, no se rellenan.
Riesgos declarados: (1) signo sin confirmar (evidencia B- en vencimientos, contraria posible en perpetuos); (2) la base alta puede ser sólo mercado alcista: el nulo del mismo mes es el contrapeso; (3) el ranking cambia despacio y las posiciones se solapan: el IC de ±2 EE es optimista, mirar tramos; (4) la URL de `premiumIndexKlines` sigue sin confirmarse en Actions (`metricas-confirmar.yml`, dueño Felipe): si no resolviera, la evaluación falla visible y no se lee; (5) la familia por precio (corte transversal) está en pausa; ésta usa otra variable (la base), no el retorno.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 300 | 2017 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | -0.057 [-0.094, -0.021] | ❌ |
| ajustado por 1 prueba(s) de la familia: avgR − 1.96 EE > 0 | -0.057 − 1.96×0.018 = -0.094 | ❌ |
| concluyente (muestra, modelos, tramos) | sí | ✅ |
| tramos positivos ≥ 3 | 0/4 | ❌ |
| supera el percentil 95 del control nulo | -0.057 vs p95 +0.034 | ❌ |
| alcance: duración mediana ≤ 14 días | 7.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (-0.057 [-0.094, -0.021]); desarrollo: falla «ajustado por 1 prueba(s) de la familia: avgR − 1.96 EE > 0» (-0.057 − 1.96×0.018 = -0.094); desarrollo: falla «tramos positivos ≥ 3» (0/4); desarrollo: falla «supera el percentil 95 del control nulo» (-0.057 vs p95 +0.034)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `base_perpetuo_spot`:** 1 (esta incluida)
- **Holdout contaminado:** no
- **Pre-registro:** commit `e95f1c9` del 2026-12-18T06:42:29Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -122.63 R

## Desarrollo

Ventana 2020-04-01 → 2025-09-08 · n=2017 · avgR neto -0.057 [-0.094, -0.021] · bruto -0.038 · acierto 47% · duración mediana 7.0 días

Control nulo: media -0.013, p95 +0.034

**Robustez** (informativa, no decide): costos ×1.5 → -0.064 [-0.101, -0.027] · sin las 10 mejores → -0.081 [-0.115, -0.048]

| Tramo | n | avgR neto |
|---|---|---|
| 2020-04-02 → 2021-07-09 | 505 | -0.107 |
| 2021-07-12 → 2022-11-26 | 504 | -0.056 |
| 2022-11-27 → 2024-04-14 | 504 | -0.048 |
| 2024-04-15 → 2025-09-08 | 504 | -0.019 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000BONKUSDT | 9 | -0.142 | [-0.385, +0.102] |
| 1000FLOKIUSDT | 2 | +0.399 | [-0.199, +0.997] |
| 1000LUNCUSDT | 3 | -0.086 | [-1.073, +0.901] |
| 1000PEPEUSDT | 56 | -0.094 | [-0.267, +0.079] |
| 1000RATSUSDT | 5 | -0.167 | [-0.888, +0.554] |
| 1000SATSUSDT | 4 | -0.363 | [-0.810, +0.084] |
| 1000SHIBUSDT | 50 | -0.059 | [-0.266, +0.149] |
| 1MBABYDOGEUSDT | 2 | -0.577 | [-1.446, +0.293] |
| AAVEUSDT | 21 | -0.234 | [-0.527, +0.059] |
| ADAUSDT | 90 | -0.032 | [-0.181, +0.116] |
| ALGOUSDT | 1 | -0.020 | — |
| ALICEUSDT | 5 | -0.004 | [-0.523, +0.514] |
| ALPACAUSDT | 3 | -0.066 | [-0.121, -0.011] |
| APEUSDT | 18 | -0.372 | [-0.725, -0.019] |
| APTUSDT | 14 | -0.150 | [-0.452, +0.151] |
| ARBUSDT | 12 | +0.062 | [-0.468, +0.591] |
| ARKUSDT | 2 | -0.064 | [-0.124, -0.004] |
| ARPAUSDT | 2 | -0.198 | [-1.171, +0.775] |
| ATOMUSDT | 29 | -0.003 | [-0.324, +0.317] |
| AUCTIONUSDT | 3 | -0.087 | [-0.207, +0.033] |
| AVAXUSDT | 56 | -0.037 | [-0.226, +0.152] |
| AXSUSDT | 23 | +0.073 | [-0.283, +0.428] |
| BAKEUSDT | 4 | -0.028 | [-0.719, +0.663] |
| BANDUSDT | 7 | +0.196 | [-0.371, +0.763] |
| BATUSDT | 8 | +0.051 | [-0.635, +0.736] |
| BCHUSDT | 55 | +0.029 | [-0.185, +0.243] |
| BELUSDT | 4 | -0.558 | [-1.089, -0.026] |
| BIGTIMEUSDT | 2 | -0.613 | [-1.410, +0.184] |
| BIOUSDT | 1 | -0.369 | — |
| BLURUSDT | 2 | +0.335 | [-0.219, +0.889] |
| BLZUSDT | 5 | -0.534 | [-1.266, +0.198] |
| BNBUSDT | 146 | -0.144 | [-0.274, -0.014] |
| BNTUSDT | 3 | +0.855 | [-0.307, +2.016] |
| BNXUSDT | 4 | +0.910 | [-0.528, +2.348] |
| BOMEUSDT | 10 | -0.208 | [-0.638, +0.223] |
| BTCUSDT | 93 | -0.165 | [-0.305, -0.026] |
| CFXUSDT | 6 | +0.112 | [-0.517, +0.742] |
| CHRUSDT | 3 | -0.110 | [-0.710, +0.490] |
| CHZUSDT | 12 | -0.189 | [-0.680, +0.301] |
| CKBUSDT | 3 | +0.873 | [-0.255, +2.002] |
| COMPUSDT | 2 | +0.239 | [+0.160, +0.319] |
| CRVUSDT | 15 | +0.037 | [-0.286, +0.359] |
| CTSIUSDT | 3 | -0.050 | [-0.397, +0.298] |
| DASHUSDT | 3 | -0.145 | [-1.004, +0.713] |
| DOGEUSDT | 68 | -0.043 | [-0.258, +0.172] |
| DOTUSDT | 38 | +0.016 | [-0.288, +0.320] |
| DYDXUSDT | 15 | -0.070 | [-0.419, +0.280] |
| EGLDUSDT | 3 | +0.377 | [-1.127, +1.880] |
| ENAUSDT | 24 | +0.242 | [-0.202, +0.686] |
| ENJUSDT | 1 | -0.874 | — |
| ENSUSDT | 3 | -0.641 | [-1.382, +0.099] |
| EOSUSDT | 33 | -0.227 | [-0.514, +0.060] |
| ETCUSDT | 37 | +0.131 | [-0.381, +0.642] |
| ETHFIUSDT | 4 | +0.619 | [-0.243, +1.482] |
| ETHUSDT | 70 | -0.080 | [-0.293, +0.132] |
| FARTCOINUSDT | 15 | +0.148 | [-0.073, +0.368] |
| FILUSDT | 16 | +0.213 | [-0.503, +0.929] |
| FLMUSDT | 3 | -0.034 | [-0.810, +0.741] |
| FRONTUSDT | 1 | +0.831 | — |
| FTMUSDT | 34 | +0.018 | [-0.241, +0.276] |
| FTTUSDT | 3 | +0.000 | [+0.000, +0.000] |
| FUNUSDT | 4 | -0.631 | [-1.720, +0.459] |
| GALAUSDT | 25 | -0.360 | [-0.581, -0.138] |
| GMTUSDT | 9 | -0.072 | [-0.420, +0.275] |
| GRTUSDT | 3 | +0.030 | [-1.186, +1.245] |
| HBARUSDT | 2 | -1.007 | [-1.013, -1.001] |
| HIGHUSDT | 1 | -1.016 | — |
| HNTUSDT | 3 | -0.225 | [-0.389, -0.060] |
| ICPUSDT | 2 | -1.008 | [-1.010, -1.007] |
| INJUSDT | 10 | +0.184 | [-0.367, +0.736] |
| IOSTUSDT | 4 | -0.354 | [-1.136, +0.428] |
| IOTXUSDT | 1 | -1.008 | — |
| JASMYUSDT | 2 | -0.628 | [-1.386, +0.130] |
| JUPUSDT | 2 | +0.311 | [-0.968, +1.591] |
| KAITOUSDT | 2 | -0.480 | [-1.582, +0.622] |
| KLAYUSDT | 3 | -0.090 | [-0.362, +0.183] |
| KNCUSDT | 2 | +0.189 | [-0.962, +1.341] |
| KSMUSDT | 1 | +0.557 | — |
| LAYERUSDT | 3 | +0.333 | [-0.008, +0.674] |
| LDOUSDT | 4 | -0.177 | [-0.880, +0.526] |
| LINAUSDT | 7 | -0.125 | [-0.932, +0.681] |
| LINKUSDT | 68 | -0.190 | [-0.364, -0.016] |
| LITUSDT | 3 | -0.263 | [-1.041, +0.514] |
| LQTYUSDT | 4 | -0.019 | [-0.254, +0.217] |
| LRCUSDT | 1 | -0.516 | — |
| LTCUSDT | 37 | +0.090 | [-0.177, +0.356] |
| LUNAUSDT | 9 | +0.867 | [-0.437, +2.171] |
| MANAUSDT | 9 | -0.219 | [-0.561, +0.124] |
| MASKUSDT | 8 | +0.086 | [-0.490, +0.662] |
| MATICUSDT | 37 | +0.148 | [-0.101, +0.396] |
| MEWUSDT | 2 | +0.455 | [-0.429, +1.339] |
| MKRUSDT | 3 | -0.211 | [-1.269, +0.846] |
| MOODENGUSDT | 2 | +0.495 | [-0.665, +1.655] |
| MTLUSDT | 4 | -0.186 | [-0.533, +0.160] |
| NEARUSDT | 30 | -0.195 | [-0.471, +0.082] |
| NEIROUSDT | 6 | +0.155 | [-0.436, +0.747] |
| NEOUSDT | 15 | +0.033 | [-0.376, +0.443] |
| NMRUSDT | 2 | -0.006 | [-0.083, +0.071] |
| NOTUSDT | 2 | -0.208 | [-0.526, +0.109] |
| OCEANUSDT | 2 | -0.612 | [-1.412, +0.188] |
| OMGUSDT | 5 | -0.141 | [-0.627, +0.346] |
| OMUSDT | 1 | +0.109 | — |
| ONDOUSDT | 3 | -0.737 | [-1.276, -0.197] |
| ONGUSDT | 1 | -0.286 | — |
| ONTUSDT | 9 | -0.021 | [-0.447, +0.404] |
| OPUSDT | 15 | -0.320 | [-0.733, +0.093] |
| ORDIUSDT | 13 | -0.150 | [-0.529, +0.229] |
| PENGUUSDT | 3 | -0.080 | [-0.577, +0.416] |
| PEOPLEUSDT | 3 | +0.483 | [-0.574, +1.539] |
| PERPUSDT | 2 | +0.961 | [+0.017, +1.906] |
| PNUTUSDT | 9 | +0.081 | [-0.208, +0.370] |
| POPCATUSDT | 4 | +0.028 | [-0.576, +0.632] |
| PUMPUSDT | 5 | +0.257 | [-0.150, +0.664] |
| RAREUSDT | 2 | -0.255 | [-0.461, -0.050] |
| REEFUSDT | 8 | +0.353 | [-0.993, +1.699] |
| RNDRUSDT | 2 | -0.015 | [-0.084, +0.054] |
| RSRUSDT | 3 | -0.016 | [-0.445, +0.413] |
| RUNEUSDT | 7 | +0.477 | [-0.399, +1.352] |
| RVNUSDT | 2 | -0.325 | [-0.995, +0.345] |
| SANDUSDT | 10 | -0.018 | [-0.435, +0.399] |
| SEIUSDT | 4 | -0.342 | [-0.931, +0.246] |
| SOLUSDT | 55 | -0.053 | [-0.292, +0.186] |
| STORJUSDT | 2 | +0.669 | [+0.212, +1.126] |
| SUIUSDT | 21 | +0.040 | [-0.232, +0.312] |
| SUSHIUSDT | 11 | -0.123 | [-0.855, +0.609] |
| SXPUSDT | 13 | -0.026 | [-0.457, +0.405] |
| THETAUSDT | 10 | -0.276 | [-0.740, +0.189] |
| TIAUSDT | 8 | -0.311 | [-0.850, +0.228] |
| TOMOUSDT | 2 | -0.419 | [-1.601, +0.763] |
| TONUSDT | 1 | -0.309 | — |
| TRBUSDT | 13 | +0.149 | [-0.430, +0.728] |
| TRUMPUSDT | 5 | +0.026 | [-0.587, +0.639] |
| TRXUSDT | 20 | -0.202 | [-0.517, +0.113] |
| TURBOUSDT | 2 | +0.488 | [-0.148, +1.124] |
| UMAUSDT | 2 | +0.157 | [-0.871, +1.186] |
| UNFIUSDT | 5 | -0.237 | [-0.845, +0.371] |
| UNIUSDT | 14 | -0.306 | [-0.653, +0.040] |
| UXLINKUSDT | 1 | +0.626 | — |
| VETUSDT | 15 | -0.328 | [-0.711, +0.055] |
| VOXELUSDT | 2 | -0.338 | [-1.144, +0.467] |
| WAVESUSDT | 22 | -0.104 | [-0.482, +0.274] |
| WIFUSDT | 24 | +0.323 | [-0.198, +0.845] |
| WLDUSDT | 21 | -0.142 | [-0.544, +0.260] |
| XLMUSDT | 29 | -0.094 | [-0.352, +0.164] |
| XMRUSDT | 5 | -0.245 | [-0.696, +0.207] |
| XRPUSDT | 71 | -0.045 | [-0.305, +0.215] |
| XTZUSDT | 15 | -0.239 | [-0.518, +0.040] |
| YFIIUSDT | 1 | +0.337 | — |
| YFIUSDT | 4 | -0.077 | [-0.875, +0.721] |
| ZECUSDT | 7 | -0.117 | [-0.654, +0.419] |
| ZILUSDT | 1 | +0.317 | — |
| ZRXUSDT | 1 | +0.150 | — |

38 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
