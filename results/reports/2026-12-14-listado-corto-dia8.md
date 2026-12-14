# 2026-12-14-listado-corto-dia8 — RECHAZADA

- **Estrategia:** `listado_corto_tardio` {"dia_senal": 7, "atr_n": 7, "stop_atr": 2.0}
- **Universo:** futures · 1d · listados: días 7–7 desde el listado de cada perpetuo, incluidos los retirados (902 símbolos en total)
- **Evaluada:** 2026-12-14T06:57:02+00:00 · commit `0aee060`

## Hipótesis

Mecanismo: la caída de un listado no termina en la primera semana; en el estudio de eventos la mediana pasa de −11.5 % a 7 d a −21.5 % a 30 d. La presión de venta llega escalonada: pierde el tenedor que sostiene la novedad y el que no pudo vender en corto al principio.
Regla, UNA sola configuración fijada antes de correr: el día 1 es la primera vela diaria de cada perpetuo de `results/universo/listados.json` (retirados incluidos). La señal sale en el cierre del día 7 y el motor entra CORTO en la apertura del día 8 (`universo.listados: {desde_dia: 7, hasta_dia: 7}`). Stop = 2 × ATR(7) de las velas diarias del propio perpetuo hasta el cierre del día 7 (con sólo 7 velas no hay ATR(14): se fija ATR(7) antes de mirar nada). Sin objetivo ni trailing: sale el stop o el timeout. Costos 0.1 % por lado (comisión + deslizamiento) y funding. No se prueban otros días de entrada, otros stops, otros topes ni el sentido inverso.
DESVÍO DECLARADO respecto de la idea: la idea decía tope 21 velas. Con stop 2 ATR y sin objetivo, una parte grande de las operaciones termina en el timeout, y la evaluación exige duración mediana ≤ 14 días (alcance, 2026-11-17): con tope 21 la mediana podría quedar en 21 y la spec se rechazaría sola por diseño (lección de `2026-11-01-trend1d-chandelier-14d`). Se fija `timeout_velas: 14` (sale hacia el día 22), decidido por el alcance y no por datos; no se mira nada antes.
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla y los mismos parámetros.
Riesgos declarados: (1) evidencia C+: spot y sin costos; (2) «rescatar» la madre rechazada: se fijan día 8, 2 ATR(7) y 14 velas y no se prueban otros; (3) squeeze y funding en un corto de semanas, con huecos sobre el stop; (4) liquidez de tokens chicos: 0.05 % de deslizamiento probablemente subestima; (5) los listados se agrupan en el tiempo y en regímenes: las entradas se correlacionan y el IC de ±2 EE es optimista; (6) outliers al alza dominan la media; los tramos y el nulo son el contrapeso; (7) tokens retirados: entran con su historia hasta el retiro; (8) si n < `n_minimo` es NO_CONCLUYENTE, no se afloja.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 200 | 282 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | +0.060 [-0.024, +0.144] | ❌ |
| ajustado por 2 prueba(s) de la familia: avgR − 2.24 EE > 0 | +0.060 − 2.24×0.042 = -0.035 | ❌ |
| concluyente (muestra, modelos, tramos) | sí | ✅ |
| tramos positivos ≥ 3 | 4/4 | ✅ |
| supera el percentil 95 del control nulo | +0.060 vs p95 +0.048 | ✅ |
| alcance: duración mediana ≤ 14 días | 14.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (+0.060 [-0.024, +0.144]); desarrollo: falla «ajustado por 2 prueba(s) de la familia: avgR − 2.24 EE > 0» (+0.060 − 2.24×0.042 = -0.035)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `listados`:** 2 (esta incluida)
  - `2026-12-07-listado-corto-dia2`: RECHAZADA, desarrollo +0.086
- **Holdout contaminado:** no
- **Pre-registro:** commit `0aee060` del 2026-12-14T06:41:06Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -6.64 R

## Desarrollo

Ventana 2020-02-01 → 2025-09-08 · n=282 · avgR neto +0.060 [-0.024, +0.144] · bruto +0.057 · acierto 62% · duración mediana 14.0 días

Control nulo: media -0.019, p95 +0.048

**Robustez** (informativa, no decide): costos ×1.5 → +0.057 [-0.027, +0.141] · sin las 10 mejores → +0.002 [-0.077, +0.080]

| Tramo | n | avgR neto |
|---|---|---|
| 2020-02-07 → 2021-08-19 | 71 | +0.027 |
| 2021-08-26 → 2023-07-31 | 71 | +0.116 |
| 2023-08-04 → 2024-10-07 | 70 | +0.030 |
| 2024-10-28 → 2025-09-08 | 70 | +0.066 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000BONKUSDT | 1 | -0.986 | — |
| 1000BTTCUSDT | 1 | -0.179 | — |
| 1000CATUSDT | 1 | -0.143 | — |
| 1000CHEEMSUSDT | 1 | -0.976 | — |
| 1000LUNCUSDT | 1 | -0.157 | — |
| 1000RATSUSDT | 1 | +0.370 | — |
| 1000SATSUSDT | 1 | -0.319 | — |
| 1000SHIBUSDT | 1 | +0.450 | — |
| 1000XECUSDT | 1 | +0.141 | — |
| 1INCHUSDT | 1 | +0.058 | — |
| 1MBABYDOGEUSDT | 1 | -1.010 | — |
| A2ZUSDT | 1 | -1.004 | — |
| ACTUSDT | 1 | +0.184 | — |
| ADAUSDT | 1 | -0.817 | — |
| AERGOUSDT | 1 | -1.005 | — |
| AEROUSDT | 1 | +0.379 | — |
| AEVOUSDT | 1 | -1.072 | — |
| AGIXUSDT | 1 | -0.998 | — |
| AGTUSDT | 1 | +0.330 | — |
| AI16ZUSDT | 1 | +0.816 | — |
| AIOUSDT | 1 | +0.236 | — |
| AIUSDT | 1 | +0.089 | — |
| AKROUSDT | 1 | -0.966 | — |
| ALGOUSDT | 1 | +0.361 | — |
| ALICEUSDT | 1 | -0.203 | — |
| ALPINEUSDT | 1 | +0.593 | — |
| ALTUSDT | 1 | -0.356 | — |
| ANCUSDT | 1 | +0.380 | — |
| ANTUSDT | 1 | +1.043 | — |
| APEUSDT | 1 | +0.419 | — |
| API3USDT | 1 | +1.063 | — |
| APTUSDT | 1 | +1.368 | — |
| ARBUSDT | 1 | +0.087 | — |
| ARCUSDT | 1 | +0.952 | — |
| ARKMUSDT | 1 | +1.234 | — |
| ARKUSDT | 1 | +0.042 | — |
| ARPAUSDT | 1 | -0.986 | — |
| ASTRUSDT | 1 | +0.853 | — |
| ATHUSDT | 1 | -0.280 | — |
| AUDIOUSDT | 1 | +0.816 | — |
| AXLUSDT | 1 | +0.372 | — |
| BADGERUSDT | 1 | +0.122 | — |
| BAKEUSDT | 1 | +0.156 | — |
| BALUSDT | 1 | +0.460 | — |
| BANANAUSDT | 1 | +0.617 | — |
| BASUSDT | 1 | +0.027 | — |
| BBUSDT | 1 | -1.000 | — |
| BDXNUSDT | 1 | +0.362 | — |
| BELUSDT | 1 | -0.536 | — |
| BERAUSDT | 1 | -0.466 | — |
| BIGTIMEUSDT | 1 | +0.014 | — |
| BLUEBIRDUSDT | 1 | +0.482 | — |
| BLURUSDT | 1 | +0.865 | — |
| BNBUSDT | 1 | +0.996 | — |
| BNTUSDT | 1 | +0.030 | — |
| BNXUSDT | 1 | -0.005 | — |
| BOMEUSDT | 1 | +0.088 | — |
| BTCDOMUSDT | 1 | +0.465 | — |
| BTCSTUSDT | 1 | +0.010 | — |
| BTSUSDT | 1 | -0.909 | — |
| BULLAUSDT | 1 | -0.988 | — |
| BUSDT | 1 | +0.103 | — |
| BZRXUSDT | 1 | +1.051 | — |
| C98USDT | 1 | +0.505 | — |
| CELOUSDT | 1 | +0.177 | — |
| CELRUSDT | 1 | +0.960 | — |
| CETUSUSDT | 1 | -0.182 | — |
| CHESSUSDT | 1 | -0.121 | — |
| CHILLGUYUSDT | 1 | +1.184 | — |
| CHZUSDT | 1 | -0.943 | — |
| CKBUSDT | 1 | -0.991 | — |
| COCOSUSDT | 1 | +0.968 | — |
| COMBOUSDT | 1 | +0.451 | — |
| COMPUSDT | 1 | +0.850 | — |
| COSUSDT | 1 | -0.372 | — |
| COTIUSDT | 1 | -0.964 | — |
| COWUSDT | 1 | -0.070 | — |
| CTKUSDT | 1 | -0.180 | — |
| CTSIUSDT | 1 | -0.994 | — |
| CUDISUSDT | 1 | -0.423 | — |
| CVCUSDT | 1 | +0.363 | — |
| CVXUSDT | 1 | -1.005 | — |
| CYBERUSDT | 1 | -1.010 | — |
| DAMUSDT | 1 | +0.011 | — |
| DARUSDT | 1 | +0.922 | — |
| DASHUSDT | 1 | +1.444 | — |
| DEFIUSDT | 1 | +0.335 | — |
| DFUSDT | 1 | +0.399 | — |
| DGBUSDT | 1 | +0.071 | — |
| DMCUSDT | 1 | +0.739 | — |
| DODOUSDT | 1 | +0.162 | — |
| DODOXUSDT | 1 | +0.487 | — |
| DOGEUSDT | 1 | -0.271 | — |
| DOODUSDT | 1 | +0.528 | — |
| DOTECOUSDT | 1 | -0.916 | — |
| DUSKUSDT | 1 | -1.013 | — |
| DYDXUSDT | 1 | -0.996 | — |
| DYMUSDT | 1 | +0.405 | — |
| EDUUSDT | 1 | -0.165 | — |
| EGLDUSDT | 1 | +0.490 | — |
| ENAUSDT | 1 | +0.375 | — |
| ENJUSDT | 1 | +0.193 | — |
| ENSUSDT | 1 | +0.488 | — |
| EPICUSDT | 1 | +0.341 | — |
| EPTUSDT | 1 | -0.013 | — |
| ERAUSDT | 1 | +0.415 | — |
| ETHFIUSDT | 1 | -1.001 | — |
| ETHWUSDT | 1 | +0.250 | — |
| FETUSDT | 1 | -0.978 | — |
| FISUSDT | 1 | +0.441 | — |
| FLOWUSDT | 1 | +0.895 | — |
| FLUXUSDT | 1 | -0.503 | — |
| FOOTBALLUSDT | 1 | +0.623 | — |
| FORMUSDT | 1 | +0.542 | — |
| FORTHUSDT | 1 | +0.117 | — |
| FRONTUSDT | 1 | +0.380 | — |
| FTTUSDT | 1 | +0.910 | — |
| FUSDT | 1 | -0.141 | — |
| FXSUSDT | 1 | -0.982 | — |
| GALAUSDT | 1 | -0.039 | — |
| GALUSDT | 1 | -0.253 | — |
| GASUSDT | 1 | -1.003 | — |
| GHSTUSDT | 1 | +0.570 | — |
| GMTUSDT | 1 | -1.001 | — |
| GOATUSDT | 1 | -0.979 | — |
| GRIFFAINUSDT | 1 | -0.988 | — |
| GRTUSDT | 1 | +0.094 | — |
| GTCUSDT | 1 | +0.238 | — |
| GUSDT | 1 | +0.817 | — |
| HBARUSDT | 1 | -0.996 | — |
| HFTUSDT | 1 | -1.012 | — |
| HIFIUSDT | 1 | +0.088 | — |
| HIGHUSDT | 1 | -0.998 | — |
| HMSTRUSDT | 1 | +0.382 | — |
| HNTUSDT | 1 | -0.004 | — |
| HOOKUSDT | 1 | +0.643 | — |
| HOTUSDT | 1 | +1.293 | — |
| HUMAUSDT | 1 | -0.180 | — |
| ICNTUSDT | 1 | +0.331 | — |
| ICPUSDT | 1 | +0.470 | — |
| IDEXUSDT | 1 | +0.043 | — |
| IDUSDT | 1 | +0.086 | — |
| IMXUSDT | 1 | +1.917 | — |
| INJUSDT | 1 | +0.794 | — |
| IOTXUSDT | 1 | +0.071 | — |
| IOUSDT | 1 | +0.390 | — |
| JASMYUSDT | 1 | +0.758 | — |
| JELLYJELLYUSDT | 1 | -0.008 | — |
| JOEUSDT | 1 | -0.510 | — |
| JSTUSDT | 1 | -0.092 | — |
| JTOUSDT | 1 | +0.785 | — |
| JUPUSDT | 1 | +0.258 | — |
| KAIAUSDT | 1 | +0.236 | — |
| KAITOUSDT | 1 | +0.464 | — |
| KAVAUSDT | 1 | -0.982 | — |
| KEEPUSDT | 1 | -1.037 | — |
| KEYUSDT | 1 | -1.015 | — |
| KLAYUSDT | 1 | +0.041 | — |
| KNCUSDT | 1 | -1.123 | — |
| KOMAUSDT | 1 | -0.995 | — |
| KSMUSDT | 1 | -1.002 | — |
| LAYERUSDT | 1 | -0.577 | — |
| LDOUSDT | 1 | +1.066 | — |
| LENDUSDT | 1 | -0.964 | — |
| LINEAUSDT | 1 | +0.065 | — |
| LITUSDT | 1 | -0.031 | — |
| LOOMUSDT | 1 | +0.524 | — |
| LPTUSDT | 1 | +0.010 | — |
| LRCUSDT | 1 | +0.229 | — |
| LSKUSDT | 1 | -0.064 | — |
| LUMIAUSDT | 1 | +0.462 | — |
| LUNAUSDT | 1 | -0.976 | — |
| MANAUSDT | 1 | +0.033 | — |
| MANTAUSDT | 1 | +0.507 | — |
| MASKUSDT | 1 | +0.039 | — |
| MAVUSDT | 1 | +0.564 | — |
| MBLUSDT | 1 | +0.332 | — |
| MBOXUSDT | 1 | +0.177 | — |
| MDTUSDT | 1 | +0.202 | — |
| MEWUSDT | 1 | -0.999 | — |
| MKRUSDT | 1 | -0.059 | — |
| MOCAUSDT | 1 | -1.051 | — |
| MOVRUSDT | 1 | -0.118 | — |
| MTLUSDT | 1 | +0.738 | — |
| MUSDT | 1 | +0.729 | — |
| MYROUSDT | 1 | +0.511 | — |
| NAORISUSDT | 1 | +0.326 | — |
| NEOUSDT | 1 | +1.678 | — |
| NFPUSDT | 1 | +0.342 | — |
| NMRUSDT | 1 | -1.020 | — |
| NOTUSDT | 1 | -0.999 | — |
| NUUSDT | 1 | -1.003 | — |
| OCEANUSDT | 1 | +0.432 | — |
| OGUSDT | 1 | +0.457 | — |
| OMGUSDT | 1 | -0.492 | — |
| OMNIUSDT | 1 | +0.663 | — |
| OMUSDT | 1 | -0.957 | — |
| ONGUSDT | 1 | +0.524 | — |
| OPUSDT | 1 | +0.910 | — |
| ORDIUSDT | 1 | +0.035 | — |
| OXTUSDT | 1 | -0.320 | — |
| PARTIUSDT | 1 | +0.408 | — |
| PENDLEUSDT | 1 | +1.552 | — |
| PENGUUSDT | 1 | -0.995 | — |
| PEOPLEUSDT | 1 | +1.050 | — |
| PERPUSDT | 1 | -0.138 | — |
| PHBUSDT | 1 | +0.686 | — |
| PIXELUSDT | 1 | -0.900 | — |
| POLUSDT | 1 | +0.500 | — |
| POLYXUSDT | 1 | +0.228 | — |
| PONKEUSDT | 1 | -0.991 | — |
| PORT3USDT | 1 | +0.338 | — |
| PORTALUSDT | 1 | +0.370 | — |
| POWRUSDT | 1 | -0.967 | — |
| PROMPTUSDT | 1 | -0.491 | — |
| PROMUSDT | 1 | +0.642 | — |
| PROVEUSDT | 1 | +0.754 | — |
| PYTHUSDT | 1 | +0.144 | — |
| QNTUSDT | 1 | +2.223 | — |
| QTUMUSDT | 1 | +0.385 | — |
| RAREUSDT | 1 | +0.697 | — |
| RAYUSDT | 1 | -1.034 | — |
| RDNTUSDT | 1 | -1.007 | — |
| REDUSDT | 1 | -0.171 | — |
| RENDERUSDT | 1 | +1.009 | — |
| RENUSDT | 1 | +0.928 | — |
| REZUSDT | 1 | +0.645 | — |
| RLCUSDT | 1 | -1.006 | — |
| RNDRUSDT | 1 | -1.004 | — |
| ROSEUSDT | 1 | -1.112 | — |
| SCRTUSDT | 1 | +0.046 | — |
| SCRUSDT | 1 | -0.241 | — |
| SCUSDT | 1 | +0.313 | — |
| SKATEUSDT | 1 | +0.047 | — |
| SKLUSDT | 1 | +0.688 | — |
| SLERFUSDT | 1 | +0.376 | — |
| SLPUSDT | 1 | -0.284 | — |
| SNXUSDT | 1 | +0.522 | — |
| SOLUSDT | 1 | +0.275 | — |
| SPELLUSDT | 1 | +0.907 | — |
| SPKUSDT | 1 | +0.901 | — |
| STGUSDT | 1 | +0.143 | — |
| STMXUSDT | 1 | -0.954 | — |
| STRAXUSDT | 1 | +0.280 | — |
| STRKUSDT | 1 | -0.916 | — |
| SUPERUSDT | 1 | -1.034 | — |
| SUSDT | 1 | +0.797 | — |
| SXPUSDT | 1 | -0.900 | — |
| TAGUSDT | 1 | -0.993 | — |
| TANSSIUSDT | 1 | +0.092 | — |
| TAUSDT | 1 | +0.224 | — |
| THETAUSDT | 1 | +0.147 | — |
| TLMUSDT | 1 | -1.003 | — |
| TNSRUSDT | 1 | +0.176 | — |
| TOMOUSDT | 1 | +1.111 | — |
| TOWNSUSDT | 1 | +0.419 | — |
| TRUUSDT | 1 | +0.733 | — |
| TSTUSDT | 1 | +0.120 | — |
| TURBOUSDT | 1 | +0.408 | — |
| TUSDT | 1 | +0.442 | — |
| UNFIUSDT | 1 | -0.198 | — |
| UNIUSDT | 1 | +0.499 | — |
| USUALUSDT | 1 | +0.643 | — |
| UXLINKUSDT | 1 | -0.014 | — |
| VICUSDT | 1 | +0.376 | — |
| VVVUSDT | 1 | -0.108 | — |
| WAVESUSDT | 1 | +0.357 | — |
| WCTUSDT | 1 | +0.197 | — |
| WLDUSDT | 1 | +0.683 | — |
| WOOUSDT | 1 | +0.488 | — |
| WUSDT | 1 | +0.600 | — |
| XAIUSDT | 1 | +0.707 | — |
| XEMUSDT | 1 | +1.975 | — |
| XMRUSDT | 1 | -0.915 | — |
| XVGUSDT | 1 | +0.654 | — |
| XVSUSDT | 1 | +0.279 | — |
| YFIUSDT | 1 | -1.042 | — |
| ZECUSDT | 1 | +1.655 | — |
| ZENUSDT | 1 | +0.545 | — |
| ZILUSDT | 1 | -0.237 | — |
| ZKUSDT | 1 | +0.325 | — |
| ZRXUSDT | 1 | -1.002 | — |

271 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
