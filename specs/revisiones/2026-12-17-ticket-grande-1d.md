veredicto: observaciones

- No repetida: 1.ª prueba de la señal de ticket (quote_volume/trades); 13, 19, 32 y flujo-sostenido usan otra señal.
- Snooping: una sola configuración (30/0.9/ATR14/2.0/7) tomada de la idea. Etapa 1, `solo_desarrollo`, holdout sin mirar.
- Criterio igual o más exigente que PLANTILLA (n_minimo 300, costos 0.1% por lado).
- Familia `flujo_tomadores` ya tiene 2 variantes rechazadas en el repo: el ajuste por pruebas exigirá ~2.2–2.4 EE. `pruebas_previas: 0` correcto (sólo externas).
- Universo dinámico top 20, sin sesgo de supervivencia.
- Costos: ~0.02–0.03 R de ida y vuelta con stop de 2 ATR en 1d.
- Alcance: tope 7 velas, cumple.
- `max_por_direccion: 3` es un agregado de cartera, no cambia la señal.
- Look-ahead: ninguno; `pK` compara contra los 30 valores anteriores; el test usa `chequear_lookahead` con los params de la spec.
- Riesgos abiertos ya declarados: columnas 7 y 8 sin confirmar en Actions (`metricas-confirmar.yml`), posible momentum de 1 día disfrazado, señales agrupadas en días de estrés.
