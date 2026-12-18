veredicto: observaciones

- Repetida: no. La base perpetuo–spot no figura como medida en `decisiones.md`. Es la 1.ª de la familia `base_perpetuo_spot` (`pruebas_previas: 0`). El corte transversal por precio está en pausa y la spec lo declara; usa otra variable.
- Signo sin confirmar (riesgo principal): LARGO la base alta sale del mecanismo, no de una fuente leída. Chi et al. es sobre futuros con vencimiento y PERP3 sugiere el signo contrario en perpetuos. La spec lo declara y fija un solo signo; un resultado negativo no refuta la base como predictor.
- Snooping: ninguno. Una sola configuración (k=3, ATR 14, stop 2 ATR, tope 7), tomada de la idea 33. Fija la vela 1d (`premio_close`) entre las dos opciones que dejaba la idea, antes de correr.
- Criterio no aflojado respecto de PLANTILLA (n_minimo 300). Etapa 1 con `solo_desarrollo: true`, `holdout_contaminado: false` coherente.
- Universo dinámico top 20; costos 0.1 % por lado más funding; tope 7 velas, dentro del alcance.
- Look-ahead: ninguno; `chequear_lookahead_corte` pasa con los params de la spec.
- Menor: el chequeo de look-ahead del test no pasa `miembros` (riesgo bajo, el filtro usa sólo el mes de `t`).
- Menor: la URL de `premiumIndexKlines` sigue sin confirmarse en Actions; si falla, la evaluación falla visible.
