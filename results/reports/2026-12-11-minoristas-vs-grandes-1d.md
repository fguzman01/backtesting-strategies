# 2026-12-11-minoristas-vs-grandes-1d — RECHAZADA

- **Estrategia:** `minoristas_vs_grandes` {"ventana": 30, "pct_alto": 0.9, "pct_medio": 0.5, "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · dinámico: los 20 más operados de cada mes, incluidos los retirados (192 símbolos en total)
- **Evaluada:** 2026-12-11T07:22:55+00:00 · commit `edc48e9`

## Hipótesis

Mecanismo: cuando las cuentas minoristas (count_long_short_ratio, todas las cuentas) se amontonan de un lado y los traders grandes por tamaño de posición (sum_toptrader_long_short_ratio) no las acompañan, el lado minorista es el desinformado: pierde el minorista apalancado que entra tarde y paga el spread, y lo gana la contraparte más informada. No se arbitra solo porque el amontonamiento se sostiene con apalancamiento y el dato es ruidoso.
Regla, UNA sola configuración fijada antes de correr (la de la idea 29, no sale de datos): en el cierre diario (00:00 UTC) de cada símbolo del top 20 dinámico con métricas, pG = fracción de los 30 cierres ANTERIORES con count_long_short_ratio <= al de hoy, y pT = lo mismo con sum_toptrader_long_short_ratio (la vela actual no entra en su propia referencia). CORTO si pG >= 0.90 y pT <= 0.50; LARGO si pG <= 0.10 y pT >= 0.50. Entrada en la apertura siguiente, stop 2 ATR(14) de 1d, sin objetivo ni trailing, tope 7 velas diarias, una posición por símbolo, cupo 3 por dirección. Costos 0.1 % por lado (comisión + deslizamiento) y funding. No se prueban 80/95, otras ventanas, otros stops ni el sentido inverso. Métricas con `metricas_alineadas`: la vela recibe la última foto con create_time <= su cierre. Los símbolos sin métricas (incluidos retirados antiguos) quedan fuera; ventana desde 2021-12 (inicio de la historia de métricas que baja `bt.data`).
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla y los mismos parámetros.
Riesgos declarados: (1) evidencia C: sin estudio directo; (2) si la señal resulta ser sólo amontonamiento minorista, el pariente rechazado (contrarian por funding, idea 7: el amontonamiento CONTINÚA) predice que falla; (3) `create_time` como momento de la foto y la cadencia de 5 min siguen sin confirmar (#140): si create_time fuera posterior a la foto, la alineación es más conservadora, no menos; si fuera anterior, habría look-ahead leve; el resultado se lee con esa reserva; (4) mes alcista: el control nulo debe pasar en el mismo mes; (5) las entradas se agrupan en días de estrés de todo el mercado, el IC de ±2 EE es optimista; (6) corto sesgado a mercados alcistas con funding positivo.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 300 | 611 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | +0.078 [-0.043, +0.199] | ❌ |
| ajustado por 1 prueba(s) de la familia: avgR − 1.96 EE > 0 | +0.078 − 1.96×0.060 = -0.040 | ❌ |
| concluyente (muestra, modelos, tramos) | los tramos no coinciden en signo (2023-01-14:+0.05R 2023-09-07:+0.02R 2024-04-28:-0.06R 2025-01-08:+0.30R): depende del régimen; la dispersión entre tramos (0.36R) supera el doble del avgR (0.078R) | ❌ |
| tramos positivos ≥ 3 | 3/4 | ✅ |
| supera el percentil 95 del control nulo | +0.078 vs p95 +0.061 | ✅ |
| alcance: duración mediana ≤ 14 días | 7.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (+0.078 [-0.043, +0.199]); desarrollo: falla «ajustado por 1 prueba(s) de la familia: avgR − 1.96 EE > 0» (+0.078 − 1.96×0.060 = -0.040); desarrollo: falla «concluyente (muestra, modelos, tramos)» (los tramos no coinciden en signo (2023-01-14:+0.05R 2023-09-07:+0.02R 2024-04-28:-0.06R 2025-01-08:+0.30R): depende del régimen; la dispersión entre tramos (0.36R) supera el doble del avgR (0.078R))

## Ficha

- **Nivel:** —
- **Pruebas en la familia `posicionamiento`:** 1 (esta incluida)
- **Holdout contaminado:** no
- **Pre-registro:** commit `edc48e9` del 2026-12-11T06:40:43Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -22.69 R

## Desarrollo

Ventana 2021-12-01 → 2025-09-08 · n=611 · avgR neto +0.078 [-0.043, +0.199] · bruto +0.095 · acierto 49% · duración mediana 7.0 días

Control nulo: media -0.011, p95 +0.061

**Robustez** (informativa, no decide): costos ×1.5 → +0.071 [-0.050, +0.192] · sin las 10 mejores → -0.036 [-0.096, +0.023]

| Tramo | n | avgR neto |
|---|---|---|
| 2023-01-14 → 2023-09-07 | 153 | +0.049 |
| 2023-09-07 → 2024-04-23 | 153 | +0.025 |
| 2024-04-28 → 2025-01-08 | 153 | -0.060 |
| 2025-01-08 → 2025-09-08 | 152 | +0.300 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000BONKUSDT | 6 | +0.035 | [-0.442, +0.512] |
| 1000FLOKIUSDT | 6 | +0.273 | [-0.188, +0.734] |
| 1000LUNCUSDT | 1 | +0.665 | — |
| 1000PEPEUSDT | 21 | +0.358 | [-0.277, +0.994] |
| 1000SATSUSDT | 4 | -0.239 | [-0.796, +0.317] |
| 1000SHIBUSDT | 5 | -0.032 | [-0.737, +0.673] |
| 1MBABYDOGEUSDT | 2 | +0.810 | [-0.338, +1.959] |
| AAVEUSDT | 6 | +0.320 | [-0.324, +0.964] |
| ADAUSDT | 23 | +0.178 | [-0.317, +0.672] |
| APTUSDT | 6 | -0.110 | [-0.472, +0.251] |
| ARBUSDT | 13 | -0.321 | [-0.620, -0.021] |
| ARKUSDT | 3 | +0.224 | [-0.262, +0.711] |
| AVAXUSDT | 20 | -0.253 | [-0.576, +0.070] |
| AXSUSDT | 5 | -0.260 | [-0.832, +0.313] |
| BAKEUSDT | 1 | +0.732 | — |
| BCHUSDT | 10 | -0.016 | [-0.509, +0.476] |
| BLURUSDT | 2 | +0.028 | [-0.858, +0.914] |
| BNBUSDT | 29 | -0.118 | [-0.409, +0.173] |
| BNXUSDT | 2 | +3.099 | [-5.081, +11.279] |
| BOMEUSDT | 3 | -0.455 | [-1.567, +0.656] |
| BTCUSDT | 40 | +0.050 | [-0.244, +0.344] |
| CFXUSDT | 7 | +0.029 | [-0.581, +0.639] |
| CHZUSDT | 1 | +0.083 | — |
| CKBUSDT | 1 | +0.150 | — |
| COMPUSDT | 1 | -0.175 | — |
| CRVUSDT | 4 | +0.667 | [+0.237, +1.097] |
| CTSIUSDT | 3 | -0.278 | [-1.199, +0.642] |
| DOGEUSDT | 34 | +0.117 | [-0.140, +0.373] |
| DOTUSDT | 2 | +0.571 | [-0.269, +1.410] |
| DYDXUSDT | 5 | -0.464 | [-0.954, +0.026] |
| ENAUSDT | 13 | -0.340 | [-0.659, -0.022] |
| ENSUSDT | 2 | -0.651 | [-1.364, +0.063] |
| EOSUSDT | 3 | +0.692 | [+0.053, +1.330] |
| ETCUSDT | 3 | -0.300 | [-1.015, +0.415] |
| ETHFIUSDT | 3 | -0.401 | [-1.031, +0.229] |
| ETHUSDT | 23 | +0.099 | [-0.207, +0.404] |
| FARTCOINUSDT | 7 | +0.276 | [-0.085, +0.636] |
| FETUSDT | 2 | -0.410 | [-0.703, -0.116] |
| FILUSDT | 4 | -0.415 | [-0.893, +0.063] |
| FLMUSDT | 1 | +0.577 | — |
| FTMUSDT | 5 | +0.360 | [-0.387, +1.107] |
| GALAUSDT | 5 | -0.351 | [-0.923, +0.221] |
| GMTUSDT | 1 | -0.978 | — |
| GRTUSDT | 1 | +0.093 | — |
| HBARUSDT | 1 | -0.549 | — |
| HYPERUSDT | 2 | -0.361 | [-0.541, -0.180] |
| HYPEUSDT | 1 | -0.993 | — |
| INJUSDT | 4 | +0.057 | [-0.675, +0.790] |
| JASMYUSDT | 2 | -0.508 | [-1.526, +0.510] |
| LAYERUSDT | 1 | +1.087 | — |
| LDOUSDT | 5 | -0.130 | [-0.560, +0.301] |
| LINAUSDT | 1 | +0.133 | — |
| LINKUSDT | 15 | +0.135 | [-0.227, +0.497] |
| LPTUSDT | 1 | +0.095 | — |
| LQTYUSDT | 3 | +0.111 | [-0.125, +0.346] |
| LTCUSDT | 14 | -0.182 | [-0.488, +0.123] |
| MASKUSDT | 4 | +0.125 | [-0.369, +0.619] |
| MATICUSDT | 14 | +0.069 | [-0.222, +0.361] |
| MEWUSDT | 2 | +0.197 | [+0.014, +0.381] |
| MKRUSDT | 1 | -0.649 | — |
| MTLUSDT | 2 | -0.179 | [-0.748, +0.389] |
| MYXUSDT | 1 | +29.202 | — |
| NEARUSDT | 4 | +0.593 | [+0.353, +0.832] |
| NEIROUSDT | 5 | +0.156 | [-0.477, +0.788] |
| NMRUSDT | 2 | -1.014 | [-1.025, -1.003] |
| NOTUSDT | 4 | +0.196 | [-0.278, +0.670] |
| OMUSDT | 1 | +0.480 | — |
| ONDOUSDT | 3 | -0.175 | [-0.397, +0.047] |
| OPUSDT | 12 | -0.072 | [-0.416, +0.271] |
| ORDIUSDT | 8 | -0.535 | [-1.036, -0.035] |
| PEOPLEUSDT | 4 | -0.670 | [-1.101, -0.240] |
| PERPUSDT | 1 | -0.512 | — |
| PNUTUSDT | 4 | +0.027 | [-0.319, +0.372] |
| POPCATUSDT | 1 | +0.844 | — |
| PUMPUSDT | 2 | +0.210 | [+0.167, +0.253] |
| RAREUSDT | 1 | +0.170 | — |
| RNDRUSDT | 2 | -0.495 | [-1.524, +0.534] |
| RUNEUSDT | 3 | -0.230 | [-1.057, +0.596] |
| SEIUSDT | 2 | -0.661 | [-1.343, +0.022] |
| SOLUSDT | 25 | -0.061 | [-0.406, +0.285] |
| STMXUSDT | 1 | -0.982 | — |
| STORJUSDT | 1 | +0.124 | — |
| SUIUSDT | 15 | -0.193 | [-0.545, +0.159] |
| SXPUSDT | 1 | -0.140 | — |
| TIAUSDT | 5 | -0.125 | [-0.516, +0.266] |
| TOMOUSDT | 5 | +0.137 | [-0.143, +0.418] |
| TRBUSDT | 9 | +0.587 | [-0.524, +1.698] |
| TRUMPUSDT | 6 | +0.872 | [-0.435, +2.179] |
| TURBOUSDT | 1 | +0.147 | — |
| UNFIUSDT | 2 | -1.008 | [-1.020, -0.996] |
| UNIUSDT | 1 | -0.314 | — |
| VIRTUALUSDT | 1 | +0.036 | — |
| WAVESUSDT | 2 | +0.012 | [-0.185, +0.209] |
| WIFUSDT | 14 | -0.318 | [-0.727, +0.090] |
| WLDUSDT | 16 | -0.027 | [-0.436, +0.381] |
| XLMUSDT | 3 | +0.114 | [-0.568, +0.797] |
| XRPUSDT | 31 | +0.614 | [+0.050, +1.178] |

77 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
