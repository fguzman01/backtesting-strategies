# 2026-12-24-dislocacion-base-1h — RECHAZADA

- **Estrategia:** `dislocacion_base_1h` {"ventana": 720, "pct_bajo": 0.02, "pct_alto": 0.98, "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1h · dinámico: los 20 más operados de cada mes, incluidos los retirados (208 símbolos en total)
- **Evaluada:** 2026-12-24T06:50:56+00:00 · commit `857f9d0`

## Hipótesis

Mecanismo: las liquidaciones forzadas empujan al perpetuo lejos del índice spot por horas; los arbitrajistas cierran la brecha pero necesitan capital y tiempo. Quien liquida paga el descuento (o la prima) y quien provee liquidez en ese momento lo cobra. El evento es la dislocación de la base, no el movimiento del precio.
Regla, UNA sola configuración fijada antes de correr (la de la idea 46, no sale de datos): en el cierre de cada vela de 1h de cada símbolo vigente del top 20 dinámico, P = `premio_close` de esa vela y pP = fracción de las 720 (30 × 24) observaciones ANTERIORES de P que son <= a la de hoy (la vela actual no entra en su propia referencia; ventana completa). LARGO si pP <= 0.02 (el perpetuo cotiza muy por debajo del spot); CORTO si pP >= 0.98. Entrada en la apertura siguiente, stop 2 ATR(14) de 1h, sin objetivo ni trailing, tope 24 velas de 1h (24 h), una posición por símbolo (sin reentrada mientras está abierta), cupo 3 por dirección. Costos 0.1 % por lado (comisión + deslizamiento) y funding: con un stop de ~1.5–2 % en 1h el costo ronda 0.1 R. No se prueban otros percentiles, ventanas, stops ni topes, ni el sentido inverso (hacerlo sería snooping).
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla y los mismos parámetros. Ventana desde 2020-04; un hueco de `premio_close` en la ventana apaga la señal (no se rellena).
Riesgos declarados: (1) la familia base_perpetuo_spot lleva 2 pruebas en el repo; la 1.ª (corte transversal diario) dio signo contrario y la 2.ª (alza sin apalancamiento) ≈ 0 (idea 42): ésta usa el nivel instantáneo de 1h, no el promedio diario; (2) los extremos se agrupan en pocas caídas de mercado (n alto pero tramos dependientes): el IC de ±2 EE es optimista, mirar tramos y nulo; (3) el comprador de caídas fue rechazado varias veces (reversión cerrada 6): el mecanismo es la brecha con el spot, no el precio; (4) la URL de `premiumIndexKlines` 1h debe resolver en Actions: si no, la evaluación falla visible y no se lee; (5) evidencia C/D, sin estudio publicado de esta señal; (6) velas de 1h con costo ~0.1 R: puede comerse un edge chico.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 300 | 9660 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | -0.063 [-0.091, -0.035] | ❌ |
| ajustado por 3 prueba(s) de la familia: avgR − 2.39 EE > 0 | -0.063 − 2.39×0.014 = -0.096 | ❌ |
| concluyente (muestra, modelos, tramos) | los tramos no coinciden en signo (2020-04-01:+0.01R 2021-12-20:-0.04R 2023-03-07:-0.11R 2024-07-09:-0.11R): depende del régimen | ❌ |
| tramos positivos ≥ 3 | 1/4 | ❌ |
| supera el percentil 95 del control nulo | -0.063 vs p95 -0.043 | ❌ |
| alcance: duración mediana ≤ 14 días | 1.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (-0.063 [-0.091, -0.035]); desarrollo: falla «ajustado por 3 prueba(s) de la familia: avgR − 2.39 EE > 0» (-0.063 − 2.39×0.014 = -0.096); desarrollo: falla «concluyente (muestra, modelos, tramos)» (los tramos no coinciden en signo (2020-04-01:+0.01R 2021-12-20:-0.04R 2023-03-07:-0.11R 2024-07-09:-0.11R): depende del régimen); desarrollo: falla «tramos positivos ≥ 3» (1/4); desarrollo: falla «supera el percentil 95 del control nulo» (-0.063 vs p95 -0.043)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `base_perpetuo_spot`:** 3 (esta incluida)
  - `2026-12-18-base-transversal-1d`: RECHAZADA, desarrollo -0.057
  - `2026-12-23-alza-sin-apalancamiento-1d`: RECHAZADA, desarrollo -0.004
- **Holdout contaminado:** no
- **Pre-registro:** commit `857f9d0` del 2026-12-24T06:40:46Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -713.83 R

## Desarrollo

Ventana 2020-04-01 → 2025-09-08 · n=9660 · avgR neto -0.063 [-0.091, -0.035] · bruto +0.004 · acierto 39% · duración mediana 1.0 días

Control nulo: media -0.076, p95 -0.043

**Robustez** (informativa, no decide): costos ×1.5 → -0.100 [-0.128, -0.072] · sin las 10 mejores → -0.073 [-0.100, -0.045]

| Tramo | n | avgR neto |
|---|---|---|
| 2020-04-01 → 2021-12-19 | 2415 | +0.012 |
| 2021-12-20 → 2023-03-07 | 2415 | -0.039 |
| 2023-03-07 → 2024-07-08 | 2415 | -0.113 |
| 2024-07-09 → 2025-09-08 | 2415 | -0.111 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000BONKUSDT | 39 | -0.436 | [-0.716, -0.157] |
| 1000FLOKIUSDT | 28 | -0.153 | [-0.644, +0.338] |
| 1000LUNCUSDT | 7 | +0.010 | [-1.029, +1.050] |
| 1000PEPEUSDT | 248 | -0.232 | [-0.371, -0.092] |
| 1000RATSUSDT | 6 | +1.102 | [-0.969, +3.174] |
| 1000SATSUSDT | 36 | +0.078 | [-0.358, +0.513] |
| 1000SHIBUSDT | 224 | -0.194 | [-0.352, -0.036] |
| 1MBABYDOGEUSDT | 7 | +0.640 | [-1.004, +2.284] |
| AAVEUSDT | 111 | +0.087 | [-0.195, +0.370] |
| ADAUSDT | 507 | -0.103 | [-0.222, +0.015] |
| ALGOUSDT | 17 | +0.159 | [-0.457, +0.775] |
| ALICEUSDT | 9 | +0.543 | [-0.927, +2.013] |
| APEUSDT | 69 | -0.084 | [-0.414, +0.246] |
| APTUSDT | 54 | -0.249 | [-0.534, +0.036] |
| ARBUSDT | 71 | -0.228 | [-0.490, +0.033] |
| ARKUSDT | 7 | -0.023 | [-0.925, +0.879] |
| ARPAUSDT | 6 | +0.015 | [-1.050, +1.080] |
| ATOMUSDT | 135 | +0.168 | [-0.093, +0.429] |
| AUCTIONUSDT | 3 | -1.065 | [-1.084, -1.046] |
| AVAXUSDT | 337 | -0.025 | [-0.174, +0.123] |
| AXSUSDT | 90 | -0.137 | [-0.440, +0.167] |
| BAKEUSDT | 1 | +0.316 | — |
| BANDUSDT | 22 | +0.180 | [-0.462, +0.822] |
| BATUSDT | 34 | +0.173 | [-0.224, +0.570] |
| BCHUSDT | 219 | -0.165 | [-0.341, +0.010] |
| BELUSDT | 5 | +0.319 | [-0.793, +1.431] |
| BIGTIMEUSDT | 14 | -0.450 | [-0.903, +0.002] |
| BIOUSDT | 1 | -1.091 | — |
| BLURUSDT | 10 | +0.048 | [-0.777, +0.873] |
| BLZUSDT | 23 | -0.343 | [-0.762, +0.077] |
| BNBUSDT | 550 | -0.124 | [-0.242, -0.007] |
| BNTUSDT | 8 | -0.955 | [-1.080, -0.830] |
| BNXUSDT | 23 | -0.110 | [-1.027, +0.807] |
| BOMEUSDT | 40 | +0.106 | [-0.338, +0.549] |
| BTCUSDT | 479 | +0.044 | [-0.104, +0.192] |
| CFXUSDT | 28 | +0.270 | [-0.585, +1.126] |
| CHRUSDT | 11 | -0.000 | [-0.865, +0.864] |
| CHZUSDT | 47 | -0.221 | [-0.542, +0.099] |
| CKBUSDT | 2 | +1.131 | [-0.847, +3.109] |
| COMPUSDT | 30 | +0.173 | [-0.380, +0.726] |
| CRVUSDT | 95 | +0.018 | [-0.204, +0.239] |
| CTSIUSDT | 6 | +0.299 | [-1.557, +2.154] |
| DASHUSDT | 20 | -0.344 | [-0.810, +0.123] |
| DOGEUSDT | 374 | -0.154 | [-0.281, -0.027] |
| DOTUSDT | 219 | +0.059 | [-0.127, +0.244] |
| DYDXUSDT | 73 | -0.034 | [-0.400, +0.331] |
| EGLDUSDT | 7 | -0.051 | [-0.908, +0.807] |
| ENAUSDT | 89 | -0.120 | [-0.366, +0.127] |
| ENJUSDT | 6 | +1.557 | [-0.227, +3.341] |
| ENSUSDT | 23 | -0.027 | [-0.686, +0.631] |
| EOSUSDT | 153 | -0.247 | [-0.440, -0.053] |
| ETCUSDT | 174 | -0.023 | [-0.247, +0.201] |
| ETHFIUSDT | 5 | +0.278 | [-1.384, +1.939] |
| ETHUSDT | 447 | -0.021 | [-0.170, +0.127] |
| FARTCOINUSDT | 51 | +0.086 | [-0.296, +0.467] |
| FETUSDT | 3 | -1.070 | [-1.084, -1.055] |
| FILUSDT | 101 | +0.016 | [-0.253, +0.286] |
| FLMUSDT | 5 | -0.388 | [-1.235, +0.458] |
| FRONTUSDT | 8 | -0.047 | [-1.549, +1.455] |
| FTMUSDT | 159 | -0.100 | [-0.308, +0.108] |
| FUNUSDT | 16 | -0.936 | [-1.224, -0.647] |
| GALAUSDT | 86 | +0.219 | [-0.096, +0.534] |
| GMTUSDT | 69 | -0.137 | [-0.468, +0.194] |
| GRTUSDT | 13 | -0.148 | [-0.817, +0.522] |
| HBARUSDT | 18 | +0.209 | [-0.454, +0.872] |
| HIGHUSDT | 5 | -0.553 | [-1.239, +0.132] |
| HNTUSDT | 1 | +0.731 | — |
| HYPERUSDT | 19 | -0.011 | [-0.593, +0.570] |
| HYPEUSDT | 3 | -0.186 | [-1.101, +0.729] |
| ICPUSDT | 2 | -0.099 | [-1.979, +1.780] |
| INJUSDT | 45 | -0.238 | [-0.623, +0.146] |
| IOSTUSDT | 22 | +0.060 | [-0.557, +0.678] |
| IOTXUSDT | 6 | -0.207 | [-1.267, +0.852] |
| JASMYUSDT | 14 | +0.359 | [-0.636, +1.354] |
| JUPUSDT | 6 | +0.871 | [-0.472, +2.213] |
| KAITOUSDT | 7 | -0.236 | [-0.845, +0.374] |
| KLAYUSDT | 5 | +0.425 | [-0.475, +1.326] |
| KNCUSDT | 33 | -0.118 | [-0.706, +0.469] |
| LAYERUSDT | 9 | -0.319 | [-0.952, +0.314] |
| LDOUSDT | 14 | -0.733 | [-1.153, -0.312] |
| LINAUSDT | 30 | +0.140 | [-0.568, +0.849] |
| LINKUSDT | 305 | +0.080 | [-0.091, +0.251] |
| LITUSDT | 5 | -0.544 | [-1.221, +0.132] |
| LPTUSDT | 6 | -0.125 | [-1.099, +0.849] |
| LQTYUSDT | 7 | -0.330 | [-0.903, +0.243] |
| LRCUSDT | 2 | -0.699 | [-1.390, -0.008] |
| LTCUSDT | 229 | -0.117 | [-0.278, +0.043] |
| LUNAUSDT | 33 | +0.087 | [-0.550, +0.723] |
| MANAUSDT | 31 | -0.243 | [-0.673, +0.187] |
| MASKUSDT | 38 | -0.211 | [-0.542, +0.120] |
| MATICUSDT | 146 | -0.021 | [-0.244, +0.202] |
| MEWUSDT | 13 | +0.106 | [-0.558, +0.769] |
| MKRUSDT | 33 | +0.270 | [-0.345, +0.885] |
| MOODENGUSDT | 7 | -0.572 | [-1.010, -0.134] |
| MTLUSDT | 17 | +0.124 | [-0.453, +0.702] |
| MYXUSDT | 5 | -0.998 | [-1.025, -0.972] |
| NEARUSDT | 115 | +0.078 | [-0.240, +0.396] |
| NEIROUSDT | 48 | -0.441 | [-0.747, -0.135] |
| NEOUSDT | 56 | +0.227 | [-0.171, +0.624] |
| NMRUSDT | 7 | +0.402 | [-0.696, +1.501] |
| NOTUSDT | 30 | -0.014 | [-0.444, +0.416] |
| OCEANUSDT | 9 | +0.277 | [-0.867, +1.421] |
| OMGUSDT | 19 | -0.302 | [-0.783, +0.178] |
| OMUSDT | 7 | +0.641 | [-0.451, +1.732] |
| ONDOUSDT | 13 | +0.072 | [-0.427, +0.570] |
| ONEUSDT | 8 | +0.300 | [-0.966, +1.567] |
| ONGUSDT | 6 | +0.402 | [-0.597, +1.402] |
| ONTUSDT | 56 | +0.302 | [-0.090, +0.694] |
| OPUSDT | 80 | -0.273 | [-0.512, -0.033] |
| ORDIUSDT | 62 | -0.439 | [-0.694, -0.185] |
| PENGUUSDT | 12 | -0.199 | [-0.754, +0.355] |
| PEOPLEUSDT | 42 | -0.126 | [-0.561, +0.309] |
| PERPUSDT | 5 | +0.570 | [-0.774, +1.913] |
| PNUTUSDT | 38 | -0.408 | [-0.720, -0.096] |
| POPCATUSDT | 6 | -0.485 | [-1.186, +0.216] |
| PUMPUSDT | 8 | -0.565 | [-1.085, -0.044] |
| RAREUSDT | 2 | -1.072 | [-1.114, -1.031] |
| REEFUSDT | 42 | +0.109 | [-0.321, +0.538] |
| RNDRUSDT | 14 | -0.269 | [-0.816, +0.279] |
| RSRUSDT | 8 | -0.020 | [-0.850, +0.810] |
| RUNEUSDT | 58 | -0.057 | [-0.381, +0.267] |
| RVNUSDT | 13 | -0.603 | [-1.121, -0.084] |
| SANDUSDT | 67 | +0.024 | [-0.304, +0.353] |
| SEIUSDT | 13 | -0.407 | [-0.942, +0.127] |
| SOLUSDT | 320 | -0.079 | [-0.236, +0.078] |
| STMXUSDT | 43 | +0.048 | [-0.419, +0.514] |
| STORJUSDT | 12 | -0.553 | [-0.955, -0.151] |
| STXUSDT | 2 | +0.031 | [-2.250, +2.313] |
| SUIUSDT | 116 | -0.077 | [-0.311, +0.157] |
| SUSHIUSDT | 51 | +0.444 | [-0.016, +0.905] |
| SXPUSDT | 40 | +0.366 | [-0.095, +0.828] |
| THETAUSDT | 35 | -0.201 | [-0.571, +0.168] |
| TIAUSDT | 46 | +0.007 | [-0.395, +0.409] |
| TOMOUSDT | 22 | -0.631 | [-0.991, -0.272] |
| TONUSDT | 6 | +1.229 | [+0.055, +2.403] |
| TRBUSDT | 60 | -0.125 | [-0.449, +0.199] |
| TRUMPUSDT | 48 | +0.052 | [-0.339, +0.444] |
| TRXUSDT | 117 | -0.176 | [-0.400, +0.049] |
| TURBOUSDT | 4 | -1.034 | [-1.045, -1.023] |
| UMAUSDT | 11 | +0.159 | [-0.434, +0.753] |
| UNFIUSDT | 27 | -0.318 | [-0.710, +0.073] |
| UNIUSDT | 44 | -0.127 | [-0.487, +0.232] |
| UXLINKUSDT | 3 | -0.101 | [-1.998, +1.796] |
| VETUSDT | 38 | +0.300 | [-0.168, +0.767] |
| VIRTUALUSDT | 5 | -0.461 | [-1.619, +0.696] |
| VOXELUSDT | 5 | -0.298 | [-1.074, +0.478] |
| WAVESUSDT | 77 | -0.142 | [-0.470, +0.186] |
| WIFUSDT | 121 | -0.016 | [-0.281, +0.249] |
| WLDUSDT | 99 | -0.209 | [-0.439, +0.021] |
| XLMUSDT | 82 | +0.120 | [-0.230, +0.470] |
| XMRUSDT | 21 | -0.241 | [-0.790, +0.309] |
| XRPUSDT | 381 | -0.145 | [-0.289, -0.001] |
| XTZUSDT | 27 | +0.521 | [-0.085, +1.127] |
| YFIUSDT | 20 | +0.104 | [-0.455, +0.663] |
| ZECUSDT | 36 | +0.041 | [-0.417, +0.500] |
| ZILUSDT | 18 | +0.280 | [-0.965, +1.524] |
| ZRXUSDT | 3 | -0.390 | [-1.738, +0.958] |

33 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
