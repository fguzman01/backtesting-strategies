veredicto: observaciones
2027-01-02-tendencia-cesta-externa

- (2.ª revisión; la 1.ª bloqueó por pruebas_previas 0, holdout_contaminado false, costo 0.0005, sin desglose ETF/divisas declarado, USO y USDJPY sin confirmar y sin test de look-ahead.) Todo resuelto: `pruebas_previas: 10` da 13 + 10 + 1 = 24 pruebas (z≈3.08), `holdout_contaminado: true`, `fee_pct_por_lado: 0.001` igual a la madre (con test), desglose ETF/divisas sólo descriptivo, USO desde 2006-04 y USDJPY desde 2000 confirmados, test con `chequear_lookahead` y los params de la spec.
- Repetida: no. Regla de TREND_1D tal cual; lo nuevo es el universo (cesta no cripto con ~20 años). Fiel a la idea 54: una fuente, IEF, corte 2025-09-09, medida como cartera. El costo se aparta de la idea (taker 0.04 %), más caro y justificado.
- Criterio igual o más duro que PLANTILLA (`n_minimo: 300`), holdout con los valores por defecto; `medicion: true` lo deja fuera de approved.json.
- Costos: en IEF y divisas, 0.2 % ida y vuelta contra un stop de ~0.8–1.3 % son ~0.15–0.25R, más que el «~0.1R» que decía la hipótesis. Juega en contra, no infla el número.
- Fechas en `bt.externos.parsear`: un solo `gmtoffset` para todo el histórico corre un día las divisas en horario de verano. No es look-ahead, pero mueve el EE agrupado por semana y la calidad de datos.
- Riesgo declarado: el tope de 7 velas corta las tendencias largas; un rechazo acá no refuta la tendencia diversificada en general, sólo esta regla.

Atendido por el autor antes de fusionar (sin mirar ningún resultado): la hipótesis dice ahora ~0.15–0.25R en IEF y divisas; `parsear` lee el día de cada vela en la zona horaria de su bolsa con el cambio de hora de cada fecha (test nuevo), y la confirmación en Actions muestra todas las velas de lunes a viernes.
