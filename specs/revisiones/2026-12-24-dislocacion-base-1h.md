veredicto: observaciones

- Look-ahead: sin hallazgos. `_percentil` compara contra `v[i-ventana:i]` (excluye la vela actual); ATR y premio son de la vela `t`, entrada en `t+1`. El test llama a `chequear_lookahead` con los params de la spec.
- Repetida: no está cerrada. Las dos pruebas de la familia (`base-transversal-1d` y `alza-sin-apalancamiento-1d`, RECHAZADAS) usan la base diaria; ésta usa el nivel instantáneo de 1h contra la historia propia. `pruebas_previas: 0` es coherente.
- Fidelidad a la idea 46: coinciden percentiles 2/98, 720 velas, stop 2 ATR(14), tope 24, sin objetivo ni trailing. Único desvío: `max_por_direccion: 3` (cupo del bot; no cambia horizonte, sentido ni universo).
- Snooping: una sola configuración de convención, cribado `solo_desarrollo`, holdout intacto.
- Criterio igual de exigente que PLANTILLA, `n_minimo` 300. Universo `dinamico` top 20.
- Costos: 0.1 % por lado más funding, ~0.1 R; en alts poco líquidas el stop de 2 ATR(1h) puede ser más chico y subir el costo en R (riesgo 6 de la spec).
- Alcance: tope 24 h, mediana muy por debajo de 14 días.
- Riesgo estadístico: los extremos se agrupan en pocas caídas de mercado; el IC es optimista, leer tramos y nulo.
- Menor: con empates en el piso/techo del premio, `<=` favorece el lado largo (asimetría leve). El test no cubre un hueco de NaN dentro de la ventana.
- Dependencia: la URL 1h de `premiumIndexKlines` no está confirmada en Actions; falla visible si no resuelve.
