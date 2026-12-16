# 2026-12-16-flujo-sostenido-1d — RECHAZADA

- **Estrategia:** `flujo_sostenido` {"dias": 3, "ventana": 90, "pct": 0.9, "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · dinámico: los 20 más operados de cada mes, incluidos los retirados (208 símbolos en total)
- **Evaluada:** 2026-12-16T06:45:54+00:00 · commit `a14fa3e`

## Hipótesis

Mecanismo: el flujo agresivo sostenido 3 días en el mismo sentido es alguien que acumula (o distribuye) un tamaño grande con urgencia y lo reparte en días: su información se incorpora al precio de a poco, y quien provee liquidez al otro lado a precio viejo pierde. No se arbitra solo porque el reparto en días evita que una sola vela lo delate.
Regla, UNA sola configuración fijada antes de correr (la de la idea 39, no sale de datos): en el cierre diario (00:00 UTC) de cada símbolo del top 20 dinámico, f = (2·taker_buy_base − volume) / volume de cada vela de 1d, N = suma de f de las últimas 3 velas (incluida la de hoy) y pN = fracción de los 90 valores ANTERIORES de N que son <= al de hoy (la vela actual no entra en su propia referencia; la ventana de 90 tiene que estar completa). LARGO si pN >= 0.90; CORTO si pN <= 0.10. Entrada en la apertura siguiente, stop 2 ATR(14) de 1d, sin objetivo ni trailing, tope 7 velas diarias, una posición por símbolo, cupo 3 por dirección. Costos 0.1 % por lado (comisión + deslizamiento) y funding. No se prueban otros días, ventanas, percentiles, stops, topes ni el sentido inverso (reversión del flujo).
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla y los mismos parámetros. Ventana desde 2020-04 (las velas con `taker_buy_base` vienen desde #142; los símbolos sin esa columna en la caché fallan visiblemente, no se rellenan).
Riesgos declarados: (1) este flujo diario correlaciona fuerte con el retorno del propio día, así que puede ser momentum disfrazado; NO se compara contra tendencia (15 pruebas, saturada) sino contra el control nulo del mismo mes: si no lo supera, no hay edge propio del flujo; (2) evidencia C/D y contradictoria (a 15m la reversión domina; a 1h un estudio de opciones no halla predicción); (3) con ventana de 90 días y N de 3, las señales se agrupan en días de estrés de todo el mercado: el IC de ±2 EE es optimista; (4) `taker_buy_base` de las columnas 7–10 de las velas sigue sin confirmarse en Actions (`metricas-confirmar.yml`, dueño Felipe): si el orden de columnas difiriera, el resultado no se lee; (5) la señal persiste varios días seguidos: la regla «una posición por símbolo» evita apilar, pero las operaciones consecutivas no son independientes.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 300 | 1329 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | +0.017 [-0.032, +0.066] | ❌ |
| ajustado por 2 prueba(s) de la familia: avgR − 2.24 EE > 0 | +0.017 − 2.24×0.025 = -0.038 | ❌ |
| concluyente (muestra, modelos, tramos) | los tramos no coinciden en signo (2020-04-03:+0.03R 2021-08-22:+0.04R 2023-01-21:+0.03R 2024-05-31:-0.04R): depende del régimen; la dispersión entre tramos (0.08R) supera el doble del avgR (0.017R) | ❌ |
| tramos positivos ≥ 3 | 3/4 | ✅ |
| supera el percentil 95 del control nulo | +0.017 vs p95 +0.045 | ❌ |
| alcance: duración mediana ≤ 14 días | 7.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (+0.017 [-0.032, +0.066]); desarrollo: falla «ajustado por 2 prueba(s) de la familia: avgR − 2.24 EE > 0» (+0.017 − 2.24×0.025 = -0.038); desarrollo: falla «concluyente (muestra, modelos, tramos)» (los tramos no coinciden en signo (2020-04-03:+0.03R 2021-08-22:+0.04R 2023-01-21:+0.03R 2024-05-31:-0.04R): depende del régimen; la dispersión entre tramos (0.08R) supera el doble del avgR (0.017R)); desarrollo: falla «supera el percentil 95 del control nulo» (+0.017 vs p95 +0.045)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `flujo_tomadores`:** 2 (esta incluida; 1 medidas fuera de este repo)
- **Holdout contaminado:** no
- **Pre-registro:** commit `a14fa3e` del 2026-12-16T06:41:56Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -16.87 R

## Desarrollo

Ventana 2020-04-01 → 2025-09-08 · n=1329 · avgR neto +0.017 [-0.032, +0.066] · bruto +0.026 · acierto 48% · duración mediana 7.0 días

Control nulo: media -0.011, p95 +0.045

**Robustez** (informativa, no decide): costos ×1.5 → +0.011 [-0.038, +0.060] · sin las 10 mejores → -0.020 [-0.063, +0.023]

| Tramo | n | avgR neto |
|---|---|---|
| 2020-04-03 → 2021-08-19 | 333 | +0.032 |
| 2021-08-22 → 2023-01-17 | 332 | +0.043 |
| 2023-01-21 → 2024-05-29 | 332 | +0.029 |
| 2024-05-31 → 2025-09-08 | 332 | -0.035 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000BONKUSDT | 3 | +0.000 | [-0.201, +0.202] |
| 1000FLOKIUSDT | 2 | +0.830 | [+0.710, +0.951] |
| 1000PEPEUSDT | 43 | +0.219 | [-0.180, +0.617] |
| 1000RATSUSDT | 2 | -0.527 | [-1.498, +0.444] |
| 1000SATSUSDT | 6 | -0.058 | [-0.533, +0.417] |
| 1000SHIBUSDT | 35 | +0.173 | [-0.066, +0.412] |
| 1MBABYDOGEUSDT | 1 | +0.120 | — |
| AAVEUSDT | 17 | +0.493 | [+0.059, +0.926] |
| ADAUSDT | 83 | -0.093 | [-0.261, +0.076] |
| ALGOUSDT | 1 | +0.397 | — |
| APEUSDT | 13 | +0.111 | [-0.273, +0.494] |
| APTUSDT | 7 | +0.335 | [-0.176, +0.847] |
| ARBUSDT | 9 | +0.061 | [-0.348, +0.471] |
| ARKUSDT | 1 | +0.071 | — |
| ARPAUSDT | 1 | +0.767 | — |
| ATOMUSDT | 18 | -0.092 | [-0.417, +0.232] |
| AUCTIONUSDT | 3 | +0.068 | [-0.167, +0.303] |
| AVAXUSDT | 38 | -0.110 | [-0.367, +0.148] |
| AXSUSDT | 9 | -0.119 | [-0.535, +0.297] |
| BANDUSDT | 3 | +0.578 | [+0.182, +0.974] |
| BATUSDT | 4 | -0.348 | [-0.894, +0.197] |
| BCHUSDT | 35 | +0.095 | [-0.196, +0.387] |
| BELUSDT | 2 | +0.188 | [+0.148, +0.227] |
| BLURUSDT | 2 | -0.154 | [-1.294, +0.986] |
| BLZUSDT | 4 | +0.526 | [-0.616, +1.668] |
| BNBUSDT | 87 | +0.213 | [-0.032, +0.457] |
| BNXUSDT | 2 | +0.088 | [-2.109, +2.285] |
| BOMEUSDT | 4 | -0.395 | [-0.889, +0.100] |
| BTCUSDT | 68 | +0.381 | [+0.096, +0.666] |
| CFXUSDT | 2 | +1.086 | [-0.286, +2.457] |
| CHRUSDT | 5 | +0.154 | [-0.496, +0.805] |
| CHZUSDT | 4 | -0.130 | [-0.799, +0.539] |
| CKBUSDT | 1 | +0.597 | — |
| CRVUSDT | 3 | -0.183 | [-1.079, +0.713] |
| CTSIUSDT | 1 | -0.820 | — |
| DASHUSDT | 3 | +0.159 | [-0.689, +1.007] |
| DOGEUSDT | 56 | -0.029 | [-0.256, +0.199] |
| DOTUSDT | 23 | +0.137 | [-0.241, +0.515] |
| DYDXUSDT | 5 | -0.199 | [-0.692, +0.293] |
| EGLDUSDT | 2 | -0.945 | [-1.014, -0.876] |
| ENAUSDT | 9 | +0.187 | [-0.394, +0.767] |
| ENJUSDT | 1 | +0.511 | — |
| ENSUSDT | 1 | -1.017 | — |
| EOSUSDT | 34 | +0.186 | [-0.091, +0.462] |
| ETCUSDT | 23 | -0.012 | [-0.289, +0.265] |
| ETHFIUSDT | 1 | +0.168 | — |
| ETHUSDT | 56 | +0.066 | [-0.172, +0.304] |
| FARTCOINUSDT | 9 | +0.126 | [-0.535, +0.788] |
| FETUSDT | 2 | +0.059 | [-0.218, +0.336] |
| FILUSDT | 16 | +0.042 | [-0.775, +0.860] |
| FLMUSDT | 3 | -0.528 | [-1.457, +0.402] |
| FTMUSDT | 19 | -0.202 | [-0.548, +0.145] |
| GALAUSDT | 8 | -0.118 | [-0.548, +0.313] |
| GMTUSDT | 7 | -0.291 | [-0.894, +0.311] |
| GRTUSDT | 2 | -0.206 | [-0.789, +0.378] |
| HBARUSDT | 1 | -0.160 | — |
| HIGHUSDT | 2 | +0.469 | [-0.005, +0.943] |
| HNTUSDT | 2 | -0.469 | [-0.472, -0.466] |
| HYPERUSDT | 1 | -0.250 | — |
| HYPEUSDT | 1 | +0.621 | — |
| ICPUSDT | 2 | -0.422 | [-1.292, +0.449] |
| INJUSDT | 5 | +0.428 | [-0.268, +1.124] |
| IOSTUSDT | 3 | -0.892 | [-1.094, -0.689] |
| IOTXUSDT | 1 | +0.761 | — |
| JUPUSDT | 1 | -0.583 | — |
| KAITOUSDT | 2 | -0.258 | [-0.428, -0.088] |
| KLAYUSDT | 2 | -0.120 | [-0.613, +0.373] |
| KNCUSDT | 1 | +0.408 | — |
| LDOUSDT | 3 | -0.347 | [-1.041, +0.347] |
| LINAUSDT | 1 | -0.203 | — |
| LINKUSDT | 49 | +0.047 | [-0.178, +0.272] |
| LITUSDT | 2 | -0.501 | [-1.537, +0.534] |
| LQTYUSDT | 2 | +0.205 | [-0.060, +0.471] |
| LRCUSDT | 1 | +0.207 | — |
| LTCUSDT | 40 | -0.195 | [-0.397, +0.006] |
| LUNAUSDT | 6 | -0.194 | [-1.106, +0.718] |
| MANAUSDT | 3 | +0.404 | [-0.649, +1.458] |
| MASKUSDT | 3 | -0.066 | [-1.371, +1.239] |
| MATICUSDT | 25 | -0.110 | [-0.391, +0.171] |
| MEWUSDT | 4 | -0.662 | [-1.116, -0.208] |
| MKRUSDT | 6 | -0.149 | [-0.751, +0.453] |
| MOODENGUSDT | 1 | +0.853 | — |
| MTLUSDT | 1 | +0.044 | — |
| NEARUSDT | 13 | -0.226 | [-0.644, +0.192] |
| NEIROUSDT | 4 | +0.219 | [-0.454, +0.893] |
| NEOUSDT | 6 | +0.214 | [-0.309, +0.737] |
| NOTUSDT | 3 | -0.075 | [-1.057, +0.907] |
| OMUSDT | 1 | -0.004 | — |
| ONDOUSDT | 2 | -0.296 | [-1.707, +1.114] |
| ONEUSDT | 1 | +1.081 | — |
| ONTUSDT | 7 | +0.033 | [-0.469, +0.536] |
| OPUSDT | 13 | +0.215 | [-0.069, +0.498] |
| ORDIUSDT | 9 | +0.113 | [-0.495, +0.720] |
| PEOPLEUSDT | 9 | -0.469 | [-0.851, -0.086] |
| PERPUSDT | 1 | +0.148 | — |
| PNUTUSDT | 2 | -0.493 | [-1.519, +0.532] |
| POPCATUSDT | 1 | +0.304 | — |
| RAREUSDT | 2 | -0.676 | [-1.442, +0.090] |
| REEFUSDT | 5 | -0.238 | [-0.645, +0.170] |
| RSRUSDT | 1 | +2.013 | — |
| RUNEUSDT | 4 | +0.148 | [-0.768, +1.064] |
| SANDUSDT | 4 | +0.546 | [+0.044, +1.048] |
| SEIUSDT | 3 | -0.193 | [-1.108, +0.722] |
| SOLUSDT | 37 | -0.100 | [-0.362, +0.161] |
| STMXUSDT | 1 | +0.415 | — |
| STORJUSDT | 4 | -0.391 | [-1.116, +0.334] |
| SUIUSDT | 11 | -0.108 | [-0.534, +0.318] |
| SUSHIUSDT | 6 | -0.091 | [-0.616, +0.434] |
| SXPUSDT | 11 | +0.127 | [-0.385, +0.640] |
| THETAUSDT | 8 | +0.119 | [-0.564, +0.803] |
| TIAUSDT | 1 | +2.789 | — |
| TOMOUSDT | 4 | +0.090 | [-0.381, +0.560] |
| TONUSDT | 2 | +0.323 | [+0.252, +0.393] |
| TRBUSDT | 9 | -0.318 | [-0.854, +0.218] |
| TRUMPUSDT | 4 | -0.301 | [-0.800, +0.197] |
| TRXUSDT | 10 | -0.532 | [-0.978, -0.087] |
| TURBOUSDT | 1 | -1.005 | — |
| UMAUSDT | 1 | +0.334 | — |
| UNFIUSDT | 4 | -0.808 | [-1.202, -0.415] |
| UNIUSDT | 15 | -0.018 | [-0.737, +0.701] |
| VETUSDT | 4 | -0.183 | [-1.202, +0.835] |
| VIRTUALUSDT | 1 | -1.005 | — |
| WAVESUSDT | 9 | +0.924 | [-0.363, +2.211] |
| WIFUSDT | 15 | -0.339 | [-0.635, -0.042] |
| WLDUSDT | 14 | -0.333 | [-0.687, +0.020] |
| XLMUSDT | 16 | -0.275 | [-0.690, +0.140] |
| XMRUSDT | 4 | -0.189 | [-0.761, +0.383] |
| XRPUSDT | 53 | -0.133 | [-0.407, +0.141] |
| XTZUSDT | 9 | -0.215 | [-0.586, +0.156] |
| YFIIUSDT | 1 | +0.918 | — |
| YFIUSDT | 4 | -0.120 | [-1.257, +1.018] |
| ZECUSDT | 5 | -0.287 | [-0.676, +0.102] |
| ZILUSDT | 4 | -0.070 | [-1.098, +0.957] |

57 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
