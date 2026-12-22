# 2026-12-22-listado-largo-sobrevivientes — RECHAZADA

- **Estrategia:** `listado_largo_sobreviviente` {"dia_senal": 30, "dia_base": 2, "atr_n": 14, "stop_atr": 2.0}
- **Universo:** futures · 1d · listados: días 30–30 desde el listado de cada perpetuo, incluidos los retirados (902 símbolos en total)
- **Evaluada:** 2026-12-22T07:06:44+00:00 · commit `1dabc8b+cambios`

## Hipótesis

Mecanismo: las dos pruebas de la familia fueron cortos tempranos (días 2 y 8) y el precio medio cae tras el listado. El comprador de «lotería» ya capituló en el primer mes; el que sobrevive por encima del precio de día 2 tiene demanda que no era sólo novedad (la liquidez se instaló) y es donde el corto pierde. Pierde el que vende corto esperando la corrección que ya ocurrió.
Regla, UNA sola configuración fijada antes de correr (la de la idea 45): el día 1 es la primera vela diaria de cada perpetuo de `results/universo/listados.json` (retirados incluidos). La señal sale en el cierre del día 30 y el motor entra LARGO en la apertura del día 31 SÓLO si el cierre del día 30 es MAYOR que la apertura del día 2 (`universo.listados: {desde_dia: 30, hasta_dia: 30}`). Stop = 2 × ATR(14) de las velas diarias del propio perpetuo hasta el cierre del día 30. Sin objetivo ni trailing: sale el stop o el timeout (14 velas diarias, decidido por el alcance: mediana ≤ 14 d). Costos 0.1 % por lado (comisión + deslizamiento) y funding. No se prueban otros días, otras bases de comparación, otros stops ni topes, ni el sentido inverso (corto de los que quedaron debajo).
Es una ETAPA 1 (cribado, `reglas-de-medicion.md` § Cribado): sólo desarrollo, criterio completo, sin mirar nunca el holdout. Si pasa todo queda NO_CONCLUYENTE por «holdout no mirado» y se pre-registra la etapa 2 con la misma regla y los mismos parámetros.
Riesgos declarados: (1) evidencia C, mecanismo propio; (2) comparte universo y fechas con las 2 pruebas de la familia (cuenta como 3.ª) y es una condición sobre el precio de día 2 que se vio en la madre: el condicionamiento es una decisión de mecanismo, no se afinó con datos; (3) los listados se agrupan en el tiempo y en regímenes (un mercado alcista los levanta a todos): las entradas se correlacionan y el IC de ±2 EE es optimista; los tramos y el nulo son el contrapeso; (4) un largo en tokens chicos: liquidez, huecos sobre el stop y deslizamiento probablemente subestimado; (5) outliers al alza dominan la media; (6) tokens retirados: entran con su historia hasta el retiro (el filtro de «sobrevivir 30 días» usa sólo datos hasta el día 30, sin sesgo de supervivencia hacia adelante); (7) `n_minimo` 120 fijado antes (~450 listados × ~40 % sobre el día 2 ≈ 180): si n < 120 es NO_CONCLUYENTE, no se afloja.

## Criterio pre-registrado

| Criterio | Valor | |
|---|---|---|
| n ≥ 120 | 137 | ✅ |
| avgR neto > 0 y ±2 EE fuera del cero | -0.057 [-0.278, +0.163] | ❌ |
| ajustado por 3 prueba(s) de la familia: avgR − 2.39 EE > 0 | -0.057 − 2.39×0.110 = -0.321 | ❌ |
| concluyente (muestra, modelos, tramos) | los tramos no coinciden en signo (2020-02-05:-0.22R 2021-04-16:-0.13R 2023-12-17:-0.08R 2024-12-21:+0.20R): depende del régimen; la dispersión entre tramos (0.42R) supera el doble del avgR (-0.057R) | ❌ |
| tramos positivos ≥ 3 | 1/4 | ❌ |
| supera el percentil 95 del control nulo | -0.057 vs p95 +0.254 | ❌ |
| alcance: duración mediana ≤ 14 días | 14.0 días | ✅ |

**Motivos:** desarrollo: falla «avgR neto > 0 y ±2 EE fuera del cero» (-0.057 [-0.278, +0.163]); desarrollo: falla «ajustado por 3 prueba(s) de la familia: avgR − 2.39 EE > 0» (-0.057 − 2.39×0.110 = -0.321); desarrollo: falla «concluyente (muestra, modelos, tramos)» (los tramos no coinciden en signo (2020-02-05:-0.22R 2021-04-16:-0.13R 2023-12-17:-0.08R 2024-12-21:+0.20R): depende del régimen; la dispersión entre tramos (0.42R) supera el doble del avgR (-0.057R)); desarrollo: falla «tramos positivos ≥ 3» (1/4); desarrollo: falla «supera el percentil 95 del control nulo» (-0.057 vs p95 +0.254)

## Ficha

- **Nivel:** —
- **Pruebas en la familia `listados`:** 3 (esta incluida)
  - `2026-12-07-listado-corto-dia2`: RECHAZADA, desarrollo +0.086
  - `2026-12-14-listado-corto-dia8`: RECHAZADA, desarrollo +0.060
- **Holdout contaminado:** no
- **Pre-registro:** commit `1dabc8b` del 2026-12-22T06:42:08Z
- **Cupo de cartera:** máx 3 por dirección
- **Peor caída (desarrollo):** -18.66 R

## Desarrollo

Ventana 2020-02-01 → 2025-09-08 · n=137 · avgR neto -0.057 [-0.278, +0.163] · bruto -0.019 · acierto 33% · duración mediana 14.0 días

Control nulo: media +0.084, p95 +0.254

**Robustez** (informativa, no decide): costos ×1.5 → -0.061 [-0.282, +0.159] · sin las 10 mejores → -0.326 [-0.466, -0.186]

| Tramo | n | avgR neto |
|---|---|---|
| 2020-02-05 → 2021-04-14 | 35 | -0.220 |
| 2021-04-16 → 2023-12-14 | 34 | -0.129 |
| 2023-12-17 → 2024-12-11 | 34 | -0.079 |
| 2024-12-21 → 2025-08-29 | 34 | +0.203 |

| Símbolo | n | avgR neto | ±2 EE |
|---|---|---|---|
| 1000000MOGUSDT | 1 | -1.058 | — |
| 1000BONKUSDT | 1 | -1.065 | — |
| 1000CATUSDT | 1 | -1.069 | — |
| 1000CHEEMSUSDT | 1 | -1.010 | — |
| 1000SATSUSDT | 1 | -0.857 | — |
| 1MBABYDOGEUSDT | 1 | -1.019 | — |
| A2ZUSDT | 1 | +0.432 | — |
| AAVEUSDT | 1 | -1.120 | — |
| ACTUSDT | 1 | -0.549 | — |
| AGIXUSDT | 1 | -1.013 | — |
| AIOTUSDT | 1 | -1.040 | — |
| AKROUSDT | 1 | -0.217 | — |
| ALGOUSDT | 1 | +0.358 | — |
| ALPHAUSDT | 1 | +1.056 | — |
| ALTUSDT | 1 | +0.116 | — |
| ANKRUSDT | 1 | +1.166 | — |
| APEUSDT | 1 | +2.108 | — |
| ARBUSDT | 1 | -0.388 | — |
| ARUSDT | 1 | +1.936 | — |
| ASRUSDT | 1 | -0.389 | — |
| ATHUSDT | 1 | +3.856 | — |
| AVAXUSDT | 1 | -1.026 | — |
| AXLUSDT | 1 | -1.028 | — |
| AXSUSDT | 1 | -1.023 | — |
| BABYUSDT | 1 | -0.043 | — |
| BANKUSDT | 1 | -0.044 | — |
| BBUSDT | 1 | -0.406 | — |
| BEAMXUSDT | 1 | -0.403 | — |
| BROCCOLIF3BUSDT | 1 | -1.164 | — |
| BTCDOMUSDT | 1 | -0.820 | — |
| BTCSTUSDT | 1 | -0.129 | — |
| BTSUSDT | 1 | +1.511 | — |
| BUSDT | 1 | +0.760 | — |
| CELOUSDT | 1 | -1.019 | — |
| CETUSUSDT | 1 | -1.030 | — |
| CFXUSDT | 1 | -0.309 | — |
| CHZUSDT | 1 | -1.053 | — |
| CKBUSDT | 1 | -0.786 | — |
| CROSSUSDT | 1 | -0.644 | — |
| CTSIUSDT | 1 | -1.019 | — |
| CUSDT | 1 | -0.677 | — |
| CVXUSDT | 1 | +0.553 | — |
| CYBERUSDT | 1 | -0.080 | — |
| DEXEUSDT | 1 | -1.016 | — |
| DIAUSDT | 1 | -0.666 | — |
| DOTECOUSDT | 1 | -0.160 | — |
| DOTUSDT | 1 | -0.348 | — |
| DYDXUSDT | 1 | -0.457 | — |
| DYMUSDT | 1 | -1.085 | — |
| ENAUSDT | 1 | -0.189 | — |
| EOSUSDT | 1 | -1.282 | — |
| ETHFIUSDT | 1 | +0.053 | — |
| ETHWUSDT | 1 | -1.066 | — |
| FETUSDT | 1 | +0.056 | — |
| FHEUSDT | 1 | +0.213 | — |
| FORMUSDT | 1 | +0.314 | — |
| FXSUSDT | 1 | -0.607 | — |
| GASUSDT | 1 | -0.242 | — |
| GOATUSDT | 1 | -0.382 | — |
| GRTUSDT | 1 | +1.316 | — |
| HBARUSDT | 1 | -1.064 | — |
| HIVEUSDT | 1 | -0.423 | — |
| HUSDT | 1 | -0.442 | — |
| HYPEUSDT | 1 | +1.353 | — |
| IDUSDT | 1 | -1.017 | — |
| IPUSDT | 1 | -0.118 | — |
| JELLYJELLYUSDT | 1 | +1.958 | — |
| KAVAUSDT | 1 | -1.074 | — |
| KEYUSDT | 1 | -0.626 | — |
| KNCUSDT | 1 | -1.082 | — |
| KSMUSDT | 1 | +1.582 | — |
| LAYERUSDT | 1 | +1.517 | — |
| LENDUSDT | 1 | +0.647 | — |
| LITUSDT | 1 | -1.059 | — |
| LQTYUSDT | 1 | -0.533 | — |
| LRCUSDT | 1 | -0.060 | — |
| LTCUSDT | 1 | -1.336 | — |
| MAGICUSDT | 1 | -1.015 | — |
| MANAUSDT | 1 | +0.615 | — |
| MANTAUSDT | 1 | -1.099 | — |
| MEMEUSDT | 1 | +0.077 | — |
| MOCAUSDT | 1 | -0.506 | — |
| MOODENGUSDT | 1 | +0.606 | — |
| MORPHOUSDT | 1 | +0.038 | — |
| MOVEUSDT | 1 | -0.991 | — |
| MUSDT | 1 | -0.597 | — |
| MYXUSDT | 1 | +0.596 | — |
| NEIROUSDT | 1 | -1.015 | — |
| NEWTUSDT | 1 | +0.797 | — |
| NOTUSDT | 1 | -1.013 | — |
| NTRNUSDT | 1 | +1.417 | — |
| OCEANUSDT | 1 | -1.025 | — |
| OGNUSDT | 1 | -0.669 | — |
| OMGUSDT | 1 | -1.083 | — |
| OMUSDT | 1 | +5.495 | — |
| ONEUSDT | 1 | -1.014 | — |
| ORDIUSDT | 1 | -0.081 | — |
| PHBUSDT | 1 | -0.233 | — |
| PIXELUSDT | 1 | -0.017 | — |
| PONKEUSDT | 1 | -1.064 | — |
| POPCATUSDT | 1 | +1.348 | — |
| RAREUSDT | 1 | +0.106 | — |
| RAYSOLUSDT | 1 | +2.561 | — |
| RAYUSDT | 1 | -0.994 | — |
| RDNTUSDT | 1 | -0.998 | — |
| RIFUSDT | 1 | +0.427 | — |
| RONINUSDT | 1 | +1.003 | — |
| RVNUSDT | 1 | -0.333 | — |
| SANDUSDT | 1 | +2.380 | — |
| SCRTUSDT | 1 | +0.949 | — |
| SCUSDT | 1 | -1.013 | — |
| SFPUSDT | 1 | +0.029 | — |
| SIGNUSDT | 1 | -0.328 | — |
| SPXUSDT | 1 | -1.019 | — |
| STORJUSDT | 1 | -1.021 | — |
| STRAXUSDT | 1 | +0.832 | — |
| STRKUSDT | 1 | -0.476 | — |
| SUNUSDT | 1 | -1.020 | — |
| SXPUSDT | 1 | -0.721 | — |
| SYRUPUSDT | 1 | +1.226 | — |
| TAGUSDT | 1 | -1.032 | — |
| TIAUSDT | 1 | +3.763 | — |
| TLMUSDT | 1 | +0.669 | — |
| UNFIUSDT | 1 | -0.549 | — |
| UXLINKUSDT | 1 | -1.005 | — |
| WAVESUSDT | 1 | -0.077 | — |
| WAXPUSDT | 1 | -0.227 | — |
| WCTUSDT | 1 | +2.817 | — |
| WIFUSDT | 1 | +6.598 | — |
| XAIUSDT | 1 | +2.009 | — |
| XLMUSDT | 1 | -1.025 | — |
| XRPUSDT | 1 | +0.606 | — |
| XTZUSDT | 1 | -1.024 | — |
| ZETAUSDT | 1 | -1.031 | — |
| ZORAUSDT | 1 | -0.985 | — |
| ZROUSDT | 1 | -0.409 | — |
| ZRXUSDT | 1 | -1.140 | — |

416 símbolos del universo sin operaciones en este tramo.

## Holdout

No se miró: desarrollo no pasó el criterio.
