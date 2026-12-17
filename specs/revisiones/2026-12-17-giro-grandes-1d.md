veredicto: observaciones

- Fiel a la idea 37 (horizonte 3d, p90/10, 30d, stop 2 ATR(14), tope 7, top 20 dinámico, desde 2021). Único añadido: `max_por_direccion: 3`, declarado.
- No repetida: la idea 29 (rechazada, +0.078) medía el nivel minorista contra el de los grandes; ésta mide el giro de los grandes solos. Mismos datos y familia, declarado en el riesgo (1).
- Familia `posicionamiento` ya tiene 2 pruebas en el repo; `pruebas_previas: 0` cuenta sólo las externas. Confirmar que `n_pruebas` salga 3 en `ajuste_por_pruebas`.
- Snooping: una sola configuración tomada de la idea; parámetros por convención.
- Criterio igual a PLANTILLA, con n_minimo 300. Etapa 1 sin tocar el holdout.
- Costos 0.1% por lado con stop de 2 ATR en 1d: aceptable, pero el edge de la hermana (+0.078) era del mismo orden que el costo.
- Alcance: tope de 7 velas, mediana ≤ 7 días.
- Look-ahead: sin `shift(-k)` ni rolling centrado; `_percentil` usa sólo valores anteriores; el test llama a `chequear_lookahead` con los params de la spec.
- Reserva abierta (riesgo 4): momento de la foto de métricas (`create_time`, #140) sin confirmar.
- Débil: evidencia D, señales agrupadas en días de estrés.
