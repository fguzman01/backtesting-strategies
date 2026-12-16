# 2026-12-16-liquidacion-agotada-1d — RECHAZADA

- **Estrategia:** `liquidacion_agotada` {"ventana": 30, "pct": 0.1, "mov_atr": 1.0, "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · dinámico: los 20 más operados de cada mes, incluidos los retirados (192 símbolos en total)
- **Evaluada:** 2026-12-16T07:14:02+00:00 · commit `a14fa3e+cambios`

## Hipótesis

Mecanismo: un movimiento de >= 1 ATR en el que el open interest cae con fuerza lo hacen posiciones que se cierran por liquidación o por stop, no opiniones nuevas: el vendedor (o comprador) es forzado y no elige precio. Cuando la cascada termina no queda más oferta forzada y el precio revierte parcialmente en 1–3 días. Pierde el que ejecuta a ciegas en la cascada; gana quien provee liquidez después. No se arbitra solo porque durante la cascada la liquidez desaparece y quien compra la caída enfrenta riesgo de cuchillo cayendo.
Regla, UNA sola configuración fijada antes de correr (la de la idea 36, no sale de datos): en el cierre diario (00:00 UTC) de cada símbolo del top 20 dinámico con métricas, dOI = log(sum_open_interest de la última foto del cierre / la del cierre anterior), en unidades del activo (no en dólares), y pO = fracción de los 30 valores ANTERIORES de dOI que son <= al de hoy (la vela actual no entra en su propia referencia; la ventana de 30 tiene que estar completa). Si pO <= 0.10 y close − open <= −1 ATR(14) diario: LARGO; si pO <= 0.10 y close − open >= +1 ATR(14): CORTO. (El movimiento se mide en precio y en ATR, que es el retorno del día expresado en ATR; no hay umbral en % aparte.) Entrada en la apertura siguiente, stop 2 ATR(14) de 1d, sin objetivo ni trailing, tope 3 velas diarias, una posición por símbolo, cupo 3 por dirección. Costos 0.1 % por lado (comisión + deslizamiento) y funding. No se prueban otros percentiles, ventanas, umbrales de ATR, open interest en dólares, topes ni stops.
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla y los mismos parámetros. Ventana desde 2021-12 (inicio de la historia de métricas que baja `bt.data`); los símbolos sin métricas quedan fuera. `n_minimo` 150 (por encima del 100 de la plantilla, por debajo del 300 de las otras etapas 1) porque el evento exige dos condiciones a la vez y es raro; si `n` < 150 es NO_CONCLUYENTE, no se afloja nada más.
Riesgos declarados: (1) la caída del OI puede ser rezagada (la foto del cierre ya incluye parte del rebote) o no ser liquidación sino cierre voluntario; (2) la idea 8 (reversión de salto con volumen anómalo, 1h, −0.185) fue negativa: si esto sale negativo se cierra «reversión tras desapalancamiento»; (3) las entradas se agrupan en días de estrés de todo el mercado: el IC de ±2 EE es optimista; el control nulo del mismo mes es el contrapeso; (4) `create_time` como momento de la foto sigue sin confirmar (#140): si fuera anterior a la foto habría look-ahead leve; el resultado se lee con esa reserva; (5) tope de 3 velas con stop de 2 ATR: la mediana de duración tiene que quedar <= 14 días (queda <= 3 por construcción).

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 150 | 305 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | -0.073 [-0.140, -0.005] | ❌ |
| ajustado por 8 prueba(s) de la familia: avgR − 2.73 EE > 0 | -0.073 − 2.73×0.034 = -0.164 | ❌ |
| concluyente (muestra, modelos, tramos) | sí | ✅ |
| tramos positivos ≥ 3 | 0/4 | ❌ |
| supera el percentil 95 del control nulo | -0.073 vs p95 +0.044 | ❌ |
| alcance: duración mediana ≤ 14 días | 3.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (-0.073 [-0.140, -0.005]); desarrollo: falla «ajustado por 8 prueba(s) de la familia: avgR − 2.73 EE > 0» (-0.073 − 2.73×0.034 = -0.164); desarrollo: falla «tramos positivos ≥ 3» (0/4); desarrollo: falla «supera el percentil 95 del control nulo» (-0.073 vs p95 +0.044)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `reversion`:** 8 (esta incluida; 6 medidas fuera de este repo)
  - `2026-11-03-reversion-salto-liquidaciones-1h`: RECHAZADA, desarrollo -0.185
- **Holdout contaminado:** no
- **Pre-registro:** commit `a14fa3e` del 2026-12-16T06:41:56Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -27.88 R

## Desarrollo

Ventana 2021-12-01 → 2025-09-08 · n=305 · avgR neto -0.073 [-0.140, -0.005] · bruto -0.057 · acierto 47% · duración mediana 3.0 días

Control nulo: media -0.014, p95 +0.044

**Robustez** (informativa, no decide): costos ×1.5 → -0.080 [-0.147, -0.013] · sin las 10 mejores → -0.114 [-0.178, -0.050]

| Tramo | n | avgR neto |
|---|---|---|
| 2022-01-18 → 2022-11-21 | 77 | -0.128 |
| 2022-12-17 → 2023-10-02 | 76 | -0.048 |
| 2023-10-02 → 2024-07-08 | 76 | -0.107 |
| 2024-07-26 → 2025-09-08 | 76 | -0.006 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000BONKUSDT | 1 | -0.103 | — |
| 1000FLOKIUSDT | 3 | -0.513 | [-1.008, -0.017] |
| 1000LUNCUSDT | 1 | +0.096 | — |
| 1000PEPEUSDT | 11 | +0.009 | [-0.432, +0.450] |
| 1000SATSUSDT | 2 | -0.395 | [-1.620, +0.830] |
| 1000SHIBUSDT | 12 | -0.005 | [-0.207, +0.198] |
| AAVEUSDT | 2 | +0.522 | [+0.094, +0.950] |
| ADAUSDT | 20 | -0.124 | [-0.421, +0.174] |
| APEUSDT | 2 | +0.048 | [-0.008, +0.105] |
| APTUSDT | 5 | -0.290 | [-0.726, +0.146] |
| ARBUSDT | 6 | -0.231 | [-0.737, +0.276] |
| ARPAUSDT | 1 | +0.308 | — |
| ATOMUSDT | 4 | -0.283 | [-1.212, +0.646] |
| AVAXUSDT | 9 | +0.108 | [-0.285, +0.501] |
| AXSUSDT | 3 | +0.004 | [-0.160, +0.169] |
| BCHUSDT | 6 | -0.017 | [-0.468, +0.434] |
| BIGTIMEUSDT | 1 | -0.075 | — |
| BLZUSDT | 1 | -1.010 | — |
| BNBUSDT | 24 | -0.036 | [-0.268, +0.196] |
| BNTUSDT | 1 | -0.197 | — |
| BNXUSDT | 3 | +0.109 | [-0.463, +0.682] |
| BTCUSDT | 33 | +0.037 | [-0.166, +0.240] |
| CFXUSDT | 1 | +0.066 | — |
| CHZUSDT | 2 | -0.595 | [-1.419, +0.229] |
| CRVUSDT | 1 | +0.111 | — |
| DOGEUSDT | 19 | -0.106 | [-0.363, +0.151] |
| DOTUSDT | 5 | +0.059 | [-0.594, +0.712] |
| DYDXUSDT | 1 | -0.066 | — |
| ENAUSDT | 3 | -0.230 | [-1.465, +1.005] |
| EOSUSDT | 3 | -0.012 | [-1.116, +1.092] |
| ETCUSDT | 5 | +0.357 | [-0.010, +0.724] |
| ETHUSDT | 24 | -0.029 | [-0.297, +0.239] |
| FARTCOINUSDT | 1 | -0.352 | — |
| FILUSDT | 3 | -0.041 | [-0.566, +0.484] |
| FTMUSDT | 2 | +0.058 | [-0.777, +0.893] |
| GALAUSDT | 4 | +0.095 | [-0.215, +0.405] |
| GMTUSDT | 3 | -0.566 | [-1.450, +0.319] |
| INJUSDT | 1 | -0.107 | — |
| LINKUSDT | 8 | -0.085 | [-0.577, +0.408] |
| LQTYUSDT | 1 | -0.075 | — |
| LTCUSDT | 4 | +0.184 | [-0.251, +0.618] |
| MASKUSDT | 1 | -0.222 | — |
| MATICUSDT | 6 | -0.127 | [-0.595, +0.340] |
| MOODENGUSDT | 1 | +0.401 | — |
| MYXUSDT | 1 | -1.010 | — |
| NEARUSDT | 1 | +0.288 | — |
| OPUSDT | 3 | -0.250 | [-0.435, -0.065] |
| ORDIUSDT | 2 | +0.357 | [-0.363, +1.078] |
| POPCATUSDT | 1 | +0.448 | — |
| REEFUSDT | 1 | -1.004 | — |
| SEIUSDT | 1 | -0.335 | — |
| SOLUSDT | 8 | -0.347 | [-0.685, -0.009] |
| STMXUSDT | 1 | -0.045 | — |
| STORJUSDT | 1 | -1.009 | — |
| SUIUSDT | 5 | -0.317 | [-0.995, +0.362] |
| TIAUSDT | 1 | +0.335 | — |
| TRBUSDT | 3 | -0.486 | [-2.116, +1.144] |
| TRXUSDT | 1 | -0.091 | — |
| UNFIUSDT | 3 | +0.105 | [-1.211, +1.421] |
| UNIUSDT | 1 | +0.062 | — |
| VIRTUALUSDT | 1 | -0.036 | — |
| WAVESUSDT | 1 | -1.020 | — |
| WIFUSDT | 4 | -0.092 | [-0.417, +0.233] |
| WLDUSDT | 2 | +0.261 | [-0.318, +0.839] |
| XRPUSDT | 12 | -0.121 | [-0.458, +0.216] |
| ZILUSDT | 1 | -0.053 | — |

108 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
