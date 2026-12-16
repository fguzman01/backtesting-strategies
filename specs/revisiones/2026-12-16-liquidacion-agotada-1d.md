# Revisión de sesgos: 2026-12-16-liquidacion-agotada-1d

**Veredicto: observaciones**

- Pregunta no repetida: la única cercana es la idea 8 (`2026-11-03-reversion-salto-liquidaciones-1h`, −0.185): 1h, BTC, disparo por volumen. Acá el disparo es la caída del open interest en 1d; la spec lo declara en `ya_probado`.
- Snooping: ninguno. UNA configuración tomada de la idea 36; la spec prohíbe probar otros valores. Cribado `solo_desarrollo`: el holdout no se toca.
- Criterio: no aflojado. `n_minimo` 150 contra 100 de la plantilla; mantiene IC95, ajuste por pruebas, nulo p95, tramos ≥ 3, estabilidad y holdout completo.
- Familia: la idea dice «posicionamiento» y la spec usa `reversion` con `pruebas_previas: 6` (5 externas + la idea 8); es la lectura conservadora y defendible. El evaluador debe contar bien las pruebas de la familia.
- Fiel a la idea: dos desvíos menores: `close − open` contra ATR en precio (la idea mezclaba unidades) y `max_por_direccion: 3`, que puede recortar entradas en días de estrés de todo el mercado.
- Universo: `dinamico` top 20; los símbolos sin métricas quedan fuera. Historia desde 2021-12: n ≥ 150 puede no alcanzar (NO_CONCLUYENTE, previsto).
- Costos: 0.1 % por lado más funding; ~0.03 R por trade con stop de 2 ATR. No se come el edge.
- Alcance: tope de 3 velas; mediana ≤ 3 días.
- Look-ahead: ninguno. El percentil usa `v[i-ventana:i]`; `metricas_alineadas` usa `create_time <= cierre`. El test llama a `chequear_lookahead` con los params de la spec.
- Reserva abierta: si `create_time` marca el inicio de la foto (#140) puede haber look-ahead leve; declarado en el riesgo 4.
- Riesgo estadístico: los eventos se agrupan en pocos días de pánico; el IC de ±2 EE es optimista y el nulo del mismo mes es el único contrapeso.
