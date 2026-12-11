# Revisión de sesgos: 2026-12-11-minoristas-vs-grandes-1d

**Veredicto: observaciones**

- Fiel a la idea 29: umbrales 90/10/50, ventana 30, stop 2 ATR, tope 7, sin objetivo ni trailing; una sola configuración, los números vienen de la idea y no de datos.
- Repetida: no. Familia `posicionamiento` con 0 pruebas previas; el pariente (funding contrarian, idea 7) está declarado en `ya_probado` y el mecanismo es distinto.
- Criterio igual o más exigente que la plantilla (n_minimo 300, IC95, ajuste por pruebas, nulo p95, tramos 3, estabilidad 0.5, holdout estricto); costos 0.1 % por lado.
- Universo: excluir símbolos sin métricas deja fuera a los retirados antiguos (sesgo de supervivencia residual, declarado parcialmente); la ventana desde 2021-12 cubre un solo ciclo grande: leer el resultado con esa reserva.
- Alcance: tope 7 velas diarias, mediana ≤ 7 días. Cumple.
- Look-ahead en el código: no se encontró (`_percentil` usa `v[i-ventana:i]`, excluye la vela actual); el test usa `chequear_lookahead` con los params de la spec.
- Riesgo residual declarado: el momento real de `create_time` (#140) sigue sin confirmar.
- Riesgo menor: `_percentil` usa `<=`; con ratios repetidos pG se infla un poco. No invalida.
- Evidencia C: mecanismo propio, sin estudio directo (prior bajo, no sesgo).
