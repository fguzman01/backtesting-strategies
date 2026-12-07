# 2026-12-07-listado-corto-dia2 — RECHAZADA

- **Estrategia:** `listado_corto` {"stop_pct": 0.25}
- **Universo:** futures · 1d · listados: días 1–1 desde el listado de cada perpetuo, incluidos los retirados (902 símbolos en total)
- **Evaluada:** 2026-12-07T06:54:50+00:00 · commit `1fd041d`

## Hipótesis

Mecanismo: el listado concentra atención y flujo minorista nuevo en pocos días; los primeros compradores pagan la novedad (pico en el día 1 o pocos días después) y el precio se corrige cuando el flujo se agota. Quien compra el pico pierde y el corto cobra. Hay una asimetría de lado: en un perpetuo recién listado casi no hay historia ni precio de referencia, y el corto lo opera quien tiene a quién vender (el préstamo no es un problema en perpetuos).
Regla, UNA sola configuración fijada antes de correr, tomada de la idea y de la dirección común de las fuentes (no de datos): el día 1 es la primera vela diaria de cada perpetuo de `results/universo/listados.json` (todos los perpetuos USDT, retirados incluidos). La señal sale en el cierre del día 1 y el motor entra CORTO en la apertura del día 2. Stop a `stop_pct` × cierre del día 1 (≈ 25 % del precio) por encima de la entrada real ( amplio a propósito porque los listados son muy volátiles y un ATR no existe con una vela; el riesgo por trade es grande en precio, así que la comisión pesa muy poco en R). Sin objetivo ni trailing; tope 7 velas diarias (sale el stop o el timeout). Costos: 0.1 % por lado (0.05 % comisión + 0.05 % deslizamiento: los primeros días tienen spreads anchos) y funding de futuros (cobra al corto si el funding es negativo). Sentido: el de las fuentes; el inverso (largo) NO se prueba, ni otros días de entrada, ni otros topes ni stops.
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): mide sólo desarrollo, con el criterio de desarrollo completo y sin mirar nunca el holdout. Si pasa todo, queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla y los mismos parámetros.
Ventana: desde 2020-02-01. Los perpetuos que ya existían antes de que empiecen los datos (2020-01) figuran con fecha de listado 2020-01-01 por truncamiento, no porque se hayan listado ese día: su señal del «día 1» cae antes de la ventana y se anula sola; así no entra ningún listado falso.
Riesgos declarados: (1) evidencia C: lo único académico es spot y sobre anuncios, lo de perpetuos son informes de industria con métricas distintas y sin costos; (2) squeeze: un token que se dispara los primeros días corta con pérdida de 1 R completa (stop 25 %) y puede haber huecos por encima del stop; (3) liquidez y llenado de los primeros días: la apertura del día 2 puede no ser ejecutable al precio simulado y el corto puede no tener volumen real (el deslizamiento de 0.05 % probablemente subestima); (4) los listados se agrupan en el tiempo (2025-26 tiene 508 de 902) y en regímenes de mercado: las entradas se correlacionan y el IC de ±2 EE es optimista; (5) el retorno medio de un listado puede estar dominado por pocos outliers al alza (media +27 % en IOSG, mediana +4.1 %): el cupo y los tramos son el contrapeso; (6) sesgo de supervivencia inverso: los retirados están incluidos, así que el universo es el correcto, pero un token retirado deja de tener velas y su trade termina en FIN o sin resolver.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 200 | 447 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | +0.086 [-0.003, +0.175] | ❌ |
| ajustado por 1 prueba(s) de la familia: avgR − 1.96 EE > 0 | +0.086 − 1.96×0.045 = -0.002 | ❌ |
| concluyente (muestra, modelos, tramos) | los tramos no coinciden en signo (2020-02-01:+0.14R 2022-02-11:+0.12R 2024-01-19:+0.10R 2025-01-23:-0.02R): depende del régimen | ❌ |
| tramos positivos ≥ 3 | 3/4 | ✅ |
| supera el percentil 95 del control nulo | +0.086 vs p95 +0.038 | ✅ |
| alcance: duración mediana ≤ 14 días | 7.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (+0.086 [-0.003, +0.175]); desarrollo: falla «ajustado por 1 prueba(s) de la familia: avgR − 1.96 EE > 0» (+0.086 − 1.96×0.045 = -0.002); desarrollo: falla «concluyente (muestra, modelos, tramos)» (los tramos no coinciden en signo (2020-02-01:+0.14R 2022-02-11:+0.12R 2024-01-19:+0.10R 2025-01-23:-0.02R): depende del régimen)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `listados`:** 1 (esta incluida)
- **Holdout contaminado:** no
- **Pre-registro:** commit `1fd041d` del 2026-12-07T06:42:25Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -14.48 R

## Desarrollo

Ventana 2020-02-01 → 2025-09-08 · n=447 · avgR neto +0.086 [-0.003, +0.175] · bruto +0.109 · acierto 58% · duración mediana 7.0 días

Control nulo: media -0.017, p95 +0.038

**Robustez** (informativa, no decide): costos ×1.5 → +0.082 [-0.007, +0.171] · sin las 10 mejores → +0.037 [-0.049, +0.122]

| Tramo | n | avgR neto |
|---|---|---|
| 2020-02-01 → 2022-01-27 | 112 | +0.139 |
| 2022-02-11 → 2024-01-10 | 112 | +0.118 |
| 2024-01-19 → 2025-01-21 | 112 | +0.104 |
| 2025-01-23 → 2025-09-04 | 111 | -0.018 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000000MOGUSDT | 1 | -0.386 | — |
| 1000BONKUSDT | 1 | +0.506 | — |
| 1000BTTCUSDT | 1 | -0.141 | — |
| 1000CATUSDT | 1 | -0.996 | — |
| 1000CHEEMSUSDT | 1 | -0.080 | — |
| 1000FLOKIUSDT | 1 | +0.405 | — |
| 1000LUNCUSDT | 1 | +1.133 | — |
| 1000PEPEUSDT | 1 | +2.106 | — |
| 1000RATSUSDT | 1 | +1.214 | — |
| 1000SATSUSDT | 1 | -0.993 | — |
| 1000SHIBUSDT | 1 | +1.917 | — |
| 1000WHYUSDT | 1 | +0.792 | — |
| 1000XECUSDT | 1 | +0.276 | — |
| 1000XUSDT | 1 | +1.170 | — |
| 1INCHUSDT | 1 | +1.967 | — |
| 1MBABYDOGEUSDT | 1 | -1.044 | — |
| A2ZUSDT | 1 | -1.010 | — |
| ACEUSDT | 1 | +0.100 | — |
| ACHUSDT | 1 | +0.810 | — |
| ACXUSDT | 1 | +1.028 | — |
| ADAUSDT | 1 | -0.388 | — |
| AEROUSDT | 1 | -0.992 | — |
| AEVOUSDT | 1 | +0.683 | — |
| AGIXUSDT | 1 | +0.033 | — |
| AGTUSDT | 1 | -0.166 | — |
| AI16ZUSDT | 1 | +1.660 | — |
| AINUSDT | 1 | -1.012 | — |
| AIOTUSDT | 1 | -0.959 | — |
| AIOUSDT | 1 | +0.649 | — |
| AIUSDT | 1 | -0.129 | — |
| AIXBTUSDT | 1 | -0.490 | — |
| AKROUSDT | 1 | -0.263 | — |
| AKTUSDT | 1 | -0.029 | — |
| ALCHUSDT | 1 | +1.583 | — |
| ALGOUSDT | 1 | -0.235 | — |
| ALICEUSDT | 1 | +1.380 | — |
| ALLUSDT | 1 | -0.652 | — |
| ALPINEUSDT | 1 | -1.003 | — |
| ALTUSDT | 1 | -1.006 | — |
| AMBUSDT | 1 | +0.153 | — |
| ANCUSDT | 1 | +0.912 | — |
| ANIMEUSDT | 1 | +1.851 | — |
| ANKRUSDT | 1 | -1.006 | — |
| ANTUSDT | 1 | -1.008 | — |
| APEUSDT | 1 | -1.030 | — |
| API3USDT | 1 | -1.018 | — |
| APTUSDT | 1 | -1.019 | — |
| ARBUSDT | 1 | -0.172 | — |
| ARCUSDT | 1 | -1.003 | — |
| ARIAUSDT | 1 | -1.052 | — |
| ARKMUSDT | 1 | +0.633 | — |
| ARKUSDT | 1 | +0.276 | — |
| ARPAUSDT | 1 | +0.635 | — |
| ARUSDT | 1 | -1.005 | — |
| ASTRUSDT | 1 | -1.008 | — |
| ATAUSDT | 1 | +1.028 | — |
| ATHUSDT | 1 | -0.282 | — |
| AUCTIONUSDT | 1 | -1.376 | — |
| AUDIOUSDT | 1 | +1.090 | — |
| AUSDT | 1 | +0.716 | — |
| AVAAIUSDT | 1 | -0.993 | — |
| AVAUSDT | 1 | +1.782 | — |
| AVAXUSDT | 1 | -1.008 | — |
| AWEUSDT | 1 | +0.246 | — |
| AXLUSDT | 1 | -0.982 | — |
| AXSUSDT | 1 | +1.009 | — |
| B3USDT | 1 | +0.854 | — |
| BABYUSDT | 1 | -1.004 | — |
| BADGERUSDT | 1 | +1.051 | — |
| BAKEUSDT | 1 | -1.008 | — |
| BALUSDT | 1 | +1.335 | — |
| BANANAUSDT | 1 | -1.008 | — |
| BANDUSDT | 1 | -0.963 | — |
| BANKUSDT | 1 | +1.051 | — |
| BASUSDT | 1 | -1.007 | — |
| BBUSDT | 1 | +0.800 | — |
| BDXNUSDT | 1 | +1.307 | — |
| BEAMXUSDT | 1 | -0.150 | — |
| BELUSDT | 1 | +0.713 | — |
| BERAUSDT | 1 | +1.263 | — |
| BICOUSDT | 1 | +0.398 | — |
| BIDUSDT | 1 | +1.646 | — |
| BIGTIMEUSDT | 1 | +1.730 | — |
| BLUEBIRDUSDT | 1 | +1.144 | — |
| BLURUSDT | 1 | +0.545 | — |
| BMTUSDT | 1 | -1.131 | — |
| BNBUSDT | 1 | +0.363 | — |
| BNTUSDT | 1 | +1.153 | — |
| BNXUSDT | 1 | -1.008 | — |
| BONDUSDT | 1 | +0.118 | — |
| BRETTUSDT | 1 | +0.337 | — |
| BSWUSDT | 1 | +0.351 | — |
| BTCDOMUSDT | 1 | +0.288 | — |
| BTCSTUSDT | 1 | -0.059 | — |
| BTRUSDT | 1 | +0.921 | — |
| BTSUSDT | 1 | -0.940 | — |
| BTTUSDT | 1 | +0.793 | — |
| BULLAUSDT | 1 | +0.962 | — |
| BUSDT | 1 | -0.992 | — |
| C98USDT | 1 | -1.006 | — |
| CAKEUSDT | 1 | -1.001 | — |
| CARVUSDT | 1 | +0.237 | — |
| CATIUSDT | 1 | +0.881 | — |
| CELOUSDT | 1 | +0.077 | — |
| CELRUSDT | 1 | +0.706 | — |
| CETUSUSDT | 1 | -1.007 | — |
| CFXUSDT | 1 | +1.235 | — |
| CGPTUSDT | 1 | -1.005 | — |
| CHESSUSDT | 1 | +0.941 | — |
| CHILLGUYUSDT | 1 | +0.726 | — |
| CHRUSDT | 1 | -1.006 | — |
| CHZUSDT | 1 | -0.238 | — |
| CKBUSDT | 1 | +0.827 | — |
| COMBOUSDT | 1 | +1.477 | — |
| COMPUSDT | 1 | +0.335 | — |
| COOKIEUSDT | 1 | -1.004 | — |
| COSUSDT | 1 | +0.439 | — |
| COTIUSDT | 1 | +0.015 | — |
| COWUSDT | 1 | +1.174 | — |
| CROSSUSDT | 1 | -1.000 | — |
| CTKUSDT | 1 | +0.364 | — |
| CTSIUSDT | 1 | +0.129 | — |
| CUDISUSDT | 1 | -1.047 | — |
| CUSDT | 1 | -1.006 | — |
| CVCUSDT | 1 | -1.058 | — |
| CVXUSDT | 1 | -0.134 | — |
| CYBERUSDT | 1 | +0.895 | — |
| DAMUSDT | 1 | +2.088 | — |
| DARUSDT | 1 | +0.709 | — |
| DASHUSDT | 1 | -0.517 | — |
| DEEPUSDT | 1 | -1.029 | — |
| DEFIUSDT | 1 | +0.733 | — |
| DEGENUSDT | 1 | +1.095 | — |
| DEGOUSDT | 1 | +0.755 | — |
| DENTUSDT | 1 | -0.964 | — |
| DFUSDT | 1 | +0.300 | — |
| DGBUSDT | 1 | +0.707 | — |
| DIAUSDT | 1 | -1.143 | — |
| DMCUSDT | 1 | -1.184 | — |
| DODOUSDT | 1 | -0.986 | — |
| DODOXUSDT | 1 | -1.014 | — |
| DOGEUSDT | 1 | +0.528 | — |
| DOGSUSDT | 1 | -1.005 | — |
| DOLOUSDT | 1 | +0.420 | — |
| DOODUSDT | 1 | +1.505 | — |
| DOTECOUSDT | 1 | +0.441 | — |
| DOTUSDT | 1 | -0.978 | — |
| DRIFTUSDT | 1 | -1.198 | — |
| DUSDT | 1 | +1.051 | — |
| DUSKUSDT | 1 | -1.014 | — |
| DYDXUSDT | 1 | -1.000 | — |
| DYMUSDT | 1 | -1.013 | — |
| EDUUSDT | 1 | +0.913 | — |
| EGLDUSDT | 1 | +1.479 | — |
| ENAUSDT | 1 | -1.011 | — |
| ENJUSDT | 1 | +0.409 | — |
| ENSUSDT | 1 | +1.103 | — |
| EPICUSDT | 1 | +0.755 | — |
| EPTUSDT | 1 | +0.743 | — |
| ERAUSDT | 1 | +0.075 | — |
| ESPORTSUSDT | 1 | -1.007 | — |
| ETHFIUSDT | 1 | -1.010 | — |
| ETHWUSDT | 1 | +0.076 | — |
| FARTCOINUSDT | 1 | +0.706 | — |
| FETUSDT | 1 | +0.193 | — |
| FHEUSDT | 1 | +0.054 | — |
| FIDAUSDT | 1 | +0.028 | — |
| FISUSDT | 1 | -1.006 | — |
| FLOWUSDT | 1 | +0.729 | — |
| FLUXUSDT | 1 | +0.200 | — |
| FOOTBALLUSDT | 1 | +0.224 | — |
| FORMUSDT | 1 | -1.003 | — |
| FORTHUSDT | 1 | +0.743 | — |
| FRONTUSDT | 1 | -1.006 | — |
| FTMUSDT | 1 | +0.269 | — |
| FTTUSDT | 1 | +0.131 | — |
| FUNUSDT | 1 | -1.346 | — |
| FUSDT | 1 | +0.129 | — |
| FXSUSDT | 1 | +0.047 | — |
| GALAUSDT | 1 | +0.807 | — |
| GALUSDT | 1 | +2.842 | — |
| GASUSDT | 1 | -0.998 | — |
| GLMRUSDT | 1 | +0.443 | — |
| GMTUSDT | 1 | -1.037 | — |
| GMXUSDT | 1 | +0.399 | — |
| GOATUSDT | 1 | -0.993 | — |
| GPSUSDT | 1 | -0.653 | — |
| GRASSUSDT | 1 | +0.541 | — |
| GRTUSDT | 1 | -1.038 | — |
| GTCUSDT | 1 | +1.301 | — |
| GUSDT | 1 | -1.009 | — |
| HBARUSDT | 1 | +0.746 | — |
| HEIUSDT | 1 | +0.795 | — |
| HEMIUSDT | 1 | -0.986 | — |
| HFTUSDT | 1 | +0.175 | — |
| HIFIUSDT | 1 | +2.334 | — |
| HIGHUSDT | 1 | +0.979 | — |
| HIPPOUSDT | 1 | -0.983 | — |
| HMSTRUSDT | 1 | +1.155 | — |
| HNTUSDT | 1 | +0.980 | — |
| HOMEUSDT | 1 | -1.102 | — |
| HOOKUSDT | 1 | -0.994 | — |
| HOTUSDT | 1 | -0.947 | — |
| HUMAUSDT | 1 | +1.649 | — |
| HUSDT | 1 | -1.161 | — |
| HYPERUSDT | 1 | -1.007 | — |
| ICNTUSDT | 1 | +0.197 | — |
| ICPUSDT | 1 | +2.202 | — |
| ICXUSDT | 1 | +0.693 | — |
| IDEXUSDT | 1 | +0.875 | — |
| IDOLUSDT | 1 | -1.062 | — |
| IDUSDT | 1 | +0.351 | — |
| ILVUSDT | 1 | +0.545 | — |
| IMXUSDT | 1 | +0.448 | — |
| INJUSDT | 1 | +0.283 | — |
| IOSTUSDT | 1 | +0.691 | — |
| IOTAUSDT | 1 | +0.811 | — |
| IOTXUSDT | 1 | +1.122 | — |
| IOUSDT | 1 | -1.016 | — |
| JASMYUSDT | 1 | +0.525 | — |
| JELLYJELLYUSDT | 1 | +1.644 | — |
| JOEUSDT | 1 | -0.142 | — |
| JSTUSDT | 1 | +0.480 | — |
| JTOUSDT | 1 | +0.878 | — |
| JUPUSDT | 1 | +0.661 | — |
| KAIAUSDT | 1 | +0.861 | — |
| KAITOUSDT | 1 | -1.029 | — |
| KASUSDT | 1 | -0.074 | — |
| KAVAUSDT | 1 | -0.268 | — |
| KDAUSDT | 1 | +0.236 | — |
| KEEPUSDT | 1 | -1.147 | — |
| KERNELUSDT | 1 | +1.379 | — |
| KEYUSDT | 1 | -1.015 | — |
| KLAYUSDT | 1 | +0.049 | — |
| KMNOUSDT | 1 | +0.799 | — |
| KNCUSDT | 1 | +0.220 | — |
| KOMAUSDT | 1 | +1.680 | — |
| KSMUSDT | 1 | +0.367 | — |
| LAYERUSDT | 1 | -1.334 | — |
| LDOUSDT | 1 | +0.413 | — |
| LENDUSDT | 1 | -0.657 | — |
| LEVERUSDT | 1 | -0.032 | — |
| LINEAUSDT | 1 | +1.226 | — |
| LISTAUSDT | 1 | -1.007 | — |
| LITUSDT | 1 | +1.229 | — |
| LOKAUSDT | 1 | +1.094 | — |
| LOOMUSDT | 1 | -1.086 | — |
| LPTUSDT | 1 | +1.046 | — |
| LQTYUSDT | 1 | -1.194 | — |
| LRCUSDT | 1 | +0.324 | — |
| LSKUSDT | 1 | -0.214 | — |
| LUNA2USDT | 1 | +1.967 | — |
| LUNAUSDT | 1 | -1.017 | — |
| MAGICUSDT | 1 | -1.001 | — |
| MANAUSDT | 1 | +0.601 | — |
| MANTAUSDT | 1 | -1.005 | — |
| MASKUSDT | 1 | +0.610 | — |
| MATICUSDT | 1 | +0.822 | — |
| MAVIAUSDT | 1 | +0.703 | — |
| MAVUSDT | 1 | -1.053 | — |
| MBLUSDT | 1 | +0.846 | — |
| MBOXUSDT | 1 | +0.746 | — |
| MDTUSDT | 1 | -1.020 | — |
| MELANIAUSDT | 1 | -1.008 | — |
| MEMEFIUSDT | 1 | -1.005 | — |
| MEMEUSDT | 1 | +0.819 | — |
| MERLUSDT | 1 | +1.003 | — |
| METISUSDT | 1 | +1.316 | — |
| MEWUSDT | 1 | +0.929 | — |
| MINAUSDT | 1 | -1.002 | — |
| MITOUSDT | 1 | -1.027 | — |
| MKRUSDT | 1 | +0.714 | — |
| MOCAUSDT | 1 | -1.097 | — |
| MOODENGUSDT | 1 | +0.359 | — |
| MOVRUSDT | 1 | +0.586 | — |
| MTLUSDT | 1 | +1.189 | — |
| MUBARAKUSDT | 1 | -1.003 | — |
| MUSDT | 1 | -1.047 | — |
| MYROUSDT | 1 | -0.993 | — |
| MYXUSDT | 1 | -1.192 | — |
| NAORISUSDT | 1 | +1.587 | — |
| NEIROETHUSDT | 1 | -1.009 | — |
| NEIROUSDT | 1 | -1.008 | — |
| NEOUSDT | 1 | +0.452 | — |
| NFPUSDT | 1 | +1.772 | — |
| NILUSDT | 1 | +1.231 | — |
| NKNUSDT | 1 | +1.794 | — |
| NMRUSDT | 1 | +0.188 | — |
| NOTUSDT | 1 | +1.331 | — |
| NULSUSDT | 1 | +0.387 | — |
| NUUSDT | 1 | +0.696 | — |
| NXPCUSDT | 1 | +0.996 | — |
| OBOLUSDT | 1 | +0.885 | — |
| OCEANUSDT | 1 | -1.034 | — |
| OGNUSDT | 1 | -0.957 | — |
| OGUSDT | 1 | +0.122 | — |
| OLUSDT | 1 | +0.559 | — |
| OMGUSDT | 1 | -0.383 | — |
| OMNIUSDT | 1 | +0.825 | — |
| OMUSDT | 1 | +0.947 | — |
| ONDOUSDT | 1 | -1.007 | — |
| ONGUSDT | 1 | +0.283 | — |
| ONTUSDT | 1 | +0.330 | — |
| OPUSDT | 1 | -1.008 | — |
| ORBSUSDT | 1 | +0.722 | — |
| ORCAUSDT | 1 | +1.086 | — |
| ORDIUSDT | 1 | -1.003 | — |
| OXTUSDT | 1 | +0.765 | — |
| PENDLEUSDT | 1 | +0.525 | — |
| PEOPLEUSDT | 1 | +1.016 | — |
| PERPUSDT | 1 | +0.770 | — |
| PHAUSDT | 1 | +0.441 | — |
| PHBUSDT | 1 | -1.005 | — |
| PIPPINUSDT | 1 | -1.013 | — |
| PIXELUSDT | 1 | -0.101 | — |
| POLUSDT | 1 | +0.087 | — |
| POLYXUSDT | 1 | -1.007 | — |
| PONKEUSDT | 1 | -1.006 | — |
| PORT3USDT | 1 | +0.326 | — |
| PORTALUSDT | 1 | +0.221 | — |
| POWRUSDT | 1 | +0.262 | — |
| PROMPTUSDT | 1 | -1.103 | — |
| PROMUSDT | 1 | +1.378 | — |
| PROVEUSDT | 1 | -1.102 | — |
| PTBUSDT | 1 | -1.060 | — |
| PUFFERUSDT | 1 | +0.221 | — |
| PUNDIXUSDT | 1 | -1.042 | — |
| QNTUSDT | 1 | +0.007 | — |
| QTUMUSDT | 1 | +0.439 | — |
| QUICKUSDT | 1 | +0.054 | — |
| QUSDT | 1 | -1.006 | — |
| RADUSDT | 1 | +0.493 | — |
| RAREUSDT | 1 | -1.135 | — |
| RAYUSDT | 1 | -0.493 | — |
| RDNTUSDT | 1 | +0.383 | — |
| REDUSDT | 1 | +0.647 | — |
| REEFUSDT | 1 | +0.653 | — |
| REIUSDT | 1 | +0.706 | — |
| RENDERUSDT | 1 | +1.088 | — |
| RENUSDT | 1 | +0.662 | — |
| RESOLVUSDT | 1 | +1.321 | — |
| REZUSDT | 1 | -1.007 | — |
| RIFUSDT | 1 | -1.217 | — |
| RLCUSDT | 1 | -0.352 | — |
| RNDRUSDT | 1 | -0.995 | — |
| RONINUSDT | 1 | +0.039 | — |
| ROSEUSDT | 1 | +0.657 | — |
| RPLUSDT | 1 | +0.785 | — |
| RSRUSDT | 1 | -1.006 | — |
| RVNUSDT | 1 | +0.448 | — |
| SAFEUSDT | 1 | +1.121 | — |
| SAGAUSDT | 1 | +1.561 | — |
| SANDUSDT | 1 | +0.410 | — |
| SANTOSUSDT | 1 | +0.673 | — |
| SAPIENUSDT | 1 | -1.026 | — |
| SCRTUSDT | 1 | -1.021 | — |
| SCRUSDT | 1 | +1.371 | — |
| SCUSDT | 1 | -0.991 | — |
| SEIUSDT | 1 | +0.448 | — |
| SFPUSDT | 1 | +0.104 | — |
| SIGNUSDT | 1 | -1.121 | — |
| SKATEUSDT | 1 | +1.053 | — |
| SKLUSDT | 1 | +0.206 | — |
| SKYAIUSDT | 1 | -0.997 | — |
| SLERFUSDT | 1 | +1.080 | — |
| SLPUSDT | 1 | +0.681 | — |
| SNTUSDT | 1 | +0.505 | — |
| SNXUSDT | 1 | +0.617 | — |
| SOLUSDT | 1 | +0.619 | — |
| SOMIUSDT | 1 | -1.006 | — |
| SONICUSDT | 1 | +0.581 | — |
| SOONUSDT | 1 | +1.366 | — |
| SPELLUSDT | 1 | +0.080 | — |
| SPKUSDT | 1 | +1.011 | — |
| SQDUSDT | 1 | +0.304 | — |
| SSVUSDT | 1 | -1.005 | — |
| STEEMUSDT | 1 | +0.014 | — |
| STGUSDT | 1 | +1.468 | — |
| STMXUSDT | 1 | -1.000 | — |
| STPTUSDT | 1 | +0.542 | — |
| STRAXUSDT | 1 | -1.139 | — |
| STRKUSDT | 1 | +0.140 | — |
| SUPERUSDT | 1 | -1.144 | — |
| SUSDT | 1 | +1.035 | — |
| SXPUSDT | 1 | -0.990 | — |
| SXTUSDT | 1 | +2.756 | — |
| SYNUSDT | 1 | -1.043 | — |
| SYSUSDT | 1 | +0.796 | — |
| TACUSDT | 1 | +1.431 | — |
| TAGUSDT | 1 | -1.005 | — |
| TAKEUSDT | 1 | -0.979 | — |
| TANSSIUSDT | 1 | -1.005 | — |
| TAOUSDT | 1 | +1.007 | — |
| TAUSDT | 1 | +1.582 | — |
| THETAUSDT | 1 | +0.579 | — |
| TIAUSDT | 1 | -0.999 | — |
| TLMUSDT | 1 | -1.008 | — |
| TNSRUSDT | 1 | -1.006 | — |
| TOMOUSDT | 1 | +0.297 | — |
| TONUSDT | 1 | -0.099 | — |
| TOWNSUSDT | 1 | +0.679 | — |
| TRBUSDT | 1 | +0.552 | — |
| TREEUSDT | 1 | +1.391 | — |
| TROYUSDT | 1 | -1.005 | — |
| TRUMPUSDT | 1 | -0.991 | — |
| TRUUSDT | 1 | +0.459 | — |
| TSTUSDT | 1 | +2.252 | — |
| TURBOUSDT | 1 | -1.007 | — |
| TUSDT | 1 | +0.538 | — |
| TUTUSDT | 1 | -0.998 | — |
| UNFIUSDT | 1 | -0.969 | — |
| USELESSUSDT | 1 | -1.006 | — |
| UXLINKUSDT | 1 | -1.097 | — |
| VANRYUSDT | 1 | +0.460 | — |
| VELVETUSDT | 1 | -0.997 | — |
| VICUSDT | 1 | +1.124 | — |
| VINEUSDT | 1 | -1.049 | — |
| VOXELUSDT | 1 | +0.556 | — |
| VTHOUSDT | 1 | +0.911 | — |
| VVVUSDT | 1 | +1.266 | — |
| WALUSDT | 1 | -0.672 | — |
| WAVESUSDT | 1 | -0.997 | — |
| WIFUSDT | 1 | -0.182 | — |
| WLDUSDT | 1 | -0.307 | — |
| WLFIUSDT | 1 | +0.216 | — |
| WOOUSDT | 1 | +0.315 | — |
| WUSDT | 1 | +1.475 | — |
| XAIUSDT | 1 | -1.006 | — |
| XCNUSDT | 1 | +0.293 | — |
| XEMUSDT | 1 | +1.094 | — |
| XMRUSDT | 1 | -0.415 | — |
| XNYUSDT | 1 | -1.007 | — |
| XPLUSDT | 1 | -1.001 | — |
| XTZUSDT | 1 | -0.984 | — |
| XVGUSDT | 1 | -1.344 | — |
| XVSUSDT | 1 | +0.263 | — |
| YFIUSDT | 1 | +1.292 | — |
| YGGUSDT | 1 | -1.012 | — |
| ZENUSDT | 1 | -1.006 | — |
| ZETAUSDT | 1 | +0.492 | — |
| ZILUSDT | 1 | +0.387 | — |
| ZKJUSDT | 1 | +0.099 | — |
| ZKUSDT | 1 | +0.816 | — |
| ZORAUSDT | 1 | -1.007 | — |
| ZRCUSDT | 1 | +0.495 | — |
| ZROUSDT | 1 | +1.024 | — |
| ZRXUSDT | 1 | +0.085 | — |

106 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
