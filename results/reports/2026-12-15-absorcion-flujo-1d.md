# 2026-12-15-absorcion-flujo-1d — RECHAZADA

- **Estrategia:** `absorcion_flujo` {"ventana": 30, "pct": 0.9, "min_filas": 144, "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · dinámico: los 20 más operados de cada mes, incluidos los retirados (192 símbolos en total)
- **Evaluada:** 2026-12-15T07:21:40+00:00 · commit `5adaa23`

## Hipótesis

Mecanismo: si los tomadores venden con una agresividad extrema y aun así el precio no baja, del otro lado hay compradores pasivos grandes (órdenes límite) absorbiendo: suelen ser los informados o los que acumulan con paciencia. Pierde el que ejecuta con urgencia (paga el spread); cuando la venta se agota, el precio sube sin la oferta que lo frenaba. Simétrico para la compra agresiva. No se arbitra solo porque el absorbente no quiere mover el precio y el dato agregado del día no se ve en el gráfico.
Regla, UNA sola configuración fijada antes de correr (la de la idea 30, no sale de datos): en el cierre diario (00:00 UTC) de cada símbolo del top 20 dinámico con métricas, F = media de log(sum_taker_long_short_vol_ratio) de las filas de métricas con create_time en (cierre − 24 h, cierre] (todas las del día, no sólo la última; `universo.datos: [metricas_dia]`). Sólo vale el día con al menos 144 filas (la mitad de las 288 esperadas; un día con menos se DESCARTA, no se rellena). pF = fracción de los 30 cierres ANTERIORES con F <= al de hoy (la vela actual no entra en su propia referencia; la ventana de 30 tiene que estar completa). LARGO si pF <= 0.10 y el retorno del día (cierre/apertura − 1) es >= 0; CORTO si pF >= 0.90 y el retorno del día es <= 0. Entrada en la apertura siguiente, stop 2 ATR(14) de 1d, sin objetivo ni trailing, tope 7 velas diarias, una posición por símbolo, cupo 3 por dirección. Costos 0.1 % por lado (comisión + deslizamiento) y funding. No se prueban otros percentiles, ventanas, mínimos de filas, stops ni el sentido inverso (continuación del flujo).
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla y los mismos parámetros. Ventana desde 2021-12 (inicio de la historia de métricas que baja `bt.data`); los símbolos sin métricas quedan fuera.
Riesgos declarados: (1) evidencia C: sin estudio directo; el único a 15m del flujo apunta a reversión del flujo (Kitron & Wengrowicz), compatible con esto pero a otra escala; (2) la razón de tomadores viene cada 5 min con huecos (`datos.md`): por eso el mínimo de 144 filas fijado de antemano; (3) «retorno >= 0» con venta extrema es un filtro débil (la mitad de los días lo cumple), la señal real es el percentil; con empates (flujo constante) el percentil vale 1, lo que sólo pasa con datos degenerados; (4) las entradas se agrupan en días de estrés de todo el mercado: el IC de ±2 EE es optimista; el control nulo del mismo mes es el contrapeso; (5) `create_time` como momento de la foto sigue sin confirmar (#140): si fuera anterior a la foto habría look-ahead leve, y el resultado se lee con esa reserva.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 300 | 764 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | -0.013 [-0.105, +0.079] | ❌ |
| ajustado por 2 prueba(s) de la familia: avgR − 2.24 EE > 0 | -0.013 − 2.24×0.046 = -0.116 | ❌ |
| concluyente (muestra, modelos, tramos) | los tramos no coinciden en signo (2022-06-10:-0.02R 2023-05-18:-0.07R 2024-02-16:-0.03R 2024-12-04:+0.06R): depende del régimen; la dispersión entre tramos (0.13R) supera el doble del avgR (-0.013R) | ❌ |
| tramos positivos ≥ 3 | 1/4 | ❌ |
| supera el percentil 95 del control nulo | -0.013 vs p95 +0.048 | ❌ |
| alcance: duración mediana ≤ 14 días | 7.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (-0.013 [-0.105, +0.079]); desarrollo: falla «ajustado por 2 prueba(s) de la familia: avgR − 2.24 EE > 0» (-0.013 − 2.24×0.046 = -0.116); desarrollo: falla «concluyente (muestra, modelos, tramos)» (los tramos no coinciden en signo (2022-06-10:-0.02R 2023-05-18:-0.07R 2024-02-16:-0.03R 2024-12-04:+0.06R): depende del régimen; la dispersión entre tramos (0.13R) supera el doble del avgR (-0.013R)); desarrollo: falla «tramos positivos ≥ 3» (1/4); desarrollo: falla «supera el percentil 95 del control nulo» (-0.013 vs p95 +0.048)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `posicionamiento`:** 2 (esta incluida)
  - `2026-12-11-minoristas-vs-grandes-1d`: RECHAZADA, desarrollo +0.078
- **Holdout contaminado:** no
- **Pre-registro:** commit `5adaa23` del 2026-12-15T06:41:47Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -39.75 R

## Desarrollo

Ventana 2021-12-01 → 2025-09-08 · n=764 · avgR neto -0.013 [-0.105, +0.079] · bruto +0.003 · acierto 45% · duración mediana 7.0 días

Control nulo: media -0.015, p95 +0.048

**Robustez** (informativa, no decide): costos ×1.5 → -0.020 [-0.112, +0.072] · sin las 10 mejores → -0.084 [-0.133, -0.035]

| Tramo | n | avgR neto |
|---|---|---|
| 2022-06-10 → 2023-05-17 | 191 | -0.019 |
| 2023-05-18 → 2024-02-15 | 191 | -0.066 |
| 2024-02-16 → 2024-12-03 | 191 | -0.030 |
| 2024-12-04 → 2025-09-08 | 191 | +0.063 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000BONKUSDT | 3 | +0.281 | [-0.448, +1.009] |
| 1000FLOKIUSDT | 5 | -0.220 | [-1.210, +0.769] |
| 1000LUNCUSDT | 2 | -0.450 | [-1.591, +0.690] |
| 1000PEPEUSDT | 22 | -0.245 | [-0.500, +0.011] |
| 1000RATSUSDT | 2 | +0.594 | [-1.153, +2.340] |
| 1000SATSUSDT | 3 | -0.139 | [-1.031, +0.752] |
| 1000SHIBUSDT | 25 | -0.089 | [-0.320, +0.142] |
| 1MBABYDOGEUSDT | 1 | +0.762 | — |
| AAVEUSDT | 10 | -0.297 | [-0.669, +0.075] |
| ADAUSDT | 32 | -0.248 | [-0.455, -0.041] |
| APEUSDT | 10 | -0.078 | [-0.781, +0.624] |
| APTUSDT | 11 | -0.415 | [-0.791, -0.039] |
| ARBUSDT | 11 | +0.556 | [+0.176, +0.936] |
| ARKUSDT | 3 | -0.115 | [-0.277, +0.047] |
| ATOMUSDT | 2 | -0.542 | [-1.495, +0.411] |
| AUCTIONUSDT | 2 | +0.284 | [+0.156, +0.412] |
| AVAXUSDT | 22 | -0.138 | [-0.502, +0.225] |
| AXSUSDT | 5 | +0.036 | [-0.647, +0.719] |
| BAKEUSDT | 1 | -0.097 | — |
| BCHUSDT | 14 | +0.005 | [-0.334, +0.343] |
| BIGTIMEUSDT | 2 | -0.104 | [-0.718, +0.511] |
| BLURUSDT | 2 | -0.189 | [-0.622, +0.244] |
| BLZUSDT | 1 | +0.637 | — |
| BNBUSDT | 45 | -0.081 | [-0.278, +0.116] |
| BNTUSDT | 2 | +2.209 | [-2.270, +6.688] |
| BOMEUSDT | 8 | +0.115 | [-0.450, +0.679] |
| BTCUSDT | 34 | -0.152 | [-0.405, +0.101] |
| CFXUSDT | 4 | -0.113 | [-0.738, +0.513] |
| CHZUSDT | 4 | +0.312 | [-0.309, +0.933] |
| CKBUSDT | 1 | -1.017 | — |
| COMPUSDT | 1 | +0.200 | — |
| CRVUSDT | 4 | +0.200 | [-0.249, +0.650] |
| CTSIUSDT | 2 | +0.511 | [+0.200, +0.822] |
| DOGEUSDT | 29 | +0.018 | [-0.294, +0.330] |
| DOTUSDT | 6 | -0.105 | [-0.518, +0.308] |
| DYDXUSDT | 9 | +0.676 | [-0.322, +1.675] |
| ENAUSDT | 8 | -0.112 | [-0.580, +0.356] |
| ENSUSDT | 2 | -0.040 | [-0.727, +0.646] |
| EOSUSDT | 2 | -0.072 | [-0.935, +0.791] |
| ETCUSDT | 12 | +0.149 | [-0.401, +0.699] |
| ETHFIUSDT | 1 | +0.878 | — |
| ETHUSDT | 37 | -0.118 | [-0.374, +0.139] |
| FARTCOINUSDT | 12 | -0.088 | [-0.409, +0.234] |
| FETUSDT | 1 | -0.556 | — |
| FILUSDT | 8 | +0.016 | [-0.521, +0.552] |
| FLMUSDT | 1 | -1.009 | — |
| FRONTUSDT | 1 | -0.552 | — |
| FTMUSDT | 9 | +0.030 | [-0.413, +0.473] |
| FUNUSDT | 1 | +1.100 | — |
| GALAUSDT | 5 | +0.113 | [-0.873, +1.099] |
| GMTUSDT | 9 | +0.068 | [-0.310, +0.446] |
| HBARUSDT | 2 | -0.750 | [-1.266, -0.234] |
| HNTUSDT | 1 | +0.124 | — |
| HYPERUSDT | 3 | -0.058 | [-0.411, +0.296] |
| HYPEUSDT | 1 | -0.812 | — |
| INJUSDT | 3 | +0.512 | [-0.793, +1.816] |
| JASMYUSDT | 1 | -0.110 | — |
| KAITOUSDT | 3 | -0.706 | [-1.190, -0.221] |
| KLAYUSDT | 2 | +0.207 | [+0.096, +0.319] |
| LAYERUSDT | 1 | -0.341 | — |
| LDOUSDT | 1 | +0.364 | — |
| LINAUSDT | 3 | -0.153 | [-1.016, +0.709] |
| LINKUSDT | 27 | -0.172 | [-0.437, +0.094] |
| LITUSDT | 1 | -0.041 | — |
| LPTUSDT | 2 | -0.640 | [-1.185, -0.094] |
| LQTYUSDT | 3 | -0.188 | [-0.568, +0.192] |
| LTCUSDT | 17 | +0.067 | [-0.280, +0.413] |
| MASKUSDT | 4 | -0.416 | [-1.225, +0.394] |
| MATICUSDT | 15 | -0.036 | [-0.450, +0.379] |
| MEWUSDT | 2 | +0.227 | [-0.395, +0.849] |
| MKRUSDT | 4 | -0.303 | [-1.186, +0.581] |
| MOODENGUSDT | 2 | -0.125 | [-0.205, -0.045] |
| MTLUSDT | 1 | +0.773 | — |
| MYXUSDT | 1 | +28.634 | — |
| NEARUSDT | 7 | +0.325 | [-0.302, +0.953] |
| NEIROUSDT | 5 | +0.229 | [-0.583, +1.042] |
| NEOUSDT | 1 | -0.420 | — |
| NOTUSDT | 3 | -0.506 | [-1.524, +0.511] |
| OCEANUSDT | 1 | -1.036 | — |
| OMUSDT | 2 | +0.267 | [-0.159, +0.693] |
| OPUSDT | 14 | -0.144 | [-0.521, +0.232] |
| ORDIUSDT | 15 | +0.020 | [-0.312, +0.353] |
| PENGUUSDT | 4 | -0.251 | [-0.810, +0.308] |
| PEOPLEUSDT | 5 | +0.586 | [+0.018, +1.155] |
| PERPUSDT | 1 | +0.498 | — |
| PNUTUSDT | 3 | +0.156 | [+0.071, +0.242] |
| RAREUSDT | 1 | -0.073 | — |
| REEFUSDT | 2 | +0.054 | [-0.130, +0.238] |
| RSRUSDT | 1 | -1.019 | — |
| RUNEUSDT | 3 | -0.658 | [-1.361, +0.045] |
| SANDUSDT | 1 | +0.983 | — |
| SEIUSDT | 4 | -0.372 | [-0.837, +0.093] |
| SOLUSDT | 28 | -0.142 | [-0.400, +0.116] |
| STMXUSDT | 2 | -0.532 | [-1.444, +0.379] |
| STORJUSDT | 2 | +0.129 | [-0.212, +0.469] |
| STXUSDT | 1 | -0.430 | — |
| SUIUSDT | 11 | -0.152 | [-0.562, +0.257] |
| SUSHIUSDT | 2 | +0.428 | [-0.229, +1.085] |
| SXPUSDT | 1 | +0.017 | — |
| TIAUSDT | 4 | +0.646 | [-0.022, +1.313] |
| TOMOUSDT | 6 | -0.234 | [-0.666, +0.199] |
| TONUSDT | 1 | +0.104 | — |
| TRBUSDT | 5 | +0.388 | [-0.453, +1.228] |
| TRUMPUSDT | 3 | -0.045 | [-1.046, +0.955] |
| TRXUSDT | 1 | +0.017 | — |
| TURBOUSDT | 1 | +0.119 | — |
| UNFIUSDT | 1 | -0.060 | — |
| UNIUSDT | 2 | +0.046 | [-0.775, +0.868] |
| UXLINKUSDT | 2 | -0.166 | [-1.536, +1.203] |
| VOXELUSDT | 1 | -0.049 | — |
| WAVESUSDT | 6 | +0.488 | [-0.153, +1.129] |
| WIFUSDT | 18 | -0.075 | [-0.367, +0.216] |
| WLDUSDT | 13 | +0.292 | [-0.275, +0.859] |
| XLMUSDT | 6 | -0.185 | [-0.716, +0.347] |
| XRPUSDT | 25 | -0.293 | [-0.526, -0.061] |

59 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
