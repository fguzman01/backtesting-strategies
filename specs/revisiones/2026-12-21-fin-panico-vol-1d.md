veredicto: observaciones

- Look-ahead: sin hallazgos. El percentil usa `x[i-ventana:i]`; no hay `shift(-k)` ni rolling centrado. El test llama a `chequear_lookahead` con los params de la spec.
- Criterio igual al de PLANTILLA (`n_minimo` 100, no se afloja); `solo_desarrollo: true` coherente con el cribado.
- Una sola configuración declarada (idea 47); varios umbrales de convención (10 días, p90/180, 1.0, stop 2 ATR), declarados en la spec.
- Familia: `regimen_mercado` ya tiene 2 variantes en el repo (ideas 38 y 43); confirmar que `ajuste_por_pruebas` las cuente (esta sería la 3.ª).
- Repetida: no. Ninguna prueba de ATR corto/largo en `decisiones.md`; el disparador es el cambio de régimen de volatilidad, no el retorno. Riesgo de rebote beta declarado.
- Costos: 0.1 % por lado ≈ 0.02–0.04 R contra stop 2 ATR diario. Mirar funding en recuperaciones. Tope 7 días.
- Agrupamiento: señales concentradas en recuperaciones de todo el mercado; IC optimista; el nulo del mismo mes es el contrapeso.
- Test débil: `test_sin_pico` asserta `sin <= con`, casi no restringe; con ruido el p90 se supera ~10 % de las velas, comportamiento esperado de la regla.
- Evidencia C, mecanismo de acciones sin réplica cripto; declarado.
