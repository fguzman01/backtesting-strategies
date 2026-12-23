# 2026-12-23-desbalance-cuarto-hora-15m — RECHAZADA

- **Estrategia:** `desbalance_cuarto_hora` {"ventana": 720, "pct_alto": 0.9, "pct_bajo": 0.1, "atr_n": 14, "stop_atr": 1.5}
- **Universo:** futures · 15m · dinámico: los 20 más operados de cada mes, incluidos los retirados (175 símbolos en total)
- **Evaluada:** 2026-12-23T06:58:41+00:00 · commit `b7bd394+cambios`

## Hipótesis

Mecanismo (de la fila de la idea 34): los algoritmos periódicos operan en los límites de cada cuarto de hora; su desbalance de compra/venta se incorpora al precio a lo largo de horas, y pierde el que ejecuta al mercado en esos instantes. Signo deducido del mecanismo, la fuente no se pudo leer (2+ corridas con arxiv.org/pdf/2607.09426 inaccesible; regla de fuentes ilegibles de `investigador.md`): LARGO si el desbalance de compra es extremo alto, CORTO si extremo bajo (continuación: «se incorpora a lo largo de horas»). Un solo signo: el contrario NO se prueba aparte, hacerlo sería snooping.
Regla, UNA sola configuración fijada antes de correr: en cada vela de 15m que abre en el minuto 00 de la hora, D = (2·taker_buy_base − volume) / volume y pD = fracción de los 720 (30 × 24) valores ANTERIORES de D de las velas de minuto 00 que son <= al de hoy (la actual no entra en su referencia; ventana completa). pD >= 0.90: LARGO; pD <= 0.10: CORTO. Entrada en la apertura de la vela siguiente, stop 1.5 ATR(14) de 1h (velas de 1h completas armadas con las de 15m; la hora en curso no entra), sin objetivo ni trailing, tope 48 velas de 15m (12 h), una posición por símbolo, cupo 3 por dirección. Costos 0.1 % por lado (comisión + deslizamiento) y funding. No se prueban otros percentiles, ventanas, stops ni topes, ni minutos distintos del 00.
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla. Ventana desde 2023-01 (15m de 20 símbolos desde 2020 es mucho dato para un cribado; el corte se fija acá, sin mirar resultados).
Riesgos declarados: (1) evidencia C (preprint, R² ≈ 3 %, AUC ≈ 0.6, sin costos visibles) y signo deducido, no leído; (2) la comisión (0.2 % ida y vuelta) contra un stop de 1.5 ATR de 1h es el riesgo central: puede comerse todo el edge en R; (3) las señales se agrupan en horas de estrés de todo el mercado: el IC de ±2 EE es optimista, mirar tramos; (4) las columnas de tomadores (#142) siguen sin confirmarse en Actions (`metricas-confirmar.yml`, dueño Felipe): si el orden difiriera, el resultado no se lee; (5) el nulo del mismo mes es el contrapeso del sesgo de beta.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 300 | 12576 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | -0.113 [-0.139, -0.088] | ❌ |
| ajustado por 5 prueba(s) de la familia: avgR − 2.58 EE > 0 | -0.113 − 2.58×0.013 = -0.146 | ❌ |
| concluyente (muestra, modelos, tramos) | sí | ✅ |
| tramos positivos ≥ 3 | 0/4 | ❌ |
| supera el percentil 95 del control nulo | -0.113 vs p95 -0.094 | ❌ |
| alcance: duración mediana ≤ 14 días | 0.5 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (-0.113 [-0.139, -0.088]); desarrollo: falla «ajustado por 5 prueba(s) de la familia: avgR − 2.58 EE > 0» (-0.113 − 2.58×0.013 = -0.146); desarrollo: falla «tramos positivos ≥ 3» (0/4); desarrollo: falla «supera el percentil 95 del control nulo» (-0.113 vs p95 -0.094)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `flujo_tomadores`:** 5 (esta incluida)
  - `2026-12-16-flujo-sostenido-1d`: RECHAZADA, desarrollo +0.017
  - `2026-12-17-ticket-grande-1d`: RECHAZADA, desarrollo +0.018
  - `2026-12-18-frenesi-minorista-1d`: RECHAZADA, desarrollo -0.041
  - `2026-12-22-flujo-lider-1d`: RECHAZADA, desarrollo -0.014
- **Holdout contaminado:** no
- **Pre-registro:** commit `b7bd394` del 2026-12-23T06:43:03Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -1439.74 R

## Desarrollo

Ventana 2023-01-01 → 2025-09-08 · n=12576 · avgR neto -0.113 [-0.139, -0.088] · bruto +0.006 · acierto 38% · duración mediana 0.5 días

Control nulo: media -0.121, p95 -0.094

**Robustez** (informativa, no decide): costos ×1.5 → -0.173 [-0.199, -0.148] · sin las 10 mejores → -0.126 [-0.149, -0.103]

| Tramo | n | avgR neto |
|---|---|---|
| 2023-01-01 → 2023-08-31 | 3144 | -0.126 |
| 2023-08-31 → 2024-04-21 | 3144 | -0.127 |
| 2024-04-21 → 2025-01-16 | 3144 | -0.087 |
| 2025-01-16 → 2025-09-08 | 3144 | -0.113 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000BONKUSDT | 131 | -0.170 | [-0.396, +0.055] |
| 1000FLOKIUSDT | 92 | -0.076 | [-0.331, +0.179] |
| 1000LUNCUSDT | 34 | -0.253 | [-0.673, +0.166] |
| 1000PEPEUSDT | 655 | -0.090 | [-0.184, +0.004] |
| 1000RATSUSDT | 27 | -0.015 | [-0.545, +0.515] |
| 1000SATSUSDT | 86 | -0.068 | [-0.315, +0.179] |
| 1000SHIBUSDT | 295 | -0.142 | [-0.304, +0.021] |
| 1MBABYDOGEUSDT | 32 | +0.207 | [-0.365, +0.778] |
| AAVEUSDT | 152 | -0.217 | [-0.408, -0.026] |
| ADAUSDT | 619 | -0.106 | [-0.201, -0.011] |
| APEUSDT | 32 | -0.434 | [-0.711, -0.157] |
| APTUSDT | 141 | -0.038 | [-0.238, +0.161] |
| ARBUSDT | 215 | -0.091 | [-0.290, +0.108] |
| ARKUSDT | 22 | -0.463 | [-0.905, -0.020] |
| ARPAUSDT | 34 | -0.185 | [-0.589, +0.219] |
| AUCTIONUSDT | 26 | -0.074 | [-0.523, +0.376] |
| AVAXUSDT | 447 | -0.099 | [-0.217, +0.018] |
| AXSUSDT | 38 | +0.179 | [-0.389, +0.746] |
| BAKEUSDT | 26 | +0.098 | [-0.560, +0.757] |
| BCHUSDT | 227 | -0.173 | [-0.341, -0.005] |
| BIGTIMEUSDT | 17 | -0.272 | [-0.910, +0.367] |
| BIOUSDT | 4 | -0.138 | [-0.818, +0.541] |
| BLURUSDT | 25 | -0.303 | [-0.668, +0.062] |
| BLZUSDT | 52 | +0.396 | [-0.144, +0.936] |
| BNBUSDT | 824 | -0.211 | [-0.309, -0.113] |
| BNTUSDT | 18 | -0.407 | [-0.884, +0.070] |
| BNXUSDT | 52 | +0.646 | [-1.501, +2.793] |
| BOMEUSDT | 105 | -0.249 | [-0.508, +0.011] |
| BTCUSDT | 650 | -0.204 | [-0.326, -0.082] |
| CFXUSDT | 82 | -0.182 | [-0.444, +0.081] |
| CHZUSDT | 23 | -0.169 | [-0.714, +0.376] |
| CKBUSDT | 23 | -0.236 | [-0.686, +0.215] |
| COMPUSDT | 34 | -0.315 | [-0.611, -0.019] |
| CRVUSDT | 42 | -0.288 | [-0.548, -0.027] |
| CTSIUSDT | 27 | -0.184 | [-0.603, +0.235] |
| DOGEUSDT | 655 | -0.173 | [-0.272, -0.073] |
| DOTUSDT | 42 | +0.249 | [-0.143, +0.641] |
| DYDXUSDT | 104 | -0.136 | [-0.430, +0.158] |
| ENAUSDT | 193 | -0.316 | [-0.485, -0.148] |
| ENSUSDT | 17 | +0.364 | [-0.252, +0.980] |
| EOSUSDT | 48 | -0.156 | [-0.477, +0.166] |
| ETCUSDT | 107 | -0.209 | [-0.445, +0.027] |
| ETHFIUSDT | 32 | +0.134 | [-0.322, +0.591] |
| ETHUSDT | 576 | -0.206 | [-0.331, -0.082] |
| FARTCOINUSDT | 120 | +0.050 | [-0.194, +0.295] |
| FETUSDT | 24 | -0.258 | [-0.677, +0.160] |
| FILUSDT | 139 | -0.188 | [-0.384, +0.007] |
| FLMUSDT | 25 | -0.252 | [-0.648, +0.144] |
| FRONTUSDT | 21 | -0.269 | [-0.754, +0.215] |
| FTMUSDT | 162 | -0.175 | [-0.368, +0.017] |
| FUNUSDT | 24 | -0.286 | [-0.722, +0.149] |
| GALAUSDT | 79 | -0.284 | [-0.555, -0.012] |
| GMTUSDT | 31 | -0.381 | [-0.779, +0.018] |
| GRTUSDT | 20 | +0.091 | [-0.460, +0.642] |
| HBARUSDT | 47 | +0.169 | [-0.259, +0.596] |
| HIGHUSDT | 17 | -0.179 | [-0.987, +0.629] |
| HYPERUSDT | 20 | +0.051 | [-0.575, +0.677] |
| HYPEUSDT | 4 | +2.289 | [-0.170, +4.748] |
| INJUSDT | 113 | -0.156 | [-0.377, +0.065] |
| JASMYUSDT | 24 | -0.060 | [-0.552, +0.431] |
| JUPUSDT | 23 | -0.274 | [-0.784, +0.235] |
| KAITOUSDT | 27 | -0.037 | [-0.522, +0.448] |
| LAYERUSDT | 19 | +0.296 | [-0.450, +1.043] |
| LDOUSDT | 62 | +0.043 | [-0.303, +0.389] |
| LINAUSDT | 64 | +0.049 | [-0.318, +0.417] |
| LINKUSDT | 363 | -0.039 | [-0.184, +0.106] |
| LPTUSDT | 36 | -0.330 | [-0.706, +0.045] |
| LQTYUSDT | 32 | -0.408 | [-0.737, -0.080] |
| LTCUSDT | 280 | -0.089 | [-0.256, +0.078] |
| MANAUSDT | 13 | -0.100 | [-0.665, +0.466] |
| MASKUSDT | 87 | +0.134 | [-0.237, +0.505] |
| MATICUSDT | 220 | -0.061 | [-0.274, +0.152] |
| MEWUSDT | 1 | -0.252 | — |
| MKRUSDT | 45 | -0.193 | [-0.503, +0.116] |
| MOODENGUSDT | 18 | +0.278 | [-0.414, +0.969] |
| MTLUSDT | 22 | -0.308 | [-0.764, +0.148] |
| MYXUSDT | 8 | +0.200 | [-0.817, +1.218] |
| NEARUSDT | 71 | -0.144 | [-0.491, +0.204] |
| NEIROUSDT | 67 | +0.074 | [-0.243, +0.391] |
| NEOUSDT | 26 | -0.531 | [-1.047, -0.016] |
| NMRUSDT | 16 | +0.025 | [-0.535, +0.585] |
| NOTUSDT | 48 | +0.031 | [-0.409, +0.471] |
| OCEANUSDT | 16 | +0.159 | [-0.794, +1.111] |
| OMUSDT | 22 | +0.111 | [-0.403, +0.624] |
| ONDOUSDT | 36 | -0.109 | [-0.544, +0.326] |
| ONGUSDT | 23 | +0.193 | [-0.475, +0.860] |
| OPUSDT | 200 | -0.004 | [-0.183, +0.176] |
| ORDIUSDT | 143 | -0.010 | [-0.206, +0.186] |
| PENGUUSDT | 21 | -0.397 | [-0.947, +0.153] |
| PEOPLEUSDT | 80 | +0.004 | [-0.268, +0.277] |
| PERPUSDT | 15 | -0.232 | [-0.996, +0.533] |
| PNUTUSDT | 88 | -0.011 | [-0.251, +0.229] |
| POPCATUSDT | 1 | -1.070 | — |
| PUMPUSDT | 19 | +0.159 | [-0.286, +0.605] |
| RAREUSDT | 19 | +0.760 | [-0.491, +2.011] |
| REEFUSDT | 24 | +0.149 | [-0.569, +0.868] |
| RNDRUSDT | 29 | -0.131 | [-0.451, +0.189] |
| RUNEUSDT | 55 | +0.187 | [-0.194, +0.568] |
| SANDUSDT | 34 | +0.069 | [-0.327, +0.466] |
| SEIUSDT | 50 | -0.106 | [-0.395, +0.183] |
| SOLUSDT | 480 | -0.070 | [-0.197, +0.058] |
| STMXUSDT | 39 | +0.059 | [-0.401, +0.519] |
| STORJUSDT | 36 | -0.151 | [-0.662, +0.359] |
| STXUSDT | 22 | -0.097 | [-0.567, +0.373] |
| SUIUSDT | 215 | -0.073 | [-0.243, +0.097] |
| SUSHIUSDT | 19 | -0.061 | [-0.573, +0.451] |
| SXPUSDT | 15 | -0.092 | [-0.765, +0.582] |
| TIAUSDT | 93 | -0.186 | [-0.408, +0.036] |
| TOMOUSDT | 61 | -0.200 | [-0.527, +0.127] |
| TONUSDT | 18 | -0.099 | [-0.724, +0.526] |
| TRBUSDT | 107 | +0.027 | [-0.248, +0.303] |
| TRUMPUSDT | 70 | +0.134 | [-0.194, +0.461] |
| TURBOUSDT | 2 | -1.078 | [-1.078, -1.077] |
| UMAUSDT | 20 | -0.295 | [-0.654, +0.064] |
| UNFIUSDT | 18 | +0.573 | [-0.377, +1.522] |
| UNIUSDT | 37 | -0.142 | [-0.530, +0.247] |
| UXLINKUSDT | 24 | -0.026 | [-0.485, +0.433] |
| VIRTUALUSDT | 11 | -0.603 | [-1.135, -0.071] |
| VOXELUSDT | 14 | -0.210 | [-0.636, +0.217] |
| WAVESUSDT | 41 | +0.127 | [-0.494, +0.748] |
| WIFUSDT | 224 | -0.134 | [-0.296, +0.028] |
| WLDUSDT | 190 | -0.033 | [-0.210, +0.145] |
| XLMUSDT | 53 | -0.140 | [-0.477, +0.196] |
| XRPUSDT | 391 | -0.205 | [-0.326, -0.083] |

33 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
