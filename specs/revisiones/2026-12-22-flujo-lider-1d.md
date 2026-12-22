veredicto: observaciones

- Look-ahead: sin hallazgos. `_percentil` usa los 90 valores anteriores (excluye la vela actual); retorno y ATR hasta el cierre de t; entrada en t+1 por el motor. El test corre `chequear_lookahead_corte` con los params de la spec.
- Fiel a la idea 48: sí (percentil 90/10, ventana 90, k=5, stop 2 ATR, tope 3, top 20 dinámico sin BTC, desde 2020-04).
- Repetida: no. La idea 39 es flujo propio; la 38 es disparador de precio. Una configuración, sin otros percentiles/ventanas/k ni signo contrario.
- Criterio: igual de exigente que la plantilla; `n_minimo` 300; cribado sin holdout.
- Familia (menor): `pruebas_previas: 0`, pero el riesgo (5) habla de ≈ 9 pruebas en flujo/posicionamiento. Confirmar que `bt.evaluar` cuenta 39–41 bajo `flujo_tomadores`.
- Sesgo de beta (riesgo real): largo en rezagadas tras flujo comprador de BTC es beta de mercado; el nulo puede no controlarlo. Leer los tramos. Las 5 posiciones del día están correlacionadas: IC optimista (declarado).
- Universo dinámico top 20 sin sesgo de supervivencia. Costos 0.1 % por lado ≈ 0.02–0.03 R; funding activado. Alcance: mediana ≤ 3 días.
- Evidencia D declarada por la propia spec: un resultado marginal no debe leerse como señal.
