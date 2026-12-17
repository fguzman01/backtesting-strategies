# 2026-12-17-giro-grandes-1d — RECHAZADA

- **Estrategia:** `giro_grandes` {"dias": 3, "ventana": 30, "pct": 0.9, "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · dinámico: los 20 más operados de cada mes, incluidos los retirados (192 símbolos en total)
- **Evaluada:** 2026-12-17T07:22:55+00:00 · commit `7d538d0`

## Hipótesis

Mecanismo: los traders grandes por tamaño de posición arman y desarman posición con paciencia, para no mover el precio; un cambio de su sesgo neto en 3 días es información nueva que el resto incorpora de a poco. Pierde quien opera contra su giro creyendo que es ruido. No se arbitra solo porque el dato público es una razón de posiciones (no órdenes) y se publica agregado, sin saber cuántos traders hay detrás.
Regla, UNA sola configuración fijada antes de correr (la de la idea 37, no sale de datos): en el cierre diario (00:00 UTC) de cada símbolo del top 20 dinámico con métricas, dT = log(R[t] / R[t-3]) con R = `sum_toptrader_long_short_ratio` (última foto publicada hasta el cierre, `metricas_alineadas`), y pDT = fracción de los 30 valores ANTERIORES de dT que son <= al de hoy (la vela actual no entra en su propia referencia; la ventana de 30 tiene que estar completa). LARGO si pDT >= 0.90; CORTO si pDT <= 0.10. Entrada en la apertura siguiente, stop 2 ATR(14) de 1d, sin objetivo ni trailing, tope 7 velas diarias, una posición por símbolo, cupo 3 por dirección. Costos 0.1 % por lado (comisión + deslizamiento) y funding. No se prueban otros lapsos (1, 5, 7 días), ventanas, percentiles, stops ni topes, ni el sentido inverso.
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla y los mismos parámetros. Ventana desde 2021-12 (inicio de la historia de métricas); los símbolos sin métricas quedan fuera.
Riesgos declarados: (1) mismos datos y misma familia que la idea 29 (`minoristas-vs-grandes`, rechazada, +0.078, positiva pero no concluyente): riesgo real de «rescatar» la familia; esta prueba cuenta en la corrección; (2) las señales se agrupan en días de estrés de todo el mercado: el IC de ±2 EE es optimista, el control nulo del mismo mes es el contrapeso; (3) el cambio de los grandes puede ser momentum del propio precio disfrazado (los grandes siguen la tendencia); no se compara contra tendencia (saturada) sino contra el nulo; (4) `create_time` como momento de la foto sigue sin confirmar (#140): si fuera anterior a la foto habría look-ahead leve; el resultado se lee con esa reserva; (5) la señal persiste varios días: una posición por símbolo evita apilar, pero las operaciones consecutivas no son independientes.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 300 | 809 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | -0.030 [-0.093, +0.033] | ❌ |
| ajustado por 3 prueba(s) de la familia: avgR − 2.39 EE > 0 | -0.030 − 2.39×0.031 = -0.105 | ❌ |
| concluyente (muestra, modelos, tramos) | los tramos no coinciden en signo (2023-01-07:+0.00R 2023-09-12:-0.04R 2024-05-11:-0.03R 2024-12-28:-0.05R): depende del régimen | ❌ |
| tramos positivos ≥ 3 | 1/4 | ❌ |
| supera el percentil 95 del control nulo | -0.030 vs p95 +0.048 | ❌ |
| alcance: duración mediana ≤ 14 días | 7.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (-0.030 [-0.093, +0.033]); desarrollo: falla «ajustado por 3 prueba(s) de la familia: avgR − 2.39 EE > 0» (-0.030 − 2.39×0.031 = -0.105); desarrollo: falla «concluyente (muestra, modelos, tramos)» (los tramos no coinciden en signo (2023-01-07:+0.00R 2023-09-12:-0.04R 2024-05-11:-0.03R 2024-12-28:-0.05R): depende del régimen); desarrollo: falla «tramos positivos ≥ 3» (1/4); desarrollo: falla «supera el percentil 95 del control nulo» (-0.030 vs p95 +0.048)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `posicionamiento`:** 3 (esta incluida)
  - `2026-12-11-minoristas-vs-grandes-1d`: RECHAZADA, desarrollo +0.078
  - `2026-12-15-absorcion-flujo-1d`: RECHAZADA, desarrollo -0.013
- **Holdout contaminado:** no
- **Pre-registro:** commit `7d538d0` del 2026-12-17T06:42:01Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -34.38 R

## Desarrollo

Ventana 2021-12-01 → 2025-09-08 · n=809 · avgR neto -0.030 [-0.093, +0.033] · bruto -0.015 · acierto 45% · duración mediana 7.0 días

Control nulo: media -0.011, p95 +0.048

**Robustez** (informativa, no decide): costos ×1.5 → -0.037 [-0.100, +0.026] · sin las 10 mejores → -0.083 [-0.136, -0.030]

| Tramo | n | avgR neto |
|---|---|---|
| 2023-01-07 → 2023-09-10 | 203 | +0.002 |
| 2023-09-12 → 2024-05-11 | 202 | -0.042 |
| 2024-05-11 → 2024-12-27 | 202 | -0.032 |
| 2024-12-28 → 2025-09-08 | 202 | -0.049 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000BONKUSDT | 6 | +0.137 | [-0.151, +0.426] |
| 1000FLOKIUSDT | 6 | -0.040 | [-0.700, +0.620] |
| 1000LUNCUSDT | 1 | -0.358 | — |
| 1000PEPEUSDT | 33 | +0.082 | [-0.235, +0.398] |
| 1000RATSUSDT | 1 | -1.014 | — |
| 1000SATSUSDT | 3 | +0.583 | [+0.193, +0.974] |
| 1000SHIBUSDT | 15 | -0.264 | [-0.618, +0.090] |
| 1MBABYDOGEUSDT | 2 | +0.349 | [+0.123, +0.576] |
| AAVEUSDT | 6 | +0.183 | [-0.397, +0.763] |
| ADAUSDT | 45 | -0.042 | [-0.337, +0.252] |
| APEUSDT | 2 | -0.936 | [-1.220, -0.651] |
| APTUSDT | 14 | +0.136 | [-0.227, +0.499] |
| ARBUSDT | 11 | -0.085 | [-0.556, +0.385] |
| ARKUSDT | 1 | -0.178 | — |
| ARPAUSDT | 2 | +0.476 | [-0.105, +1.058] |
| AUCTIONUSDT | 1 | -0.180 | — |
| AVAXUSDT | 28 | +0.126 | [-0.166, +0.418] |
| AXSUSDT | 3 | -0.770 | [-1.020, -0.520] |
| BAKEUSDT | 1 | -0.062 | — |
| BCHUSDT | 13 | +0.132 | [-0.381, +0.644] |
| BIGTIMEUSDT | 2 | -0.059 | [-0.572, +0.454] |
| BLURUSDT | 1 | +0.236 | — |
| BLZUSDT | 5 | -0.198 | [-0.677, +0.281] |
| BNBUSDT | 48 | -0.142 | [-0.352, +0.068] |
| BNTUSDT | 2 | -0.153 | [-0.720, +0.414] |
| BNXUSDT | 4 | +1.993 | [-1.732, +5.718] |
| BOMEUSDT | 9 | -0.164 | [-0.872, +0.544] |
| BTCUSDT | 54 | +0.108 | [-0.128, +0.344] |
| CFXUSDT | 8 | -0.355 | [-0.866, +0.156] |
| CKBUSDT | 4 | +0.062 | [-0.804, +0.927] |
| COMPUSDT | 2 | -0.140 | [-0.279, -0.001] |
| CRVUSDT | 5 | +0.122 | [-0.697, +0.941] |
| CTSIUSDT | 3 | +0.486 | [-0.090, +1.062] |
| DOGEUSDT | 42 | -0.072 | [-0.323, +0.179] |
| DOTUSDT | 1 | -0.703 | — |
| DYDXUSDT | 8 | -0.250 | [-0.645, +0.146] |
| ENAUSDT | 13 | -0.138 | [-0.761, +0.486] |
| EOSUSDT | 2 | -0.625 | [-1.394, +0.145] |
| ETCUSDT | 6 | -0.556 | [-0.856, -0.256] |
| ETHFIUSDT | 2 | +0.140 | [-1.098, +1.379] |
| ETHUSDT | 37 | -0.085 | [-0.469, +0.300] |
| FARTCOINUSDT | 9 | -0.173 | [-0.690, +0.344] |
| FILUSDT | 14 | -0.105 | [-0.793, +0.583] |
| FLMUSDT | 1 | -0.768 | — |
| FRONTUSDT | 2 | +0.515 | [-0.117, +1.147] |
| FTMUSDT | 16 | +0.114 | [-0.344, +0.572] |
| GALAUSDT | 4 | -0.733 | [-1.179, -0.287] |
| GRTUSDT | 1 | +0.128 | — |
| HBARUSDT | 3 | -0.023 | [-0.646, +0.599] |
| HIGHUSDT | 1 | +0.583 | — |
| HYPERUSDT | 3 | +0.280 | [-0.389, +0.949] |
| INJUSDT | 7 | -0.006 | [-0.788, +0.776] |
| JASMYUSDT | 2 | -0.147 | [-1.861, +1.568] |
| JUPUSDT | 1 | -0.068 | — |
| KAITOUSDT | 2 | -0.650 | [-0.777, -0.523] |
| LAYERUSDT | 3 | -0.296 | [-0.401, -0.190] |
| LDOUSDT | 3 | -0.050 | [-1.037, +0.937] |
| LINAUSDT | 4 | -0.002 | [-0.290, +0.286] |
| LINKUSDT | 24 | -0.048 | [-0.452, +0.356] |
| LPTUSDT | 1 | +0.277 | — |
| LQTYUSDT | 2 | +0.031 | [-0.439, +0.501] |
| LTCUSDT | 16 | -0.114 | [-0.373, +0.144] |
| MANAUSDT | 1 | -0.664 | — |
| MASKUSDT | 7 | -0.284 | [-0.740, +0.171] |
| MATICUSDT | 10 | -0.593 | [-0.980, -0.207] |
| MEWUSDT | 1 | +0.265 | — |
| MKRUSDT | 3 | -0.288 | [-1.012, +0.436] |
| MOODENGUSDT | 2 | +0.058 | [-1.415, +1.531] |
| MYXUSDT | 1 | -1.010 | — |
| NEARUSDT | 4 | -0.358 | [-1.059, +0.343] |
| NEIROUSDT | 3 | -0.403 | [-1.616, +0.810] |
| NMRUSDT | 1 | -1.009 | — |
| NOTUSDT | 6 | +0.355 | [-0.163, +0.872] |
| OCEANUSDT | 1 | +1.794 | — |
| OMUSDT | 3 | +0.016 | [-0.217, +0.250] |
| ONDOUSDT | 4 | -0.462 | [-0.866, -0.057] |
| ONGUSDT | 2 | -0.079 | [-0.205, +0.047] |
| OPUSDT | 17 | -0.142 | [-0.439, +0.155] |
| ORDIUSDT | 7 | +0.612 | [-0.126, +1.351] |
| PENGUUSDT | 1 | -0.460 | — |
| PEOPLEUSDT | 6 | -0.184 | [-0.560, +0.193] |
| PERPUSDT | 2 | +0.028 | [-0.368, +0.424] |
| PNUTUSDT | 7 | +0.327 | [-0.229, +0.883] |
| POPCATUSDT | 1 | +0.946 | — |
| RAREUSDT | 1 | -0.210 | — |
| REEFUSDT | 1 | +0.362 | — |
| RNDRUSDT | 1 | +0.841 | — |
| RUNEUSDT | 4 | -0.330 | [-0.999, +0.339] |
| SEIUSDT | 1 | -0.640 | — |
| SOLUSDT | 30 | +0.113 | [-0.170, +0.395] |
| STMXUSDT | 4 | -0.241 | [-0.842, +0.360] |
| SUIUSDT | 20 | -0.133 | [-0.489, +0.224] |
| SUSHIUSDT | 2 | +0.621 | [+0.568, +0.674] |
| SXPUSDT | 1 | -0.992 | — |
| TIAUSDT | 7 | -0.561 | [-1.088, -0.033] |
| TOMOUSDT | 4 | +0.193 | [-0.415, +0.801] |
| TRBUSDT | 7 | +0.385 | [-0.607, +1.378] |
| TRUMPUSDT | 2 | -0.284 | [-0.879, +0.311] |
| TURBOUSDT | 1 | +0.147 | — |
| UNFIUSDT | 1 | -1.006 | — |
| UXLINKUSDT | 2 | -0.105 | [-0.113, -0.097] |
| VIRTUALUSDT | 2 | -0.013 | [-0.418, +0.393] |
| VOXELUSDT | 1 | -0.741 | — |
| WAVESUSDT | 3 | +0.745 | [-0.794, +2.283] |
| WIFUSDT | 20 | -0.188 | [-0.623, +0.248] |
| WLDUSDT | 13 | -0.041 | [-0.408, +0.325] |
| XLMUSDT | 3 | +0.410 | [+0.004, +0.815] |
| XRPUSDT | 17 | +0.324 | [-0.523, +1.171] |

66 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
