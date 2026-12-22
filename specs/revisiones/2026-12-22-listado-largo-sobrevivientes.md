veredicto: observaciones

- Repetida: no. Es largo, día 30 y con condición; las dos pruebas previas (días 2 y 8) fueron cortos. Declara ser la 3.ª prueba de la familia.
- Fiel a la idea 45: sí (día 30, base día 2, ATR(14) 2x, tope 14 velas, universo `listados`, desde 2020-02-01). Una sola configuración.
- Criterio: igual de exigente que `PLANTILLA.yaml`. `solo_desarrollo: true` con `medicion: true` es correcto para cribado.
- Contaminación: `holdout_contaminado: false` creíble; `pruebas_previas: 0` coherente con las otras specs de listados.
- Obs. 1, cupo: `max_por_direccion: 3` con tenencia de hasta 14 días puede recortar la muestra (descarta por orden alfabético dentro del día). Riesgo: NO_CONCLUYENTE por muestra, no un número falso.
- Obs. 2, costos/liquidez: 0.1 % por lado es optimista en tokens chicos con un largo; declarado en el riesgo 4. Un positivo se lee con cautela.
- Obs. 3: falta `salida: tenencia_fija`; la auditoría puede avisar por timeout alto. Menor.
- Obs. 4: entradas agrupadas por régimen, IC optimista; declarado.
- Look-ahead: ninguno (índices 29 y 1, ATR causal, entrada en t+1). El test corre `chequear_lookahead` con los params de la spec.
- Universo: `listados.json` incluye retirados; el filtro usa sólo datos hasta el día 30.
