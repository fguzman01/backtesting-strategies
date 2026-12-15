# 2026-12-15-alts-rezagadas-1d — NO_CONCLUYENTE

- **Estrategia:** `alts_rezagadas` {"k": 3, "evento_atr": 2.0, "referencia": "BTCUSDT", "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · dinámico: los 20 más operados de cada mes, incluidos los retirados (208 símbolos en total)
- **Evaluada:** 2026-12-15T07:25:12+00:00 · commit `5adaa23+cambios`

## Hipótesis

Mecanismo: BTC es el activo donde entra y sale primero el dinero grande; las alts, menos líquidas, ajustan con rezago a las caídas de BTC, así que la que hoy cayó poco tiene más por caer. Pierden los tenedores que leen «aguantó» como desacople y compran la alt «fuerte». No se arbitra solo porque cortar alts en una caída cuesta (squeeze, préstamo de margen) y porque los días de evento son pocos y cada uno parece distinto.
Regla, UNA sola configuración fijada antes de correr (la de la idea 38, no sale de datos): en la vela diaria `t`, el evento es que BTCUSDT cierre/apertura − 1 <= −2 × ATR(14)/cierre de BTC. Sólo ese día hay señal. Entre los símbolos vigentes del top 20 dinámico del mes (BTC excluido, con vela y ATR(14) en `t`) se CORTAN los 3 de mayor retorno del día (cierre/apertura − 1), sólo si hay al menos 6 vigentes. Entrada en la apertura siguiente, stop 2 ATR(14) de 1d de cada alt, sin objetivo ni trailing, tope 3 velas diarias. Costos 0.1 % por lado (comisión + deslizamiento) y funding. Desde 2020-04 (primer mes de la tabla del universo dinámico). No se prueban otros umbrales de evento (1.5 o 3 ATR), otros k, otros topes ni el sentido inverso (largo del que más cayó), ni otros días tras el evento.
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla y los mismos parámetros.
Riesgos declarados: (1) evidencia C, mecanismo propio sin estudio directo; (2) n pequeño: un día de ≥ 2 ATR de BTC ocurre unas 20–30 veces en 5 años (× 3 cortos). `n_minimo` se fija en 60 (≈ 20 eventos × 3 cortos, la frecuencia que declara la idea) y NO se afloja después: si el n medido queda por debajo es NO_CONCLUYENTE y se cierra como «muestra insuficiente», no como «sin edge»; (3) rebote de mercado completo tras el pánico: todas las alts suben juntas y el corto pierde aunque el desacople exista; el control nulo (cortos al azar en las mismas fechas de evento) es el contrapeso y se lee junto a los tramos; (4) las 3 entradas de cada evento están correlacionadas y los eventos se agrupan en pocos episodios (mayo 2021, jun 2022, nov 2022…): el IC de ±2 EE es optimista; (5) se parece a una reversión transversal por su signo (corto al que más sube en el día), aunque el disparador es un evento de BTC y no el ranking diario.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 60 | 9 | ❌ |
| avgR neto > 0 y ±2 EE fuera del cero | +0.300 [-0.059, +0.658] | ❌ |
| ajustado por 1 prueba(s) de la familia: avgR − 1.96 EE > 0 | +0.300 − 1.96×0.179 = -0.052 | ❌ |
| concluyente (muestra, modelos, tramos) | muestra corta: 9 trades resueltos, se necesitan 10; los tramos no coinciden en signo (2020-09-04:+0.41R 2022-11-09:+0.71R 2023-08-18:-0.23R): depende del régimen; la dispersión entre tramos (0.94R) supera el doble del avgR (0.300R) | ❌ |
| tramos positivos ≥ 3 | 2/3 | ❌ |
| supera el percentil 95 del control nulo | +0.300 vs p95 +0.244 | ✅ |
| alcance: duración mediana ≤ 14 días | 3.0 días | ✅ |

**Motivos:** desarrollo: falla «n ≥ 60» (9); desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (+0.300 [-0.059, +0.658]); desarrollo: falla «ajustado por 1 prueba(s) de la familia: avgR − 1.96 EE > 0» (+0.300 − 1.96×0.179 = -0.052); desarrollo: falla «concluyente (muestra, modelos, tramos)» (muestra corta: 9 trades resueltos, se necesitan 10; los tramos no coinciden en signo (2020-09-04:+0.41R 2022-11-09:+0.71R 2023-08-18:-0.23R): depende del régimen; la dispersión entre tramos (0.94R) supera el doble del avgR (0.300R)); desarrollo: falla «tramos positivos ≥ 3» (2/3)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `regimen_mercado`:** 1 (esta incluida)
- **Holdout contaminado:** no
- **Pre-registro:** commit `5adaa23` del 2026-12-15T06:41:47Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -0.68 R

## Desarrollo

Ventana 2020-04-01 → 2025-09-08 · n=9 · avgR neto +0.300 [-0.059, +0.658] · bruto +0.318 · acierto 67% · duración mediana 3.0 días

Control nulo: media -0.052, p95 +0.244

**Robustez** (informativa, no decide): costos ×1.5 → +0.294 [-0.065, +0.653] · sin las 10 mejores → +0.000 —

| Tramo | n | avgR neto |
|---|---|---|
| 2020-09-04 → 2020-09-04 | 3 | +0.411 |
| 2022-11-09 → 2022-11-09 | 3 | +0.715 |
| 2023-08-18 → 2023-08-18 | 3 | -0.226 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| ADAUSDT | 1 | +0.288 | — |
| BNBUSDT | 1 | +0.838 | — |
| GMTUSDT | 1 | +1.019 | — |
| MKRUSDT | 1 | -0.144 | — |
| NEOUSDT | 1 | +0.139 | — |
| OPUSDT | 1 | -0.488 | — |
| SOLUSDT | 1 | -0.047 | — |
| TRXUSDT | 1 | +1.007 | — |
| XRPUSDT | 1 | +0.087 | — |

181 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
