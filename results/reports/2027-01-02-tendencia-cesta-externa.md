# 2027-01-02-tendencia-cesta-externa — RECHAZADA

- **Estrategia:** `tendencia_donchian` {"entrada": 20, "salida": 10, "atr_n": 20, "ema_n": 200, "stop_atr": 2.0}
- **Universo:** externo · 1d · GLD, SLV, USO, CPER, SPY, QQQ, IEF, EURUSD, USDJPY, GBPUSD, AUDUSD, USDBRL
- **Evaluada:** 2027-01-02T18:20:35+00:00 · commit `20a9a1d`

## Hipótesis

La tendencia de series de tiempo es rentable en carteras amplias de futuros (índices, bonos, materias primas y divisas) desde hace más de un siglo, pero por activo el Sharpe es bajo y se pierde en el ruido: por eso TREND_1D en oro solo se rechazó (decisiones.md 2026-10-24, n=37) y la idea 52 en los perpetuos TradFi de Binance espera a tener más historia (hoy sólo verían edges de ~+0.20R). Pierde quien reacciona lento a información macro que tarda semanas en entrar al precio. Si el mecanismo vale en estos mercados, la regla de 2026-10-31-trend1d-tope-7d (Donchian 20/10 de 1d a favor de la EMA200, stop 2 ATR20, tope 7 velas), copiada SIN cambiar nada, tiene avgR neto positivo medido como cartera en una cesta de mercados poco correlacionados entre sí con ~20 años de historia, donde la muestra alcanza para ver edges bastante menores. Es EXPLORACIÓN (medicion: true): no entra a approved.json; si pasa, lo operable se decide aparte sobre los perpetuos TradFi de Binance (los bonos y las divisas mayores no tienen perpetuo: de divisas sólo está USDBRL, y operarlas pediría otro bróker). Datos y costos, fijados antes de correr: fuente única Yahoo Finance (bt.externos, velas 1d; los ETF ajustados por dividendos y splits, o sea retorno total; las divisas sin ajuste). Los ETF no son los perpetuos: no pagan funding y el precio ajustado incluye dividendos (en SPY/QQQ ~1–2 %/año, en IEF el cupón), lo que favorece un poco a los largos frente a un perpetuo que paga funding; USO y CPER llevan adentro el costo de roll de sus futuros, como lo tendría quien los opere. Sin funding (no existe en estos datos). Costo 0.1 % por lado, el mismo de la regla original (0.05 % de comisión + 0.05 % de deslizamiento): Binance cobra 0.04 % taker en TradFi, pero las divisas de Yahoo son precios medios sin spread y en IEF o las divisas el stop de 2 ATR es angosto (~0.15–0.25R de costo ida y vuelta, contra ~0.05–0.1R en los ETF de acciones y materias primas): el costo juega en contra del edge. Las velas de 7 = 7 sesiones (~9–10 días corridos en los ETF; las divisas de Yahoo también van de lunes a viernes): se mantiene la regla en velas, como todo lo demás de la regla. Las velas imposibles que trae Yahoo en las divisas viejas (~2–4,5 % de las velas; USDBRL la que más) se corrigen llevando máximo y mínimo a cubrir apertura y cierre; la cuenta queda en results/externos. Como esas correcciones pueden mover rupturas y stops, el reporte por símbolo (porSimbolo) se lee aparte para ETF y para divisas, sólo como descripción: no cambia el veredicto. Medida como cartera: el avgR es de todas las operaciones juntas y decide el EE agrupado por día/semana de apertura (regla desde 2026-12-30), no el resultado por activo. Presupuesto: la familia tendencia ya tiene 13 variantes evaluadas en este repo, más las 10 de btc-signal-web que declaran sus hermanas (pruebas_previas: 10, decisiones.md 2026-11-24, #104), y el de #202 está agotado; ésta es una prueba extra declarada, y el ajuste por pruebas (Bonferroni con 24) exige avgR − ~3.1 EE > 0. Holdout: el corte de siempre (2025-09-09), mirado una vez sólo si pasa desarrollo, como pide la idea. Se declara contaminado porque la familia tendencia ya miró ese período en cripto (T7 de 4h), aunque no en estos mercados: el techo es OBSERVACION y, siendo medición, nada va a approved.json. Riesgo central: la tendencia tuvo años malos recientes (SG Trend −20 % de may-2024 a may-2025, según Cambridge Associates, ago-2025) y el tope de 7 velas corta las tendencias largas que son justamente de donde viene el edge clásico (en cripto se comió la mayor parte: +0.545 → +0.087).

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 300 | 2740 | ✅ |
| avgR neto > 0 y ±2 EE (EE agrupado) fuera del cero | -0.083 [-0.125, -0.041] | ❌ |
| ajustado por 24 prueba(s) de la familia: avgR − 3.08 EE (EE agrupado) > 0 | -0.083 − 3.08×0.021 = -0.148 | ❌ |
| concluyente (muestra, modelos, tramos) | sí | ✅ |
| tramos positivos ≥ 3 | 0/4 | ❌ |
| supera el percentil 95 del control nulo | -0.083 vs p95 -0.030 | ❌ |
| alcance: duración mediana ≤ 14 días | 7.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE (EE agrupado) fuera del cero» (-0.083 [-0.125, -0.041]); desarrollo: falla «ajustado por 24 prueba(s) de la familia: avgR − 3.08 EE (EE agrupado) > 0» (-0.083 − 3.08×0.021 = -0.148); desarrollo: falla «tramos positivos ≥ 3» (0/4); desarrollo: falla «supera el percentil 95 del control nulo» (-0.083 vs p95 -0.030)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `tendencia`:** 24 (esta incluida; 10 medidas fuera de este repo)
  - `2026-10-31-trend1d-tope-7d`: RECHAZADA, desarrollo +0.087
  - `2026-11-01-trend1d-chandelier-14d`: RECHAZADA, desarrollo +0.148
  - `2026-11-02-trend4h-tope-7d`: APROBADA, desarrollo +0.245, holdout mirado
  - `2026-11-04-trend1d-trailing-atr-real-14d`: RECHAZADA, desarrollo +0.049
  - `2026-11-04-trend4h-t7-control-14`: OBSERVACION, desarrollo +0.189, holdout mirado
  - `2026-11-04-trend4h-t7-universo-dinamico`: OBSERVACION, desarrollo +0.126, holdout mirado
  - `2026-11-13-trend4h-t7-vs-madre`: NO_CONCLUYENTE, desarrollo +0.245
  - `2026-12-25-t7-be1r`: NO_CONCLUYENTE, desarrollo +0.184
  - `2026-12-25-t7-salida5`: NO_CONCLUYENTE, desarrollo +0.150
  - `2026-12-25-t7-salida7-be1r`: NO_CONCLUYENTE, desarrollo +0.154
  - `2026-12-25-t7-salida7`: NO_CONCLUYENTE, desarrollo +0.202
  - `2026-12-31-t7-12h`: NO_CONCLUYENTE, desarrollo +0.194
  - `2027-01-01-t7-2h`: RECHAZADA, desarrollo +0.088
- **Holdout contaminado:** sí
- **Pre-registro:** commit `20a9a1d` del 2027-01-02T15:19:58-03:00
- **Cupo de cartera:** sin cupo
- **Peor caída (desarrollo):** -235.03 R

## Desarrollo

Ventana 2005-01-03 → 2025-09-08 · n=2740 · avgR neto -0.083 [-0.119, -0.048] · EE ingenuo 0.018 / agrupado 0.021 [-0.125, -0.041] · bruto +0.015 · acierto 46% · duración mediana 7.0 días

Control nulo: media -0.065, p95 -0.030

**Robustez** (informativa, no decide): costos ×1.5 → -0.132 [-0.168, -0.097] · sin las 27 mejores → -0.118 [-0.151, -0.086]

| Tramo | n | avgR neto |
|---|---|---|
| 2005-01-17 → 2010-05-07 | 685 | -0.078 |
| 2010-05-07 → 2015-08-25 | 685 | -0.054 |
| 2015-08-27 → 2020-08-21 | 685 | -0.058 |
| 2020-08-27 → 2025-08-29 | 685 | -0.144 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| GLD | 260 | +0.012 | [-0.114, +0.138] |
| SLV | 241 | -0.026 | [-0.161, +0.109] |
| USO | 248 | -0.001 | [-0.113, +0.112] |
| CPER | 163 | -0.096 | [-0.328, +0.135] |
| SPY | 315 | -0.103 | [-0.194, -0.013] |
| QQQ | 307 | -0.029 | [-0.121, +0.063] |
| IEF | 277 | -0.178 | [-0.294, -0.063] |
| EURUSD | 200 | -0.177 | [-0.292, -0.062] |
| USDJPY | 194 | -0.129 | [-0.248, -0.011] |
| GBPUSD | 193 | -0.135 | [-0.251, -0.018] |
| AUDUSD | 165 | -0.106 | [-0.226, +0.014] |
| USDBRL | 177 | -0.080 | [-0.203, +0.042] |

## Holdout

No se miró: desarrollo no pasó el criterio.
