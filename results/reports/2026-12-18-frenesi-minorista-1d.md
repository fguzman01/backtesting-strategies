# 2026-12-18-frenesi-minorista-1d — RECHAZADA

- **Estrategia:** `frenesi_minorista` {"ventana": 30, "pct": 0.1, "salto_atr": 1.0, "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · dinámico: los 20 más operados de cada mes, incluidos los retirados (208 símbolos en total)
- **Evaluada:** 2026-12-18T06:52:22+00:00 · commit `e95f1c9+cambios`

## Hipótesis

Mecanismo: un salto de +1 ATR hecho con una avalancha de operaciones diminutas es compra minorista (FOMO, apalancados chicos): no hay dinero grande que lo sostenga y el que compra el techo paga la reversión. Pierde el último comprador minorista. Mecanismo opuesto al de la idea 40 (ticket alto = el grande sigue), declarado antes de correr.
Regla, UNA sola configuración fijada antes de correr (la de la idea 41, no sale de datos): en el cierre diario (00:00 UTC) de cada símbolo del top 20 dinámico, K = quote_volume / trades de la vela de 1d y pK = fracción de los 30 valores ANTERIORES de K que son <= al de hoy (la ventana de 30 tiene que estar completa). Si pK <= 0.10 y el retorno del día (close/open − 1) >= 1 ATR(14) / close: CORTO. Entrada en la apertura siguiente, stop 2 ATR(14) de 1d, sin objetivo ni trailing, tope 3 velas diarias, una posición por símbolo, cupo 3 por dirección. Sólo el lado corto: no se prueba el largo espejo ni otros percentiles, ventanas, saltos, stops o topes. Costos 0.1 % por lado y funding.
Es una ETAPA 1 (cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla. Ventana desde 2020-04. Evento poco frecuente (percentil 10 × salto ≥ 1 ATR): `n_minimo` 60 fijado antes; si no llega, queda no concluyente.
Riesgos declarados: (1) segunda prueba sobre `K` (con la idea 40, que no pasó): se corrige por pruebas; (2) reversión tras salto es familia cerrada (idea 9, −0.185 a 1h; idea 36, −0.073): se acepta sólo por el disparador nuevo (composición del flujo); (3) corto tras suba en mercado alcista pierde por la deriva: el nulo del mismo mes y los tramos son el contrapeso; (4) `quote_volume` y `trades` sin confirmar en Actions (`metricas-confirmar.yml`); (5) las señales se agrupan en días de euforia de todo el mercado: el IC de ±2 EE es optimista; (6) evidencia C/D.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 60 | 74 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | -0.041 [-0.164, +0.081] | ❌ |
| ajustado por 3 prueba(s) de la familia: avgR − 2.39 EE > 0 | -0.041 − 2.39×0.061 = -0.188 | ❌ |
| concluyente (muestra, modelos, tramos) | los tramos no coinciden en signo (2020-07-29:+0.12R 2021-08-29:-0.10R 2023-02-08:-0.09R 2024-01-11:-0.10R): depende del régimen; la dispersión entre tramos (0.23R) supera el doble del avgR (-0.041R) | ❌ |
| tramos positivos ≥ 3 | 1/4 | ❌ |
| supera el percentil 95 del control nulo | -0.041 vs p95 +0.074 | ❌ |
| alcance: duración mediana ≤ 14 días | 3.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (-0.041 [-0.164, +0.081]); desarrollo: falla «ajustado por 3 prueba(s) de la familia: avgR − 2.39 EE > 0» (-0.041 − 2.39×0.061 = -0.188); desarrollo: falla «concluyente (muestra, modelos, tramos)» (los tramos no coinciden en signo (2020-07-29:+0.12R 2021-08-29:-0.10R 2023-02-08:-0.09R 2024-01-11:-0.10R): depende del régimen; la dispersión entre tramos (0.23R) supera el doble del avgR (-0.041R)); desarrollo: falla «tramos positivos ≥ 3» (1/4); desarrollo: falla «supera el percentil 95 del control nulo» (-0.041 vs p95 +0.074)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `flujo_tomadores`:** 3 (esta incluida)
  - `2026-12-16-flujo-sostenido-1d`: RECHAZADA, desarrollo +0.017
  - `2026-12-17-ticket-grande-1d`: RECHAZADA, desarrollo +0.018
- **Holdout contaminado:** no
- **Pre-registro:** commit `e95f1c9` del 2026-12-18T06:42:29Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -7.10 R

## Desarrollo

Ventana 2020-04-01 → 2025-09-08 · n=74 · avgR neto -0.041 [-0.164, +0.081] · bruto -0.036 · acierto 61% · duración mediana 3.0 días

Control nulo: media -0.051, p95 +0.074

**Robustez** (informativa, no decide): costos ×1.5 → -0.047 [-0.170, +0.075] · sin las 10 mejores → -0.148 [-0.268, -0.028]

| Tramo | n | avgR neto |
|---|---|---|
| 2020-07-29 → 2021-08-28 | 19 | +0.122 |
| 2021-08-29 → 2023-01-26 | 19 | -0.103 |
| 2023-02-08 → 2024-01-11 | 18 | -0.087 |
| 2024-01-11 → 2025-05-01 | 18 | -0.103 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000SHIBUSDT | 1 | +0.434 | — |
| ADAUSDT | 4 | +0.202 | [-0.388, +0.792] |
| ALICEUSDT | 1 | +0.309 | — |
| ARBUSDT | 1 | +0.233 | — |
| ATOMUSDT | 1 | +0.740 | — |
| AVAXUSDT | 3 | -0.234 | [-1.020, +0.552] |
| BCHUSDT | 1 | +0.003 | — |
| BLURUSDT | 1 | -0.037 | — |
| BNBUSDT | 3 | -0.224 | [-1.028, +0.580] |
| BNXUSDT | 1 | +0.652 | — |
| BTCUSDT | 2 | +0.182 | [+0.114, +0.250] |
| CHRUSDT | 2 | -0.086 | [-0.785, +0.614] |
| DOGEUSDT | 1 | +0.089 | — |
| DOTUSDT | 2 | +0.219 | [+0.181, +0.256] |
| DYDXUSDT | 1 | +0.307 | — |
| ENAUSDT | 1 | -0.304 | — |
| ETCUSDT | 1 | +0.208 | — |
| ETHUSDT | 1 | -1.017 | — |
| FARTCOINUSDT | 1 | +0.542 | — |
| FILUSDT | 3 | -0.453 | [-1.086, +0.181] |
| FTMUSDT | 3 | -0.324 | [-1.243, +0.594] |
| GMTUSDT | 1 | -0.611 | — |
| LINKUSDT | 3 | -0.362 | [-1.110, +0.386] |
| LTCUSDT | 2 | +0.234 | [-0.422, +0.890] |
| MASKUSDT | 1 | -0.342 | — |
| MATICUSDT | 3 | +0.135 | [-0.615, +0.885] |
| OCEANUSDT | 1 | -1.048 | — |
| PNUTUSDT | 1 | -0.777 | — |
| RSRUSDT | 1 | +0.028 | — |
| RUNEUSDT | 3 | -0.566 | [-1.021, -0.110] |
| SOLUSDT | 6 | +0.241 | [-0.191, +0.672] |
| SUSHIUSDT | 3 | +0.241 | [-0.042, +0.525] |
| THETAUSDT | 1 | +0.460 | — |
| UNIUSDT | 1 | -0.300 | — |
| VETUSDT | 2 | +0.213 | [-0.107, +0.533] |
| WAVESUSDT | 3 | -0.059 | [-0.306, +0.187] |
| WIFUSDT | 2 | -1.007 | [-1.008, -1.006] |
| XRPUSDT | 4 | +0.237 | [+0.157, +0.316] |
| YFIUSDT | 1 | +0.190 | — |

151 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
