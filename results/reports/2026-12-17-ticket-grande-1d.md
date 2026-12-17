# 2026-12-17-ticket-grande-1d — RECHAZADA

- **Estrategia:** `ticket_grande` {"ventana": 30, "pct": 0.9, "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · dinámico: los 20 más operados de cada mes, incluidos los retirados (208 símbolos en total)
- **Evaluada:** 2026-12-17T07:26:29+00:00 · commit `7d538d0+cambios`

## Hipótesis

Mecanismo: un día en que el tamaño medio de la operación sube mucho lo mueven órdenes grandes (mesas, institucionales, ballenas), que se parten en horas y días para no mover el precio: la información que llevan se incorpora de a poco. Pierde el market maker y el minorista que toma el otro lado de un flujo informado. No se arbitra solo porque el ticket promedio es una señal agregada y ruidosa.
Regla, UNA sola configuración fijada antes de correr (la de la idea 40, no sale de datos): en el cierre diario (00:00 UTC) de cada símbolo del top 20 dinámico, K = quote_volume / trades de la vela de 1d y pK = fracción de los 30 valores ANTERIORES de K que son <= al de hoy (la vela actual no entra en su propia referencia; la ventana de 30 tiene que estar completa). Si pK >= 0.90: LARGO si close > open, CORTO si close < open (vela plana: sin señal). Entrada en la apertura siguiente, stop 2 ATR(14) de 1d, sin objetivo ni trailing, tope 7 velas diarias, una posición por símbolo, cupo 3 por dirección. Costos 0.1 % por lado (comisión + deslizamiento) y funding. No se prueban otros percentiles, ventanas, stops ni topes, ni el sentido inverso (reversión).
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla y los mismos parámetros. Ventana desde 2020-04 (las velas con `quote_volume` y `trades` vienen desde #142; los símbolos sin esas columnas en la caché fallan visiblemente, no se rellenan).
Riesgos declarados: (1) el ticket sube también cuando sube el precio unitario del activo: un trend largo infla K aunque no haya dinero grande (la referencia son los 30 días propios, no un corte entre símbolos, pero hay que mirar los tramos); (2) ticket y volumen se correlacionan y ambos con el retorno absoluto del día: puede ser momentum de 1 día disfrazado (idea 19, ≈ 0); el nulo del mismo mes es el contrapeso; (3) las señales se agrupan en días de estrés de todo el mercado: el IC de ±2 EE es optimista; (4) `quote_volume` y `trades` (columnas 7 y 8 de las velas) siguen sin confirmarse en Actions (`metricas-confirmar.yml`, dueño Felipe): si el orden difiriera, el resultado no se lee; (5) evidencia C/D, sin estudio publicado de esta señal.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 300 | 1153 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | +0.018 [-0.045, +0.082] | ❌ |
| ajustado por 2 prueba(s) de la familia: avgR − 2.24 EE > 0 | +0.018 − 2.24×0.032 = -0.053 | ❌ |
| concluyente (muestra, modelos, tramos) | los tramos no coinciden en signo (2020-04-06:+0.08R 2021-08-03:-0.05R 2022-12-23:-0.02R 2024-05-21:+0.06R): depende del régimen; la dispersión entre tramos (0.13R) supera el doble del avgR (0.018R) | ❌ |
| tramos positivos ≥ 3 | 2/4 | ❌ |
| supera el percentil 95 del control nulo | +0.018 vs p95 +0.063 | ❌ |
| alcance: duración mediana ≤ 14 días | 7.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (+0.018 [-0.045, +0.082]); desarrollo: falla «ajustado por 2 prueba(s) de la familia: avgR − 2.24 EE > 0» (+0.018 − 2.24×0.032 = -0.053); desarrollo: falla «concluyente (muestra, modelos, tramos)» (los tramos no coinciden en signo (2020-04-06:+0.08R 2021-08-03:-0.05R 2022-12-23:-0.02R 2024-05-21:+0.06R): depende del régimen; la dispersión entre tramos (0.13R) supera el doble del avgR (0.018R)); desarrollo: falla «tramos positivos ≥ 3» (2/4); desarrollo: falla «supera el percentil 95 del control nulo» (+0.018 vs p95 +0.063)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `flujo_tomadores`:** 2 (esta incluida)
  - `2026-12-16-flujo-sostenido-1d`: RECHAZADA, desarrollo +0.017
- **Holdout contaminado:** no
- **Pre-registro:** commit `7d538d0` del 2026-12-17T06:42:01Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -26.06 R

## Desarrollo

Ventana 2020-04-01 → 2025-09-08 · n=1153 · avgR neto +0.018 [-0.045, +0.082] · bruto +0.037 · acierto 44% · duración mediana 7.0 días

Control nulo: media +0.006, p95 +0.063

**Robustez** (informativa, no decide): costos ×1.5 → +0.011 [-0.052, +0.075] · sin las 10 mejores → -0.038 [-0.088, +0.013]

| Tramo | n | avgR neto |
|---|---|---|
| 2020-04-06 → 2021-08-03 | 289 | +0.081 |
| 2021-08-03 → 2022-12-22 | 288 | -0.048 |
| 2022-12-23 → 2024-05-20 | 288 | -0.023 |
| 2024-05-21 → 2025-09-08 | 288 | +0.063 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000BONKUSDT | 2 | -0.314 | [-1.695, +1.067] |
| 1000FLOKIUSDT | 2 | +0.295 | [-1.720, +2.310] |
| 1000PEPEUSDT | 32 | -0.327 | [-0.550, -0.104] |
| 1000SATSUSDT | 3 | +0.180 | [-0.837, +1.197] |
| 1000SHIBUSDT | 22 | +0.074 | [-0.269, +0.417] |
| AAVEUSDT | 12 | -0.022 | [-0.648, +0.605] |
| ADAUSDT | 63 | +0.071 | [-0.220, +0.362] |
| ALGOUSDT | 1 | -0.137 | — |
| ALICEUSDT | 2 | +0.276 | [-1.495, +2.047] |
| APEUSDT | 11 | -0.208 | [-0.675, +0.260] |
| APTUSDT | 5 | -0.377 | [-0.826, +0.073] |
| ARBUSDT | 8 | -0.043 | [-0.570, +0.484] |
| ATOMUSDT | 14 | -0.254 | [-0.612, +0.103] |
| AVAXUSDT | 31 | -0.028 | [-0.369, +0.314] |
| AXSUSDT | 7 | -0.241 | [-0.845, +0.362] |
| BANDUSDT | 5 | -0.421 | [-0.988, +0.145] |
| BATUSDT | 4 | +0.407 | [-0.670, +1.483] |
| BCHUSDT | 34 | -0.041 | [-0.380, +0.299] |
| BELUSDT | 1 | +0.001 | — |
| BLZUSDT | 1 | -0.354 | — |
| BNBUSDT | 74 | -0.041 | [-0.330, +0.248] |
| BNTUSDT | 1 | +0.276 | — |
| BOMEUSDT | 7 | -0.449 | [-0.856, -0.043] |
| BTCUSDT | 87 | +0.068 | [-0.137, +0.273] |
| CFXUSDT | 3 | -0.034 | [-0.689, +0.622] |
| CHRUSDT | 1 | -0.213 | — |
| CHZUSDT | 5 | -0.413 | [-0.627, -0.199] |
| COMPUSDT | 3 | -0.816 | [-1.192, -0.439] |
| CRVUSDT | 5 | +0.285 | [-0.414, +0.984] |
| CTSIUSDT | 1 | +0.746 | — |
| DOGEUSDT | 50 | +0.221 | [-0.187, +0.628] |
| DOTUSDT | 26 | -0.216 | [-0.499, +0.068] |
| DYDXUSDT | 7 | -0.092 | [-0.526, +0.343] |
| ENAUSDT | 17 | -0.118 | [-0.513, +0.277] |
| EOSUSDT | 19 | -0.140 | [-0.505, +0.224] |
| ETCUSDT | 11 | +0.235 | [-0.274, +0.745] |
| ETHUSDT | 73 | +0.192 | [-0.051, +0.435] |
| FARTCOINUSDT | 8 | -0.113 | [-0.573, +0.348] |
| FETUSDT | 1 | -0.555 | — |
| FILUSDT | 14 | +0.585 | [-0.351, +1.520] |
| FLMUSDT | 1 | +1.630 | — |
| FTMUSDT | 17 | +0.169 | [-0.223, +0.561] |
| GALAUSDT | 11 | -0.208 | [-0.817, +0.401] |
| GMTUSDT | 8 | -0.106 | [-0.616, +0.403] |
| GRTUSDT | 2 | -0.518 | [-1.004, -0.032] |
| HBARUSDT | 1 | -1.008 | — |
| HIGHUSDT | 1 | +0.013 | — |
| HYPEUSDT | 1 | +0.562 | — |
| ICPUSDT | 1 | -1.009 | — |
| INJUSDT | 4 | +0.164 | [-0.309, +0.638] |
| IOSTUSDT | 1 | -1.023 | — |
| IOTXUSDT | 1 | +0.164 | — |
| JASMYUSDT | 1 | +0.128 | — |
| KNCUSDT | 3 | -0.290 | [-1.008, +0.429] |
| LAYERUSDT | 2 | -0.156 | [-1.020, +0.709] |
| LDOUSDT | 3 | +0.232 | [-0.166, +0.630] |
| LINAUSDT | 1 | -0.371 | — |
| LINKUSDT | 49 | -0.070 | [-0.292, +0.151] |
| LRCUSDT | 1 | -0.514 | — |
| LTCUSDT | 36 | +0.205 | [-0.090, +0.500] |
| LUNAUSDT | 7 | +0.173 | [-1.153, +1.499] |
| MANAUSDT | 6 | +0.272 | [-0.414, +0.957] |
| MASKUSDT | 4 | -0.188 | [-0.807, +0.431] |
| MATICUSDT | 23 | -0.176 | [-0.453, +0.101] |
| MKRUSDT | 3 | -0.699 | [-1.403, +0.005] |
| MYXUSDT | 1 | +14.006 | — |
| NEARUSDT | 12 | -0.294 | [-0.659, +0.072] |
| NEIROUSDT | 4 | +0.051 | [-1.075, +1.178] |
| NEOUSDT | 10 | -0.169 | [-0.694, +0.356] |
| NOTUSDT | 4 | +0.063 | [-0.679, +0.805] |
| OMGUSDT | 1 | -0.332 | — |
| ONDOUSDT | 1 | -0.195 | — |
| ONTUSDT | 4 | -0.570 | [-1.095, -0.044] |
| OPUSDT | 9 | -0.368 | [-0.829, +0.092] |
| ORDIUSDT | 8 | -0.165 | [-0.763, +0.434] |
| PEOPLEUSDT | 3 | +0.048 | [-0.919, +1.015] |
| PNUTUSDT | 1 | -0.083 | — |
| POPCATUSDT | 1 | -0.985 | — |
| PUMPUSDT | 2 | +0.418 | [-0.791, +1.627] |
| REEFUSDT | 1 | -0.038 | — |
| SANDUSDT | 3 | +0.317 | [-0.552, +1.185] |
| SEIUSDT | 2 | -0.026 | [-0.411, +0.359] |
| SOLUSDT | 35 | +0.052 | [-0.322, +0.425] |
| STMXUSDT | 3 | -0.315 | [-0.552, -0.078] |
| STORJUSDT | 1 | -0.570 | — |
| SUIUSDT | 17 | -0.068 | [-0.644, +0.507] |
| SUSHIUSDT | 9 | +0.013 | [-0.575, +0.601] |
| SXPUSDT | 4 | -0.501 | [-1.223, +0.222] |
| THETAUSDT | 4 | -0.342 | [-0.900, +0.216] |
| TIAUSDT | 6 | -0.112 | [-0.670, +0.445] |
| TOMOUSDT | 3 | -0.450 | [-1.007, +0.106] |
| TRBUSDT | 8 | +0.127 | [-0.504, +0.759] |
| TRUMPUSDT | 5 | -0.145 | [-0.375, +0.085] |
| TRXUSDT | 15 | +0.345 | [-0.223, +0.913] |
| UMAUSDT | 1 | -0.224 | — |
| UNFIUSDT | 3 | -0.336 | [-0.488, -0.183] |
| UNIUSDT | 2 | -0.319 | [-1.691, +1.053] |
| VETUSDT | 6 | +0.812 | [-0.520, +2.144] |
| VIRTUALUSDT | 1 | +0.362 | — |
| VOXELUSDT | 1 | -0.989 | — |
| WAVESUSDT | 6 | +0.509 | [-0.152, +1.170] |
| WIFUSDT | 15 | +0.115 | [-0.222, +0.453] |
| WLDUSDT | 6 | -0.092 | [-0.687, +0.503] |
| XLMUSDT | 6 | +0.888 | [-0.081, +1.857] |
| XMRUSDT | 2 | -0.164 | [-0.673, +0.344] |
| XRPUSDT | 46 | +0.165 | [-0.294, +0.625] |
| XTZUSDT | 7 | +0.287 | [-0.525, +1.099] |
| YFIUSDT | 5 | -0.204 | [-0.539, +0.131] |
| ZECUSDT | 4 | -0.574 | [-1.074, -0.074] |
| ZILUSDT | 4 | -0.094 | [-0.838, +0.651] |

80 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
