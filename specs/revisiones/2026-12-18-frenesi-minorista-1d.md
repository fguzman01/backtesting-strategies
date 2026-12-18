veredicto: observaciones

- Look-ahead: sin hallazgos. `_percentil` compara contra los 30 valores anteriores y excluye la vela actual; el test usa `chequear_lookahead` con los params de la spec.
- Fiel a la idea 41: mismo percentil, ventana, salto, stop, tope, sólo corto y desde 2020-04. Agrega `n_minimo` 60 (la idea pedía fijarlo) y el cupo 3.
- Criterio igual que PLANTILLA salvo `n_minimo` 60, justificado por evento raro. Riesgo de potencia: con 60 operaciones y señales agrupadas en días de euforia, un resultado concluyente sería frágil.
- Familia `flujo_tomadores`: 3.ª variante en el repo; `pruebas_previas: 0` cuenta sólo externas. Confirmar que `n_pruebas` salga 3.
- Holdout: `solo_desarrollo: true`, `holdout_contaminado: false`.
- Repetida: reversión tras salto es familia cerrada (ideas 9 y 36); sólo difiere el disparador (ticket bajo). Mecanismo débil pero distinto; evidencia C/D.
- Universo top 20 dinámico; tope 3 velas; probable timeout alto (el auditor lo marca como advertencia).
- Datos: `quote_volume` y `trades` sin confirmar en Actions; si faltan, falla con KeyError.
