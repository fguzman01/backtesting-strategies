# 2026-12-21-dominancia-btc-1d — RECHAZADA

- **Estrategia:** `dominancia_btc` {"ventana": 90, "pct": 0.9, "referencia": "BTCUSDT", "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · dinámico: los 20 más operados de cada mes, incluidos los retirados (208 símbolos en total)
- **Evaluada:** 2026-12-21T06:44:59+00:00 · commit `5de0677`

## Hipótesis

Mecanismo: cuando el dinero se refugia en BTC (su parte del volumen del top 20 se dispara), las alts, menos líquidas, pierden compradores marginales y siguen cayendo unos días, porque el que quiere salir de ellas lo hace de a poco. Pierde el que compra la alt «barata» durante la huida a calidad.
Regla, UNA sola configuración fijada antes de correr (la de la idea 43, no sale de datos): en el cierre diario (00:00 UTC) `D` = quote_volume de BTCUSDT / suma del quote_volume de los símbolos vigentes del top 20 dinámico de ese mes con vela ese día (BTC incluido). `pD` = fracción de los 90 valores ANTERIORES de `D` que son <= al de hoy (ventana completa). Si pD >= 0.90: CORTO a cada símbolo vigente excepto BTC (mínimo 4 alts con vela y ATR). Entrada en la apertura siguiente, stop 2 ATR(14) de 1d de cada uno, sin objetivo ni trailing, tope 3 velas diarias, cupo 3 por dirección (con ~19 alts señaladas el mismo día, el motor aplica su orden fijo de símbolos; no es una elección sobre datos y se declara antes de correr). Sin señal si pD < 0.90. Sólo corto. No se prueban otros percentiles, ventanas, topes, stops ni el sentido inverso (largo de alts con dominancia baja). Costos 0.1 % por lado y funding. Etapa 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo desde 2020-04, sin mirar nunca el holdout; si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla.
Riesgos declarados: (1) evidencia C, mecanismo propio sin estudio directo; (2) las posiciones de un mismo día están muy correlacionadas (n efectivo mucho menor que n de operaciones): el IC de ±2 EE es optimista y se leen los tramos y el control nulo con cuidado; (3) el percentil 90 de 90 días es convención; si el mercado sube con BTC dominante, el corto pierde por deriva; (4) `quote_volume` de las velas 1d ya se usa en las ideas 40 y 41. `n_minimo` 150 fijado antes y NO se afloja: si el n medido queda por debajo es NO_CONCLUYENTE, no «sin edge».

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 150 | 392 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | -0.064 [-0.116, -0.012] | ❌ |
| ajustado por 2 prueba(s) de la familia: avgR − 2.24 EE > 0 | -0.064 − 2.24×0.026 = -0.122 | ❌ |
| concluyente (muestra, modelos, tramos) | sí | ✅ |
| tramos positivos ≥ 3 | 0/4 | ❌ |
| supera el percentil 95 del control nulo | -0.064 vs p95 +0.007 | ❌ |
| alcance: duración mediana ≤ 14 días | 3.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (-0.064 [-0.116, -0.012]); desarrollo: falla «ajustado por 2 prueba(s) de la familia: avgR − 2.24 EE > 0» (-0.064 − 2.24×0.026 = -0.122); desarrollo: falla «tramos positivos ≥ 3» (0/4); desarrollo: falla «supera el percentil 95 del control nulo» (-0.064 vs p95 +0.007)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `regimen_mercado`:** 2 (esta incluida)
  - `2026-12-15-alts-rezagadas-1d`: NO_CONCLUYENTE, desarrollo +0.300
- **Holdout contaminado:** no
- **Pre-registro:** commit `5de0677` del 2026-12-21T06:41:34Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -29.64 R

## Desarrollo

Ventana 2020-04-01 → 2025-09-08 · n=392 · avgR neto -0.064 [-0.116, -0.012] · bruto -0.055 · acierto 49% · duración mediana 3.0 días

Control nulo: media -0.053, p95 +0.007

**Robustez** (informativa, no decide): costos ×1.5 → -0.070 [-0.122, -0.018] · sin las 10 mejores → -0.095 [-0.144, -0.046]

| Tramo | n | avgR neto |
|---|---|---|
| 2020-10-09 → 2022-02-19 | 98 | -0.112 |
| 2022-02-19 → 2023-02-23 | 98 | -0.019 |
| 2023-02-23 → 2024-02-28 | 98 | -0.072 |
| 2024-02-28 → 2025-05-25 | 98 | -0.053 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000BONKUSDT | 5 | +0.041 | [-0.519, +0.602] |
| 1000FLOKIUSDT | 5 | -0.001 | [-0.330, +0.328] |
| 1000LUNCUSDT | 1 | -0.172 | — |
| 1000PEPEUSDT | 43 | -0.048 | [-0.223, +0.126] |
| 1000RATSUSDT | 3 | +0.152 | [-0.001, +0.306] |
| 1000SATSUSDT | 9 | +0.106 | [-0.301, +0.514] |
| 1000SHIBUSDT | 45 | -0.001 | [-0.120, +0.117] |
| 1MBABYDOGEUSDT | 1 | +0.130 | — |
| AAVEUSDT | 19 | -0.035 | [-0.275, +0.206] |
| ADAUSDT | 90 | -0.025 | [-0.131, +0.081] |
| ALGOUSDT | 2 | -0.032 | [-0.222, +0.157] |
| ALPACAUSDT | 1 | -0.026 | — |
| APEUSDT | 15 | -0.076 | [-0.307, +0.156] |
| APTUSDT | 13 | +0.038 | [-0.199, +0.274] |
| ARBUSDT | 12 | +0.048 | [-0.374, +0.469] |
| ARPAUSDT | 2 | -0.212 | [-0.436, +0.011] |
| ATOMUSDT | 26 | +0.044 | [-0.134, +0.222] |
| AVAXUSDT | 21 | -0.118 | [-0.315, +0.079] |
| AXSUSDT | 6 | -0.358 | [-0.949, +0.233] |
| BANDUSDT | 5 | -0.391 | [-0.774, -0.009] |
| BCHUSDT | 18 | -0.095 | [-0.346, +0.155] |
| BLZUSDT | 6 | -0.458 | [-0.992, +0.075] |
| BNBUSDT | 13 | -0.372 | [-0.674, -0.069] |
| BNXUSDT | 1 | +0.069 | — |
| BOMEUSDT | 1 | +0.311 | — |
| DOGEUSDT | 3 | -0.583 | [-1.447, +0.281] |
| DOTUSDT | 2 | -0.413 | [-1.605, +0.780] |
| DYDXUSDT | 2 | +0.264 | [-0.641, +1.168] |
| ETCUSDT | 2 | -0.991 | [-1.037, -0.945] |
| ETHUSDT | 1 | -1.023 | — |
| FILUSDT | 1 | -1.000 | — |
| FTMUSDT | 2 | -0.607 | [-1.418, +0.204] |
| LTCUSDT | 7 | -0.149 | [-0.591, +0.294] |
| MATICUSDT | 2 | +0.367 | [+0.107, +0.627] |
| MKRUSDT | 1 | +0.149 | — |
| SUIUSDT | 2 | +0.263 | [-0.276, +0.802] |
| TRXUSDT | 3 | +0.124 | [-0.091, +0.338] |
| XRPUSDT | 1 | -0.139 | — |

152 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
