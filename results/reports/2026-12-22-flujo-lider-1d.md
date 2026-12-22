# 2026-12-22-flujo-lider-1d — RECHAZADA

- **Estrategia:** `flujo_lider` {"ventana": 90, "pct_alto": 0.9, "pct_bajo": 0.1, "k": 5, "referencia": "BTCUSDT", "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · dinámico: los 20 más operados de cada mes, incluidos los retirados (208 símbolos en total)
- **Evaluada:** 2026-12-22T06:46:57+00:00 · commit `1dabc8b`

## Hipótesis

Mecanismo: el precio se descubre primero en BTC (el mercado más profundo) y el flujo neto agresivo de sus tomadores se traslada con demora a monedas menos líquidas, donde el mismo flujo mueve más y el market maker tarda en ajustar. A diferencia de la idea 39 (flujo propio de cada moneda, rechazada +0.017), la señal es el flujo del líder aplicado a las rezagadas. Pierde el market maker de la alt que cotiza viejo.
Regla, UNA sola configuración fijada antes de correr (la de la idea 48): en el cierre diario (00:00 UTC) `N` = (2·taker_buy_base − volume) / volume de la vela 1d de BTCUSDT; `pN` = fracción de los 90 valores ANTERIORES de `N` que son <= al de hoy (ventana completa). Entre las alts vigentes del top 20 dinámico de ese mes (sin BTC, con vela y ATR(14)): si pN >= 0.90, LARGO a las 5 de MENOR retorno del día (cierre/apertura − 1); si pN <= 0.10, CORTO a las 5 de MAYOR retorno del día. Mínimo 10 alts vigentes (2k). Desempate alfabético. Entrada en la apertura siguiente, stop 2 ATR(14) de 1d de cada alt, sin objetivo ni trailing, timeout 3 velas diarias. Sólo opera los días con pN extremo. Costos 0.1 % por lado y funding. `max_por_direccion: 5` (igual al k de la idea: las 5 señaladas caben; no hay elección posterior con datos). No se prueban otros percentiles, ventanas, k, stops ni topes, ni el signo contrario (revertir al líder). Etapa 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo desde 2020-04, sin mirar nunca el holdout; si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla.
Riesgos declarados: (1) evidencia D según la propia idea (extrapolación; el rezago BTC→alts a 1h sigue en pausa, idea 14, y a 1d se arbitra rápido): se pre-registra por mecanismo y por pedido explícito de la cola de cribado, sabiendo que es lo más débil de la cola; (2) la señal puede reducirse a beta: las rezagadas son las de menor beta, y largo-rezagadas tras flujo comprador de BTC captura el rebote del mercado; exigir que supere el nulo y leer los tramos; (3) las 5 posiciones de un mismo día están muy correlacionadas: n efectivo mucho menor que n, IC optimista; (4) percentil 90/10, 5 y 90 días son convención; (5) el flujo `taker_buy_base` ya se usa en las ideas 39–41 (familia con ≈ 9 pruebas sin positivas: la corrección por pruebas pesa); (6) `n_minimo` 300 fijado antes y NO se afloja: si el n medido queda por debajo es NO_CONCLUYENTE, no «sin edge».

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 300 | 1759 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | -0.014 [-0.041, +0.012] | ❌ |
| ajustado por 4 prueba(s) de la familia: avgR − 2.50 EE > 0 | -0.014 − 2.50×0.013 = -0.047 | ❌ |
| concluyente (muestra, modelos, tramos) | los tramos no coinciden en signo (2020-04-02:-0.05R 2021-09-20:+0.02R 2022-12-16:-0.04R 2024-04-09:+0.02R): depende del régimen; la dispersión entre tramos (0.07R) supera el doble del avgR (-0.014R) | ❌ |
| tramos positivos ≥ 3 | 2/4 | ❌ |
| supera el percentil 95 del control nulo | -0.014 vs p95 +0.014 | ❌ |
| alcance: duración mediana ≤ 14 días | 3.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (-0.014 [-0.041, +0.012]); desarrollo: falla «ajustado por 4 prueba(s) de la familia: avgR − 2.50 EE > 0» (-0.014 − 2.50×0.013 = -0.047); desarrollo: falla «concluyente (muestra, modelos, tramos)» (los tramos no coinciden en signo (2020-04-02:-0.05R 2021-09-20:+0.02R 2022-12-16:-0.04R 2024-04-09:+0.02R): depende del régimen; la dispersión entre tramos (0.07R) supera el doble del avgR (-0.014R)); desarrollo: falla «tramos positivos ≥ 3» (2/4); desarrollo: falla «supera el percentil 95 del control nulo» (-0.014 vs p95 +0.014)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `flujo_tomadores`:** 4 (esta incluida)
  - `2026-12-16-flujo-sostenido-1d`: RECHAZADA, desarrollo +0.017
  - `2026-12-17-ticket-grande-1d`: RECHAZADA, desarrollo +0.018
  - `2026-12-18-frenesi-minorista-1d`: RECHAZADA, desarrollo -0.041
- **Holdout contaminado:** no
- **Pre-registro:** commit `1dabc8b` del 2026-12-22T06:42:08Z
- **Cupo de cartera:** máx 5 por dirección
- **Peor caída (desarrollo):** -53.52 R

## Desarrollo

Ventana 2020-04-01 → 2025-09-08 · n=1759 · avgR neto -0.014 [-0.041, +0.012] · bruto -0.003 · acierto 47% · duración mediana 3.0 días

Control nulo: media -0.019, p95 +0.014

**Robustez** (informativa, no decide): costos ×1.5 → -0.021 [-0.047, +0.005] · sin las 10 mejores → -0.027 [-0.052, -0.003]

| Tramo | n | avgR neto |
|---|---|---|
| 2020-04-02 → 2021-09-16 | 440 | -0.051 |
| 2021-09-20 → 2022-12-16 | 440 | +0.018 |
| 2022-12-16 → 2024-04-09 | 440 | -0.041 |
| 2024-04-09 → 2025-09-08 | 439 | +0.017 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000BONKUSDT | 9 | +0.019 | [-0.299, +0.338] |
| 1000FLOKIUSDT | 1 | -0.133 | — |
| 1000PEPEUSDT | 18 | +0.075 | [-0.134, +0.283] |
| 1000RATSUSDT | 1 | +0.591 | — |
| 1000SATSUSDT | 3 | +0.002 | [-0.097, +0.101] |
| 1000SHIBUSDT | 48 | +0.078 | [-0.055, +0.212] |
| 1MBABYDOGEUSDT | 1 | -0.057 | — |
| AAVEUSDT | 19 | +0.174 | [-0.222, +0.570] |
| ADAUSDT | 82 | +0.001 | [-0.112, +0.115] |
| ALGOUSDT | 3 | -0.027 | [-0.324, +0.270] |
| ALICEUSDT | 2 | -0.148 | [-0.150, -0.145] |
| ALPACAUSDT | 4 | -0.028 | [-0.044, -0.013] |
| APEUSDT | 10 | -0.213 | [-0.523, +0.097] |
| APTUSDT | 2 | -0.042 | [-1.186, +1.102] |
| ARBUSDT | 10 | -0.317 | [-0.606, -0.027] |
| ATOMUSDT | 25 | -0.079 | [-0.283, +0.125] |
| AVAXUSDT | 37 | -0.104 | [-0.284, +0.076] |
| AXSUSDT | 13 | -0.034 | [-0.341, +0.273] |
| BAKEUSDT | 1 | +0.057 | — |
| BANDUSDT | 5 | -0.142 | [-0.421, +0.137] |
| BATUSDT | 9 | -0.286 | [-0.653, +0.081] |
| BCHUSDT | 38 | -0.060 | [-0.204, +0.085] |
| BELUSDT | 3 | +0.459 | [-0.176, +1.094] |
| BIGTIMEUSDT | 2 | -0.556 | [-1.481, +0.369] |
| BIOUSDT | 1 | -0.070 | — |
| BLZUSDT | 3 | +0.512 | [-0.088, +1.111] |
| BNBUSDT | 162 | -0.095 | [-0.180, -0.009] |
| BNTUSDT | 3 | +0.056 | [-0.321, +0.433] |
| BNXUSDT | 6 | -0.102 | [-0.250, +0.047] |
| BOMEUSDT | 1 | +0.431 | — |
| CFXUSDT | 4 | +0.100 | [-0.394, +0.593] |
| CHRUSDT | 3 | +0.327 | [-0.008, +0.662] |
| CHZUSDT | 18 | +0.483 | [+0.087, +0.879] |
| CKBUSDT | 1 | -0.216 | — |
| COMPUSDT | 4 | -0.046 | [-0.253, +0.162] |
| CRVUSDT | 7 | -0.026 | [-0.327, +0.276] |
| CTSIUSDT | 1 | -0.169 | — |
| DASHUSDT | 2 | +0.154 | [-0.573, +0.880] |
| DOGEUSDT | 72 | -0.049 | [-0.177, +0.080] |
| DOTUSDT | 29 | -0.166 | [-0.358, +0.027] |
| DYDXUSDT | 9 | -0.102 | [-0.508, +0.305] |
| ENAUSDT | 7 | -0.200 | [-0.685, +0.286] |
| EOSUSDT | 30 | +0.005 | [-0.162, +0.173] |
| ETCUSDT | 28 | +0.077 | [-0.108, +0.261] |
| ETHUSDT | 93 | +0.121 | [-0.022, +0.264] |
| FARTCOINUSDT | 8 | -0.244 | [-0.612, +0.124] |
| FETUSDT | 1 | +0.741 | — |
| FILUSDT | 19 | +0.096 | [-0.120, +0.312] |
| FLMUSDT | 1 | -0.130 | — |
| FRONTUSDT | 1 | +0.246 | — |
| FTMUSDT | 22 | +0.129 | [-0.104, +0.362] |
| FTTUSDT | 5 | -0.007 | [-0.014, -0.000] |
| FUNUSDT | 3 | +1.224 | [-0.043, +2.491] |
| GALAUSDT | 13 | +0.042 | [-0.393, +0.477] |
| GMTUSDT | 11 | -0.234 | [-0.786, +0.318] |
| GRTUSDT | 1 | -0.177 | — |
| HBARUSDT | 2 | -0.196 | [-0.807, +0.415] |
| HNTUSDT | 2 | -0.135 | [-0.188, -0.081] |
| HYPERUSDT | 2 | -0.023 | [-0.299, +0.252] |
| ICPUSDT | 6 | -0.109 | [-0.567, +0.350] |
| INJUSDT | 6 | -0.077 | [-0.667, +0.513] |
| IOSTUSDT | 5 | -0.292 | [-0.687, +0.104] |
| JASMYUSDT | 1 | +1.149 | — |
| KAITOUSDT | 1 | -0.003 | — |
| KLAYUSDT | 1 | +0.343 | — |
| KNCUSDT | 3 | +0.197 | [-0.097, +0.491] |
| KSMUSDT | 2 | -0.028 | [-0.336, +0.279] |
| LAYERUSDT | 3 | +0.387 | [-0.567, +1.342] |
| LDOUSDT | 2 | -0.125 | [-0.704, +0.454] |
| LENDUSDT | 2 | +0.122 | [-0.149, +0.393] |
| LINAUSDT | 6 | -0.145 | [-0.631, +0.341] |
| LINKUSDT | 63 | +0.038 | [-0.095, +0.171] |
| LITUSDT | 1 | -0.124 | — |
| LPTUSDT | 1 | -0.307 | — |
| LQTYUSDT | 1 | -0.075 | — |
| LTCUSDT | 52 | -0.062 | [-0.206, +0.082] |
| LUNAUSDT | 16 | -0.168 | [-0.503, +0.167] |
| MANAUSDT | 8 | -0.092 | [-0.416, +0.232] |
| MASKUSDT | 4 | -0.266 | [-0.966, +0.435] |
| MATICUSDT | 43 | -0.045 | [-0.221, +0.132] |
| MEWUSDT | 1 | +0.615 | — |
| MKRUSDT | 6 | +0.330 | [-0.421, +1.081] |
| MTLUSDT | 2 | -0.140 | [-0.297, +0.017] |
| MYXUSDT | 1 | -0.992 | — |
| NEARUSDT | 16 | +0.092 | [-0.168, +0.353] |
| NEIROUSDT | 6 | -0.129 | [-0.302, +0.045] |
| NEOUSDT | 8 | -0.349 | [-0.920, +0.221] |
| NOTUSDT | 4 | -0.182 | [-0.522, +0.159] |
| OCEANUSDT | 3 | +0.643 | [-0.351, +1.636] |
| OMGUSDT | 2 | -0.236 | [-0.489, +0.016] |
| OMUSDT | 4 | +0.026 | [-0.075, +0.126] |
| ONDOUSDT | 1 | -0.150 | — |
| ONEUSDT | 2 | -0.222 | [-1.019, +0.574] |
| ONGUSDT | 1 | -0.145 | — |
| ONTUSDT | 12 | -0.197 | [-0.557, +0.164] |
| OPUSDT | 15 | -0.053 | [-0.280, +0.173] |
| ORDIUSDT | 8 | -0.031 | [-0.436, +0.373] |
| PENGUUSDT | 2 | +0.390 | [+0.300, +0.479] |
| PEOPLEUSDT | 6 | +0.104 | [-0.367, +0.574] |
| PERPUSDT | 3 | -0.059 | [-0.647, +0.530] |
| PNUTUSDT | 6 | +0.015 | [-0.432, +0.462] |
| POPCATUSDT | 1 | +0.719 | — |
| PUMPUSDT | 1 | -0.057 | — |
| RAREUSDT | 4 | +0.102 | [-0.119, +0.323] |
| REEFUSDT | 5 | +0.438 | [-0.408, +1.283] |
| RNDRUSDT | 2 | -0.079 | [-0.657, +0.499] |
| RSRUSDT | 1 | -0.383 | — |
| RUNEUSDT | 5 | +0.234 | [-0.146, +0.614] |
| RVNUSDT | 1 | -0.107 | — |
| SANDUSDT | 7 | -0.013 | [-0.323, +0.297] |
| SEIUSDT | 3 | +0.090 | [-0.778, +0.957] |
| SOLUSDT | 64 | -0.119 | [-0.258, +0.021] |
| STMXUSDT | 4 | -0.255 | [-0.753, +0.242] |
| STORJUSDT | 3 | +0.065 | [+0.016, +0.114] |
| STXUSDT | 2 | -0.413 | [-0.691, -0.135] |
| SUIUSDT | 22 | +0.010 | [-0.226, +0.246] |
| SUSHIUSDT | 8 | +0.177 | [+0.011, +0.343] |
| SXPUSDT | 9 | -0.025 | [-0.424, +0.373] |
| THETAUSDT | 8 | +0.073 | [-0.280, +0.426] |
| TIAUSDT | 14 | -0.224 | [-0.506, +0.059] |
| TOMOUSDT | 8 | +0.274 | [-0.054, +0.602] |
| TONUSDT | 2 | +0.077 | [-0.976, +1.130] |
| TRBUSDT | 13 | -0.395 | [-0.634, -0.155] |
| TRUMPUSDT | 13 | +0.036 | [-0.212, +0.283] |
| TRXUSDT | 35 | -0.076 | [-0.228, +0.077] |
| TURBOUSDT | 1 | +0.602 | — |
| UMAUSDT | 2 | -0.216 | [-0.529, +0.097] |
| UNFIUSDT | 8 | +0.457 | [-0.058, +0.972] |
| UNIUSDT | 13 | +0.104 | [-0.257, +0.465] |
| UXLINKUSDT | 3 | +0.043 | [-0.764, +0.850] |
| VETUSDT | 11 | +0.128 | [-0.425, +0.682] |
| VIRTUALUSDT | 2 | +0.584 | [+0.535, +0.633] |
| VOXELUSDT | 4 | -0.116 | [-0.312, +0.080] |
| WAVESUSDT | 10 | -0.069 | [-0.258, +0.120] |
| WIFUSDT | 13 | +0.194 | [-0.142, +0.530] |
| WLDUSDT | 14 | -0.037 | [-0.290, +0.215] |
| XLMUSDT | 26 | +0.073 | [-0.101, +0.248] |
| XMRUSDT | 2 | -0.164 | [-0.559, +0.231] |
| XRPUSDT | 135 | -0.065 | [-0.148, +0.019] |
| XTZUSDT | 14 | +0.004 | [-0.303, +0.312] |
| ZECUSDT | 4 | +0.161 | [-0.047, +0.369] |
| ZILUSDT | 2 | -0.051 | [-0.463, +0.361] |
| ZRXUSDT | 3 | -0.033 | [-0.272, +0.207] |

47 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
