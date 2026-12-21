# 2026-12-21-fin-panico-vol-1d — RECHAZADA

- **Estrategia:** `fin_panico_vol` {"corta": 7, "larga": 30, "ventana": 180, "pct": 0.9, "mirar": 10, "umbral": 1.0, "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · dinámico: los 20 más operados de cada mes, incluidos los retirados (208 símbolos en total)
- **Evaluada:** 2026-12-21T06:47:59+00:00 · commit `5de0677+cambios`

## Hipótesis

Mecanismo: los fondos que dimensionan por volatilidad (vol-target) reducen exposición en el pico y la vuelven a subir cuando la volatilidad cae; esa demanda llega con retraso y a la compra (Moreira & Muir, Volatility-Managed Portfolios, J. Finance 2017, en acciones; en cripto sólo por citas, fuente no verificada). Además, tras el pico el vendedor forzado ya salió. Pierde el que vende la calma tras el pánico.
Regla, UNA sola configuración fijada antes de correr (la de la idea 47, no sale de datos): en el cierre diario de cada símbolo del top 20 dinámico, v = ATR(7) / ATR(30) de 1d. `p` = percentil 90 (cuantil 0.9 con interpolación lineal) de los 180 valores ANTERIORES de v (ventana completa; la vela actual no entra). LARGO si en alguna de las últimas 10 velas (la de hoy incluida) v >= p de esa vela Y hoy v <= 1.0. Entrada en la apertura siguiente, stop 2 ATR(14) de 1d, sin objetivo ni trailing, tope 7 velas diarias, una posición por símbolo y sin reentrada mientras está abierta, cupo 3 por dirección. Sólo largo; no usa el retorno. No se prueban otras ventanas, percentiles, umbrales, topes ni stops. Costos 0.1 % por lado y funding. Etapa 1 (cribado): sólo desarrollo desde 2020-04, sin mirar nunca el holdout; si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla.
Riesgos declarados: (1) evidencia C (mecanismo de acciones, sin réplica cripto verificada); (2) 10 días, p90/180 y 1.0 son convención; (3) la señal casi siempre llega con un mercado que viene de caer, así que puede ser reversión disfrazada (reversión cerrada) o simple rebote beta: el control nulo del mismo mes y los tramos son el contrapeso; (4) señales agrupadas en recuperaciones de todo el mercado: el IC de ±2 EE es optimista. `n_minimo` 100 y NO se afloja.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 100 | 156 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | -0.022 [-0.122, +0.078] | ❌ |
| ajustado por 3 prueba(s) de la familia: avgR − 2.39 EE > 0 | -0.022 − 2.39×0.050 = -0.142 | ❌ |
| concluyente (muestra, modelos, tramos) | los tramos no coinciden en signo (2020-08-25:-0.20R 2022-06-23:+0.04R 2023-06-19:+0.04R 2024-09-22:+0.04R): depende del régimen; la dispersión entre tramos (0.24R) supera el doble del avgR (-0.022R) | ❌ |
| tramos positivos ≥ 3 | 3/4 | ✅ |
| supera el percentil 95 del control nulo | -0.022 vs p95 +0.300 | ❌ |
| alcance: duración mediana ≤ 14 días | 7.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (-0.022 [-0.122, +0.078]); desarrollo: falla «ajustado por 3 prueba(s) de la familia: avgR − 2.39 EE > 0» (-0.022 − 2.39×0.050 = -0.142); desarrollo: falla «concluyente (muestra, modelos, tramos)» (los tramos no coinciden en signo (2020-08-25:-0.20R 2022-06-23:+0.04R 2023-06-19:+0.04R 2024-09-22:+0.04R): depende del régimen; la dispersión entre tramos (0.24R) supera el doble del avgR (-0.022R)); desarrollo: falla «supera el percentil 95 del control nulo» (-0.022 vs p95 +0.300)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `regimen_mercado`:** 3 (esta incluida)
  - `2026-12-15-alts-rezagadas-1d`: NO_CONCLUYENTE, desarrollo +0.300
  - `2026-12-21-dominancia-btc-1d`: RECHAZADA, desarrollo -0.064
- **Holdout contaminado:** no
- **Pre-registro:** commit `5de0677` del 2026-12-21T06:41:34Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -12.07 R

## Desarrollo

Ventana 2020-04-01 → 2025-09-08 · n=156 · avgR neto -0.022 [-0.122, +0.078] · bruto -0.004 · acierto 50% · duración mediana 7.0 días

Control nulo: media +0.108, p95 +0.300

**Robustez** (informativa, no decide): costos ×1.5 → -0.029 [-0.129, +0.071] · sin las 10 mejores → -0.115 [-0.201, -0.030]

| Tramo | n | avgR neto |
|---|---|---|
| 2020-08-25 → 2022-06-23 | 39 | -0.200 |
| 2022-06-23 → 2023-06-18 | 39 | +0.039 |
| 2023-06-19 → 2024-09-06 | 39 | +0.038 |
| 2024-09-22 → 2025-09-01 | 39 | +0.036 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000BONKUSDT | 1 | +0.442 | — |
| 1000PEPEUSDT | 1 | +0.557 | — |
| 1000SATSUSDT | 1 | +0.177 | — |
| 1000SHIBUSDT | 5 | -0.463 | [-0.923, -0.004] |
| ADAUSDT | 6 | -0.225 | [-0.743, +0.294] |
| ALPACAUSDT | 1 | -0.037 | — |
| AUCTIONUSDT | 1 | -0.162 | — |
| AVAXUSDT | 3 | -0.622 | [-1.095, -0.150] |
| AXSUSDT | 2 | -0.156 | [-0.529, +0.216] |
| BCHUSDT | 4 | +0.397 | [+0.052, +0.743] |
| BNBUSDT | 8 | -0.044 | [-0.432, +0.343] |
| BNXUSDT | 1 | -0.025 | — |
| BOMEUSDT | 2 | +0.889 | [-0.340, +2.119] |
| BTCUSDT | 12 | +0.049 | [-0.473, +0.571] |
| CRVUSDT | 1 | -0.596 | — |
| DOGEUSDT | 9 | -0.040 | [-0.454, +0.375] |
| DOTUSDT | 6 | -0.275 | [-0.819, +0.269] |
| EOSUSDT | 5 | -0.208 | [-0.469, +0.054] |
| ETCUSDT | 6 | -0.013 | [-0.301, +0.274] |
| ETHUSDT | 11 | -0.050 | [-0.397, +0.297] |
| FARTCOINUSDT | 1 | +0.605 | — |
| FLMUSDT | 1 | -0.536 | — |
| FTMUSDT | 6 | -0.233 | [-0.788, +0.322] |
| GMTUSDT | 3 | -0.311 | [-1.032, +0.411] |
| JUPUSDT | 1 | -0.088 | — |
| LINKUSDT | 8 | -0.139 | [-0.891, +0.613] |
| LTCUSDT | 5 | +0.368 | [-0.183, +0.920] |
| MATICUSDT | 3 | +0.286 | [-0.718, +1.291] |
| MTLUSDT | 1 | -0.999 | — |
| NEIROUSDT | 1 | -0.214 | — |
| OPUSDT | 1 | +0.406 | — |
| ORDIUSDT | 5 | -0.222 | [-0.872, +0.429] |
| REEFUSDT | 1 | +0.018 | — |
| RSRUSDT | 1 | -0.323 | — |
| RUNEUSDT | 1 | +0.132 | — |
| SOLUSDT | 7 | +0.385 | [-0.093, +0.863] |
| STMXUSDT | 1 | -0.969 | — |
| SUIUSDT | 1 | -0.256 | — |
| SUSHIUSDT | 1 | -0.323 | — |
| TIAUSDT | 3 | +0.600 | [+0.038, +1.163] |
| TRBUSDT | 1 | +0.114 | — |
| TRUMPUSDT | 1 | -0.034 | — |
| TRXUSDT | 2 | +0.058 | [-0.188, +0.304] |
| UMAUSDT | 1 | +0.405 | — |
| VOXELUSDT | 1 | -0.570 | — |
| WAVESUSDT | 2 | -0.213 | [-0.473, +0.047] |
| WIFUSDT | 2 | +0.148 | [-0.917, +1.213] |
| WLDUSDT | 1 | +1.020 | — |
| XLMUSDT | 1 | -0.061 | — |
| XRPUSDT | 6 | +0.197 | [-0.012, +0.407] |

140 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
