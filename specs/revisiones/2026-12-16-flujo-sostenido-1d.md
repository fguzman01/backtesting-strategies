# Revisión de sesgos: 2026-12-16-flujo-sostenido-1d

**Veredicto: observaciones**

- Repetida: no. Fiel a la idea 39 (3 días, p90/10 de 90, 2 ATR, tope 7, top 20 dinámico, desde 2020-04). Agrega `max_por_direccion: 3` y costos 0.1 %/lado: convenciones de cartera, no desvíos de hipótesis.
- Familia: `flujo_tomadores`, y la absorción (`2026-12-15-absorcion-flujo-1d`, rechazada, avgR −0.013) es `posicionamiento` con los mismos datos de tomadores. Sugerencia: declarar `pruebas_previas: 1` o unificar. **Aplicado: `pruebas_previas: 1`.**
- Evidencia: la spec decía «C/D»; `reglas-de-medicion.md` deja la D fuera del cribado. **Aplicado: se declara C.**
- Criterio: igual o más exigente que la plantilla (n_minimo 300, nulo p95, ajuste por pruebas, estabilidad 0.5, tramos ≥ 3, holdout estricto).
- Snooping: parámetros por convención, UNA configuración; `holdout_contaminado: false` es creíble.
- Universo: `dinamico` top 20, sin sesgo de supervivencia. Costos: ~0.03 R por trade. Alcance: tope 7 velas.
- Look-ahead: ninguno. `N` y `pN` usan la vela `t` y las 90 anteriores; `rolling` no centrado. El test llama a `chequear_lookahead` con los params de la spec.
- Riesgo no mitigado: `taker_buy_base` (columnas 7–10) sin confirmar en Actions. No tomar un rechazo como evidencia hasta que Felipe lo confirme.
- Riesgo de momentum disfrazado: el nulo sólo mide entradas al azar; si pasa, falta ver que no sea continuación del retorno del día. La spec ya lo advierte.
