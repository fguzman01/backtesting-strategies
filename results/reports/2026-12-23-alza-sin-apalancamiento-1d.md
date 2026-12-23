# 2026-12-23-alza-sin-apalancamiento-1d — RECHAZADA

- **Estrategia:** `alza_sin_apalancamiento` {"ventana": 30, "pct_bajo": 0.2, "pct_alto": 0.8, "salto_atr": 1.0, "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · dinámico: los 20 más operados de cada mes, incluidos los retirados (208 símbolos en total)
- **Evaluada:** 2026-12-23T06:51:45+00:00 · commit `b7bd394`

## Hipótesis

Mecanismo: la base (perpetuo − spot) mide quién empuja. Si el día sube fuerte y el perpetuo cotiza barato contra el spot, compró el spot (sin apalancamiento) y no hay largos apalancados que desarmar: el movimiento es más duradero. Si el día cae fuerte y la base sigue alta, los largos apalancados todavía pagan la prima y les falta liquidar: la caída tiene más recorrido. Pierde quien toma la otra pata sin leer la base.
Regla, UNA sola configuración fijada antes de correr (la de la idea 42, no sale de datos): en el cierre diario (00:00 UTC) de cada símbolo del top 20 dinámico, P = `premio_close` de la vela de 1d y pP = fracción de los 30 valores ANTERIORES de P que son <= al de hoy (la vela actual no entra en su propia referencia; ventana completa). LARGO si el retorno del día (close/open − 1) >= 1 ATR(14)/close y pP <= 0.20; CORTO si el retorno <= −1 ATR(14)/close y pP >= 0.80. Entrada en la apertura siguiente, stop 2 ATR(14) de 1d, sin objetivo ni trailing, tope 5 velas diarias, una posición por símbolo, cupo 3 por dirección. Costos 0.1 % por lado (comisión + deslizamiento) y funding. No se prueban otros percentiles, ventanas, saltos, stops ni topes, ni los sentidos inversos.
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla y los mismos parámetros. Ventana desde 2020-04; los símbolos sin `premio_close` fallan visiblemente o no operan, no se rellenan.
Riesgos declarados: (1) la 1.ª prueba de la base en la factory (2026-12-18-base-transversal-1d, corte transversal) no pasó el cribado: ésta es otra pregunta (condicional al salto del día y contra la propia historia del símbolo), pero comparte la variable; (2) en un día de alza fuerte la base suele subir, así que el lado largo (base baja) es un evento poco frecuente: puede quedar n chico (n_minimo 200); (3) las señales se agrupan en días de estrés de todo el mercado: el IC de ±2 EE es optimista, mirar tramos; (4) evidencia C/D, sin estudio publicado de esta señal.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 200 | 410 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | -0.004 [-0.090, +0.081] | ❌ |
| ajustado por 2 prueba(s) de la familia: avgR − 2.24 EE > 0 | -0.004 − 2.24×0.043 = -0.100 | ❌ |
| concluyente (muestra, modelos, tramos) | los tramos no coinciden en signo (2020-04-07:+0.00R 2021-04-17:+0.04R 2022-08-16:-0.03R 2024-01-11:-0.03R): depende del régimen; la dispersión entre tramos (0.06R) supera el doble del avgR (-0.004R) | ❌ |
| tramos positivos ≥ 3 | 2/4 | ❌ |
| supera el percentil 95 del control nulo | -0.004 vs p95 +0.081 | ❌ |
| alcance: duración mediana ≤ 14 días | 5.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (-0.004 [-0.090, +0.081]); desarrollo: falla «ajustado por 2 prueba(s) de la familia: avgR − 2.24 EE > 0» (-0.004 − 2.24×0.043 = -0.100); desarrollo: falla «concluyente (muestra, modelos, tramos)» (los tramos no coinciden en signo (2020-04-07:+0.00R 2021-04-17:+0.04R 2022-08-16:-0.03R 2024-01-11:-0.03R): depende del régimen; la dispersión entre tramos (0.06R) supera el doble del avgR (-0.004R)); desarrollo: falla «tramos positivos ≥ 3» (2/4); desarrollo: falla «supera el percentil 95 del control nulo» (-0.004 vs p95 +0.081)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `base_perpetuo_spot`:** 2 (esta incluida)
  - `2026-12-18-base-transversal-1d`: RECHAZADA, desarrollo -0.057
- **Holdout contaminado:** no
- **Pre-registro:** commit `b7bd394` del 2026-12-23T06:43:03Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -15.14 R

## Desarrollo

Ventana 2020-04-01 → 2025-09-08 · n=410 · avgR neto -0.004 [-0.090, +0.081] · bruto +0.005 · acierto 43% · duración mediana 5.0 días

Control nulo: media +0.009, p95 +0.081

**Robustez** (informativa, no decide): costos ×1.5 → -0.011 [-0.096, +0.074] · sin las 10 mejores → -0.088 [-0.151, -0.024]

| Tramo | n | avgR neto |
|---|---|---|
| 2020-04-07 → 2021-04-15 | 103 | +0.003 |
| 2021-04-17 → 2022-07-31 | 103 | +0.035 |
| 2022-08-16 → 2024-01-09 | 102 | -0.028 |
| 2024-01-11 → 2025-09-06 | 102 | -0.029 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000FLOKIUSDT | 2 | +0.406 | [+0.324, +0.488] |
| 1000LUNCUSDT | 1 | -0.486 | — |
| 1000PEPEUSDT | 5 | +0.158 | [-0.095, +0.412] |
| 1000SHIBUSDT | 9 | -0.359 | [-0.622, -0.096] |
| 1MBABYDOGEUSDT | 1 | +0.082 | — |
| AAVEUSDT | 2 | +0.033 | [-0.525, +0.591] |
| ADAUSDT | 29 | +0.163 | [-0.237, +0.563] |
| ALICEUSDT | 1 | -0.418 | — |
| APEUSDT | 2 | -1.015 | [-1.015, -1.014] |
| APTUSDT | 1 | +0.271 | — |
| ARBUSDT | 1 | -0.205 | — |
| ATOMUSDT | 5 | -0.341 | [-0.888, +0.205] |
| AVAXUSDT | 10 | +0.106 | [-0.218, +0.430] |
| AXSUSDT | 4 | -0.266 | [-0.555, +0.024] |
| BANDUSDT | 1 | +0.227 | — |
| BATUSDT | 3 | -0.669 | [-1.261, -0.077] |
| BCHUSDT | 7 | -0.143 | [-0.671, +0.385] |
| BELUSDT | 1 | -0.150 | — |
| BIOUSDT | 1 | -0.181 | — |
| BLZUSDT | 1 | +0.202 | — |
| BNBUSDT | 29 | +0.254 | [-0.146, +0.654] |
| BTCUSDT | 32 | +0.192 | [-0.052, +0.436] |
| CFXUSDT | 1 | -0.484 | — |
| CHZUSDT | 2 | -0.477 | [-1.595, +0.641] |
| COMPUSDT | 1 | -1.014 | — |
| CRVUSDT | 2 | +0.354 | [-0.124, +0.833] |
| DASHUSDT | 1 | +0.044 | — |
| DOGEUSDT | 18 | -0.203 | [-0.426, +0.020] |
| DOTUSDT | 9 | -0.473 | [-0.934, -0.012] |
| DYDXUSDT | 1 | -0.120 | — |
| EGLDUSDT | 1 | +1.167 | — |
| ENAUSDT | 3 | +0.003 | [-0.359, +0.365] |
| EOSUSDT | 1 | -0.386 | — |
| ETCUSDT | 5 | -0.418 | [-0.914, +0.079] |
| ETHUSDT | 20 | +0.262 | [-0.027, +0.550] |
| FARTCOINUSDT | 3 | -0.148 | [-0.388, +0.093] |
| FILUSDT | 2 | -0.504 | [-1.521, +0.513] |
| FTMUSDT | 6 | +0.023 | [-0.488, +0.535] |
| FUNUSDT | 1 | +0.152 | — |
| GMTUSDT | 3 | -0.117 | [-1.014, +0.781] |
| GRTUSDT | 1 | -0.166 | — |
| INJUSDT | 2 | -0.112 | [-0.564, +0.340] |
| IOSTUSDT | 4 | -0.306 | [-0.812, +0.200] |
| JASMYUSDT | 1 | -1.017 | — |
| JUPUSDT | 1 | -1.005 | — |
| KNCUSDT | 1 | +0.476 | — |
| LINAUSDT | 3 | +1.060 | [+0.324, +1.796] |
| LINKUSDT | 12 | +0.016 | [-0.590, +0.623] |
| LPTUSDT | 1 | -0.913 | — |
| LRCUSDT | 2 | -0.060 | [-0.101, -0.020] |
| LTCUSDT | 7 | -0.165 | [-0.467, +0.138] |
| LUNAUSDT | 4 | +0.769 | [-1.555, +3.092] |
| MANAUSDT | 2 | -0.342 | [-1.685, +1.001] |
| MASKUSDT | 2 | -0.482 | [-1.009, +0.045] |
| MATICUSDT | 6 | +0.533 | [-0.482, +1.547] |
| MKRUSDT | 2 | +0.112 | [-0.409, +0.633] |
| NEARUSDT | 2 | +0.502 | [-0.553, +1.558] |
| NEIROUSDT | 1 | -1.007 | — |
| NEOUSDT | 3 | -0.443 | [-1.101, +0.216] |
| NMRUSDT | 1 | -1.019 | — |
| OCEANUSDT | 1 | +0.791 | — |
| ONTUSDT | 4 | -0.261 | [-0.881, +0.358] |
| OPUSDT | 2 | -0.053 | [-0.096, -0.010] |
| PEOPLEUSDT | 2 | +0.655 | [+0.294, +1.016] |
| PNUTUSDT | 2 | -0.109 | [-1.139, +0.921] |
| POPCATUSDT | 1 | -0.153 | — |
| RAREUSDT | 1 | -0.087 | — |
| REEFUSDT | 3 | -0.672 | [-1.336, -0.008] |
| RNDRUSDT | 1 | +0.042 | — |
| RSRUSDT | 1 | -1.018 | — |
| RUNEUSDT | 1 | +0.265 | — |
| SANDUSDT | 2 | -0.680 | [-1.335, -0.024] |
| SEIUSDT | 1 | -0.619 | — |
| SOLUSDT | 16 | -0.033 | [-0.480, +0.415] |
| STORJUSDT | 2 | -0.674 | [-1.261, -0.088] |
| SUIUSDT | 9 | +0.251 | [-0.189, +0.692] |
| SUSHIUSDT | 2 | -0.067 | [-0.485, +0.351] |
| SXPUSDT | 1 | -1.079 | — |
| THETAUSDT | 1 | -1.013 | — |
| TIAUSDT | 1 | -0.351 | — |
| TOMOUSDT | 2 | +0.041 | [-0.401, +0.483] |
| TRBUSDT | 3 | -0.207 | [-0.875, +0.460] |
| TRUMPUSDT | 1 | -0.999 | — |
| TRXUSDT | 9 | -0.400 | [-0.751, -0.049] |
| UNFIUSDT | 3 | -0.513 | [-1.134, +0.108] |
| UNIUSDT | 3 | +0.764 | [-0.561, +2.090] |
| VETUSDT | 6 | +1.700 | [-0.641, +4.041] |
| VOXELUSDT | 1 | +0.000 | — |
| WAVESUSDT | 4 | -0.210 | [-1.040, +0.621] |
| WIFUSDT | 7 | -0.002 | [-0.301, +0.297] |
| WLDUSDT | 3 | -0.664 | [-1.125, -0.203] |
| XLMUSDT | 3 | -0.127 | [-1.328, +1.074] |
| XMRUSDT | 1 | -1.028 | — |
| XRPUSDT | 18 | +0.047 | [-0.283, +0.377] |
| XTZUSDT | 2 | +0.064 | [-2.144, +2.273] |
| YFIUSDT | 1 | +0.246 | — |
| ZECUSDT | 3 | -0.233 | [-0.801, +0.334] |

93 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
