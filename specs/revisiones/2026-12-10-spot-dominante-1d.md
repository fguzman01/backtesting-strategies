veredicto: observaciones
2026-12-10-spot-dominante-1d

- Sin look-ahead: la referencia usa `s.shift(1).rolling(30).quantile(0.9)`; sin `shift(-k)` ni ventanas centradas. El retorno es close/open de la vela `t` y el motor entra en `t+1`. El test llama a `chequear_lookahead` con los params de la spec.
- Fiel a la idea 32: 30 días, p90, stop 2 ATR(14), tope 7 d, sin objetivo ni trailing; una sola configuración, sin snooping.
- Criterio tan exigente como la PLANTILLA (IC95, ajuste por pruebas, nulo p95, 3 tramos, estabilidad 0.5). Cribado con `solo_desarrollo`.
- Familia `continuacion_volumen`: la idea 13 (rechazada, −0.046) se cuenta sola; conviene confirmar que `bt.evaluar` aplica n_pruebas=2. Mecanismo nuevo (contado vs apalancado).
- Universo dinámico top 20 con `datos: [spot]`; los símbolos sin spot de igual nombre (`1000…`) quedan fuera (declarado).
- Costos: 0.1 % por lado contra stop de 2 ATR diarios ≈ 0.02–0.03 R; edge bruto esperado también chico (declarado).
- Alcance: tope 7 d, mediana ≤ 14 d.
- Detalle menor: el código usa `s > ref` y la spec dice `pS >= 90`; irrelevante.
- Riesgos declarados: evidencia C, entradas agrupadas (IC optimista), promociones/listados en spot disparan S sin flujo real, solapamiento con momentum de 1 día (idea 19, ≈ 0).
