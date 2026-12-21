veredicto: observaciones

- Look-ahead: sin hallazgos. `_percentil` usa `v[i-ventana:i]` (la vela actual no entra en su referencia). El test llama a `chequear_lookahead_corte` con los params de la spec.
- Repetida: no. Nada sobre dominancia en `decisiones.md`; lo más cercano es la idea 38 (n=9, no concluyente), con otro disparador (volumen, no evento de precio). Una sola configuración, la de la idea 43.
- Desvío menor: la idea 43 no pone cupo y la spec agrega `max_por_direccion: 3` con ~19 alts señaladas el mismo día; el motor elige por un orden no declarado. (Atendido: la spec ahora declara el orden fijo de símbolos del motor.)
- Familia: `regimen_mercado` tiene specs hermanas (`alts-rezagadas`, `fin-panico-vol`); confirmar que `bt.evaluar` cuente las del repo con `pruebas_previas: 0`.
- Criterio: no más laxo que la plantilla (`n_minimo` 150).
- Universo top 20 dinámico con funding; comisión 0.1 % ≈ 0.03 R, no se come el edge. Tope 3 días.
- Riesgo estadístico real: ~19 posiciones por día muy correlacionadas, n efectivo mucho menor, IC optimista; mitigan tramos y nulo.
- Riesgo menor y general del universo dinámico: la membresía mensual usa el volumen de todo el mes.
