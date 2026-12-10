# 2026-12-10-spot-dominante-1d — RECHAZADA

- **Estrategia:** `spot_dominante` {"ventana": 30, "pct": 0.9, "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · dinámico: los 20 más operados de cada mes, incluidos los retirados (208 símbolos en total)
- **Evaluada:** 2026-12-10T06:45:20+00:00 · commit `f3b070f`

## Hipótesis

Mecanismo: un movimiento en el que el contado pesa mucho más que de costumbre lo hacen compradores (o vendedores) sin apalancamiento: tenedores, tesorerías, quien retira a una billetera. Su demanda dura días y no se liquida; un movimiento hecho en el perpetuo es apalancado y tiende a desarmarse solo. Pierde quien vende (o compra) contra un flujo de contado persistente creyendo que es especulación de futuros que se va a revertir. No se arbitra solo porque el flujo grande de contado se reparte en días.
Regla, UNA sola configuración fijada antes de correr (la de la idea 32, no sale de datos): en el cierre diario de cada símbolo del top 20 dinámico con par spot, S = volumen spot / volumen del perpetuo (ambos en unidades del activo) y pS = percentil de S contra las 30 velas anteriores (la vela actual no entra en su referencia). Si pS >= 90: LARGO si el retorno del día del perpetuo (cierre/apertura − 1) es > 0, CORTO si es < 0. Entrada en la apertura siguiente, stop 2 ATR(14), sin objetivo ni trailing, tope 7 velas diarias, una posición por símbolo, cupo 3 por dirección. Costos 0.1 % por lado (comisión + deslizamiento) y funding. No se prueban 80/95, otras ventanas, otros stops ni el sentido inverso.
Decisiones fijadas antes de correr sobre los riesgos de la idea: los símbolos sin spot de igual nombre (p. ej. `1000…`) quedan fuera, porque el motor los omite solo; los períodos con promoción de comisión cero en spot (BTC/ETH 2022–2023) y los listados nuevos en spot NO se excluyen (lo conservador: dejarlos mete ruido en contra de la regla, no a favor).
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla y los mismos parámetros.
Riesgos declarados: (1) evidencia C: el mecanismo (contado vs apalancado) no tiene un estudio directo; (2) la señal depende del retorno del día, así que solapa con momentum de 1 día (idea 19, ≈ 0) y con continuación; (3) S puede dispararse por razones sin flujo real (promociones, listados en spot, cambios de comisión) y el signo del día no distingue; (4) el stop de 2 ATR diarios es ~6–10 % contra 0.2 % de ida y vuelta: la comisión pesa poco en R, pero el edge bruto también es chico; (5) las entradas se agrupan en días de mucho volumen de todo el mercado, el IC de ±2 EE es optimista; (6) no hay holdout mirado en esta etapa.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 300 | 1291 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | +0.007 [-0.044, +0.057] | ❌ |
| ajustado por 2 prueba(s) de la familia: avgR − 2.24 EE > 0 | +0.007 − 2.24×0.025 = -0.050 | ❌ |
| concluyente (muestra, modelos, tramos) | los tramos no coinciden en signo (2020-04-02:+0.01R 2021-08-22:-0.04R 2023-01-22:+0.07R 2024-03-12:-0.02R): depende del régimen; la dispersión entre tramos (0.11R) supera el doble del avgR (0.007R) | ❌ |
| tramos positivos ≥ 3 | 2/4 | ❌ |
| supera el percentil 95 del control nulo | +0.007 vs p95 +0.042 | ❌ |
| alcance: duración mediana ≤ 14 días | 7.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (+0.007 [-0.044, +0.057]); desarrollo: falla «ajustado por 2 prueba(s) de la familia: avgR − 2.24 EE > 0» (+0.007 − 2.24×0.025 = -0.050); desarrollo: falla «concluyente (muestra, modelos, tramos)» (los tramos no coinciden en signo (2020-04-02:+0.01R 2021-08-22:-0.04R 2023-01-22:+0.07R 2024-03-12:-0.02R): depende del régimen; la dispersión entre tramos (0.11R) supera el doble del avgR (0.007R)); desarrollo: falla «tramos positivos ≥ 3» (2/4); desarrollo: falla «supera el percentil 95 del control nulo» (+0.007 vs p95 +0.042)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `continuacion_volumen`:** 2 (esta incluida)
  - `2026-11-10-continuacion-volumen-4h`: RECHAZADA, desarrollo -0.046
- **Holdout contaminado:** no
- **Pre-registro:** commit `f3b070f` del 2026-12-10T06:40:40Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -25.14 R

## Desarrollo

Ventana 2020-04-01 → 2025-09-08 · n=1291 · avgR neto +0.007 [-0.044, +0.057] · bruto +0.023 · acierto 47% · duración mediana 7.0 días

Control nulo: media -0.012, p95 +0.042

**Robustez** (informativa, no decide): costos ×1.5 → -0.000 [-0.051, +0.050] · sin las 10 mejores → -0.030 [-0.074, +0.014]

| Tramo | n | avgR neto |
|---|---|---|
| 2020-04-02 → 2021-08-20 | 323 | +0.006 |
| 2021-08-22 → 2023-01-21 | 323 | -0.037 |
| 2023-01-22 → 2024-03-08 | 323 | +0.072 |
| 2024-03-12 → 2025-09-06 | 322 | -0.015 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000SATSUSDT | 7 | +0.066 | [-0.078, +0.210] |
| 1MBABYDOGEUSDT | 2 | +0.710 | [+0.572, +0.848] |
| AAVEUSDT | 14 | +0.359 | [+0.022, +0.696] |
| ADAUSDT | 78 | -0.113 | [-0.294, +0.067] |
| ALGOUSDT | 2 | -0.509 | [-1.518, +0.500] |
| ALICEUSDT | 4 | +0.011 | [-0.673, +0.695] |
| APEUSDT | 5 | -0.335 | [-0.978, +0.309] |
| APTUSDT | 10 | +0.220 | [-0.424, +0.863] |
| ARBUSDT | 16 | -0.157 | [-0.567, +0.254] |
| ARPAUSDT | 2 | +0.223 | [+0.202, +0.244] |
| ATOMUSDT | 22 | +0.100 | [-0.221, +0.420] |
| AUCTIONUSDT | 2 | -0.006 | [-0.400, +0.389] |
| AVAXUSDT | 46 | -0.018 | [-0.278, +0.242] |
| AXSUSDT | 10 | -0.066 | [-0.775, +0.642] |
| BAKEUSDT | 1 | +0.247 | — |
| BANDUSDT | 2 | +0.768 | [+0.164, +1.372] |
| BATUSDT | 5 | +0.092 | [-0.823, +1.006] |
| BCHUSDT | 28 | +0.108 | [-0.206, +0.421] |
| BELUSDT | 2 | -0.228 | [-0.330, -0.127] |
| BLZUSDT | 1 | +0.396 | — |
| BNBUSDT | 81 | +0.023 | [-0.307, +0.352] |
| BNTUSDT | 2 | -0.100 | [-0.190, -0.009] |
| BNXUSDT | 5 | -0.183 | [-0.931, +0.565] |
| BOMEUSDT | 5 | +0.495 | [-0.004, +0.994] |
| BTCUSDT | 94 | +0.096 | [-0.108, +0.300] |
| CFXUSDT | 3 | -0.233 | [-1.027, +0.560] |
| CHRUSDT | 4 | +0.002 | [-0.730, +0.733] |
| CHZUSDT | 11 | -0.238 | [-0.713, +0.236] |
| CKBUSDT | 2 | -0.125 | [-1.908, +1.658] |
| COMPUSDT | 3 | -0.018 | [-0.683, +0.648] |
| CRVUSDT | 2 | +0.361 | [-0.515, +1.237] |
| CTSIUSDT | 2 | +0.274 | [+0.227, +0.321] |
| DASHUSDT | 3 | -0.266 | [-0.464, -0.068] |
| DOGEUSDT | 50 | +0.202 | [-0.126, +0.529] |
| DOTUSDT | 25 | -0.037 | [-0.435, +0.361] |
| DYDXUSDT | 11 | +0.719 | [+0.166, +1.272] |
| EGLDUSDT | 1 | -0.970 | — |
| ENAUSDT | 11 | +0.326 | [-0.336, +0.988] |
| ENJUSDT | 1 | -0.874 | — |
| ENSUSDT | 1 | -1.008 | — |
| EOSUSDT | 23 | +0.015 | [-0.285, +0.315] |
| ETCUSDT | 20 | -0.174 | [-0.499, +0.150] |
| ETHFIUSDT | 2 | -0.607 | [-1.411, +0.197] |
| ETHUSDT | 65 | -0.025 | [-0.249, +0.199] |
| FETUSDT | 1 | -0.169 | — |
| FILUSDT | 15 | +0.159 | [-0.412, +0.729] |
| FLMUSDT | 2 | -0.267 | [-1.722, +1.187] |
| FRONTUSDT | 1 | +0.710 | — |
| FTMUSDT | 19 | -0.035 | [-0.362, +0.292] |
| GALAUSDT | 13 | -0.193 | [-0.643, +0.256] |
| GMTUSDT | 9 | -0.001 | [-0.657, +0.655] |
| HBARUSDT | 2 | -1.008 | [-1.009, -1.006] |
| HIGHUSDT | 2 | -0.326 | [-1.676, +1.024] |
| HYPERUSDT | 2 | -0.457 | [-0.497, -0.416] |
| ICPUSDT | 2 | -1.009 | [-1.011, -1.007] |
| INJUSDT | 6 | +0.410 | [+0.270, +0.549] |
| IOSTUSDT | 5 | -0.402 | [-1.115, +0.311] |
| JASMYUSDT | 3 | -0.233 | [-1.101, +0.636] |
| JUPUSDT | 1 | -1.005 | — |
| KAITOUSDT | 1 | +0.498 | — |
| KLAYUSDT | 2 | +0.295 | [+0.124, +0.466] |
| KNCUSDT | 1 | -0.081 | — |
| LAYERUSDT | 2 | +0.112 | [-0.086, +0.310] |
| LINAUSDT | 3 | +1.474 | [-0.909, +3.857] |
| LINKUSDT | 54 | +0.020 | [-0.296, +0.336] |
| LITUSDT | 1 | -1.019 | — |
| LPTUSDT | 3 | +0.066 | [-1.028, +1.161] |
| LQTYUSDT | 1 | +0.266 | — |
| LTCUSDT | 29 | +0.197 | [-0.112, +0.507] |
| LUNAUSDT | 4 | -0.071 | [-1.156, +1.015] |
| MANAUSDT | 6 | +0.490 | [-0.072, +1.052] |
| MASKUSDT | 7 | -0.365 | [-0.862, +0.132] |
| MATICUSDT | 22 | +0.024 | [-0.363, +0.412] |
| MKRUSDT | 4 | -0.144 | [-0.846, +0.557] |
| NEARUSDT | 14 | -0.209 | [-0.578, +0.159] |
| NEIROUSDT | 2 | -0.205 | [-1.759, +1.348] |
| NEOUSDT | 6 | -0.186 | [-0.809, +0.437] |
| NMRUSDT | 2 | -0.458 | [-1.581, +0.665] |
| NOTUSDT | 4 | +0.147 | [-0.477, +0.771] |
| OCEANUSDT | 1 | -1.011 | — |
| OMGUSDT | 4 | -0.264 | [-1.234, +0.706] |
| ONEUSDT | 1 | -0.125 | — |
| ONGUSDT | 2 | +0.313 | [+0.216, +0.410] |
| ONTUSDT | 4 | -0.077 | [-0.290, +0.135] |
| OPUSDT | 11 | +0.091 | [-0.322, +0.503] |
| ORDIUSDT | 10 | -0.283 | [-0.775, +0.209] |
| PENGUUSDT | 1 | -0.198 | — |
| PEOPLEUSDT | 6 | -0.086 | [-0.673, +0.502] |
| PERPUSDT | 1 | -0.242 | — |
| PNUTUSDT | 8 | -0.139 | [-0.642, +0.364] |
| REEFUSDT | 1 | -1.007 | — |
| RNDRUSDT | 2 | +0.323 | [+0.075, +0.571] |
| RUNEUSDT | 7 | +0.907 | [-0.407, +2.221] |
| RVNUSDT | 2 | +0.064 | [-0.294, +0.421] |
| SANDUSDT | 9 | +0.153 | [-0.507, +0.813] |
| SEIUSDT | 6 | -0.005 | [-0.500, +0.490] |
| SOLUSDT | 40 | -0.187 | [-0.420, +0.046] |
| STMXUSDT | 3 | +0.268 | [-0.625, +1.161] |
| STORJUSDT | 1 | -0.042 | — |
| STXUSDT | 1 | -0.033 | — |
| SUIUSDT | 15 | -0.330 | [-0.646, -0.013] |
| SUSHIUSDT | 5 | -0.109 | [-1.016, +0.797] |
| SXPUSDT | 11 | +0.133 | [-0.323, +0.589] |
| THETAUSDT | 9 | +0.016 | [-0.466, +0.498] |
| TIAUSDT | 3 | +0.034 | [-0.218, +0.286] |
| TOMOUSDT | 4 | -0.148 | [-0.790, +0.493] |
| TRBUSDT | 14 | +0.119 | [-0.491, +0.729] |
| TRUMPUSDT | 3 | +0.295 | [-0.613, +1.203] |
| TRXUSDT | 15 | +0.178 | [-0.270, +0.625] |
| UNFIUSDT | 4 | -0.134 | [-0.256, -0.012] |
| UNIUSDT | 9 | -0.355 | [-0.769, +0.060] |
| VETUSDT | 6 | +0.036 | [-0.318, +0.390] |
| VIRTUALUSDT | 1 | +0.103 | — |
| VOXELUSDT | 3 | +0.399 | [-0.116, +0.914] |
| WAVESUSDT | 6 | -0.507 | [-0.903, -0.112] |
| WIFUSDT | 12 | +0.001 | [-0.327, +0.329] |
| WLDUSDT | 14 | -0.318 | [-0.719, +0.082] |
| XLMUSDT | 15 | -0.145 | [-0.353, +0.064] |
| XMRUSDT | 6 | -0.436 | [-0.965, +0.092] |
| XRPUSDT | 60 | +0.023 | [-0.193, +0.238] |
| XTZUSDT | 5 | +0.216 | [-0.033, +0.466] |
| YFIUSDT | 8 | +0.635 | [+0.210, +1.060] |
| ZECUSDT | 4 | -0.259 | [-1.010, +0.492] |
| ZILUSDT | 1 | -1.004 | — |

43 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
