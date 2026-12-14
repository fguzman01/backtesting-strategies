# Revisión de sesgos: 2026-12-14-listado-corto-dia8

**Veredicto: observaciones**

- Repetida: no. Nace de la rechazada `2026-12-07-listado-corto-dia2` (+0.086 [-0.003, +0.175]); mismo mecanismo, otro tramo de la curva. El riesgo de «rescatar» la madre está declarado y la spec fija una sola configuración (día 8, ATR(7), 2.0, 14 velas).
- Desvío de la idea #35 (tope 21 → 14 velas), no bloqueante: lo justifica el alcance (mediana ≤ 14 d) y no los datos. Con 2 ATR y sin objetivo la mediana probablemente quede en 14 y pase justo; 14 velas recorta el mecanismo (la caída más fuerte llega hacia los 30 d). Gasta una prueba de la familia y no mide exactamente lo que pedía la idea.
- ATR(7) en lugar de ATR(14): permitido por la idea.
- Evidencia desalineada: el estudio C+ es de listados spot y `listados.json` trae altas de perpetuos. La primera vela de un perpetuo puede ser parcial y ensuciar el ATR(7).
- Familia: `pruebas_previas: 0` y `holdout_contaminado: false` son coherentes (la madre es `solo_desarrollo`). No hay clave `madre:` (no se corre al lado; la madre mantiene posiciones hasta ~día 9, así que «ventanas no solapadas» es aproximado).
- Criterio: igual a la plantilla; `n_minimo` 200 es más exigente que 100. Etapa 1 sin holdout: correcto.
- `max_por_direccion: 3`: los listados se agrupan en el tiempo; el cupo puede descartar señales y bajar n. La spec no lo discute.
- Costos: 0.1 % por lado frente a un stop de 2 ATR(7) en tokens nuevos cuesta centésimas de R; el riesgo real son huecos sobre el stop y funding (declarados).
- Universo: `listados.json` con retirados, sin sesgo de supervivencia.
- Look-ahead: no encontrado (`atr` de Wilder causal, señal en el índice 6, entrada en la apertura del 7); `chequear_lookahead` con los params de la spec en el test.
