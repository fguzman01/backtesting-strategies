# Revisión de sesgos: 2026-12-15-alts-rezagadas-1d

**Veredicto: observaciones**

- Sin look-ahead. `alts_rezagadas.py` no usa shift(-k), iloc[i+1] ni rolling centrado. El ATR(14) de `t` incluye la vela `t`, que ya cerró, así que es legítimo. El test llama a `chequear_lookahead_corte` con los params de la spec (8 passed).
- Fiel a la idea 38: el evento, k=3, el stop de 2 ATR, el tope de 3 velas, el sentido (corto) y el universo (top 20 dinámico desde 2020-04) coinciden con lo fijado. Una sola configuración; no se ve snooping de parámetros.
- Criterio: iguala a `PLANTILLA.yaml`; `n_minimo` baja a 60 (plantilla 100) y lo justifica la frecuencia de eventos. Es cribado `solo_desarrollo`: no toca el holdout.
- Pruebas previas: `pruebas_previas: 0` con familia `regimen_mercado` es técnicamente correcto, pero `ya_probado` admite que es la 6.ª prueba de corte transversal (5–6 sin pasar según `decisiones.md` y `catalogo.md`). La corrección por pruebas sale más laxa que el riesgo real: conviene leer el resultado con un listón cercano a 2.6 EE.
- Muestra probablemente insuficiente: la caída open→close ≥ 2 ATR(14) (ATR de rango alto-bajo, que incluye el día del evento) es un umbral muy exigente, tal vez menos de 20 eventos en 5 años. Con n_minimo=60 lo más probable es NO_CONCLUYENTE. La spec lo declara y no lo afloja.
- El cupo `max_por_direccion: 3` con timeout de 3 velas puede descartar entradas de eventos consecutivos (se agrupan en crisis): recorta n y correlaciona los trades; el IC de ±2 EE es optimista, como admite la spec.
- Costos: 0.1 % por lado contra un stop de 2 ATR(14) de una alt: ~0.02–0.04R, no se come el edge. Riesgo de rebote de mercado completo; el control nulo en las mismas fechas es el contrapeso.
- Alcance: tenencia fija ≤ 3 días, cumple. Universo dinámico, sin sesgo de supervivencia.
