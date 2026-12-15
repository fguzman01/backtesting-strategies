# Revisión de sesgos: 2026-12-15-absorcion-flujo-1d

**Veredicto: observaciones**

- Repetida: no. `decisiones.md` no tiene entradas de absorción, taker ni posicionamiento. La idea 16 (continuación del flujo) es otra señal, y la spec lo dice.
- Fiel a la idea 30: percentil 30d, 10/90, stop 2 ATR(14), tope 7 velas, retorno ≥ 0 / ≤ 0 y entrada en la apertura siguiente coinciden. Sin desvíos.
- Snooping: ok. Una sola configuración, sin valores sacados de corridas; la spec declara que no se prueban otras variantes.
- Criterio: no está aflojado respecto de `PLANTILLA.yaml` (`n_minimo: 300` frente a 100; holdout completo). Etapa 1 (`solo_desarrollo`, `medicion`): no puede llegar a `approved.json` sin una etapa 2.
- Familia: `posicionamiento`, `pruebas_previas: 0`, `holdout_contaminado: false`. Hay una prueba hermana rechazada (`minoristas-vs-grandes-1d`); la spec la menciona y la corrección por pruebas la cuenta sola.
- Universo: `dinamico: {top: 20}`, sin sesgo de supervivencia; los símbolos sin métricas quedan fuera (declarado).
- Costos: 0.1 % por lado; con stop de 2 ATR en 1d la comisión es ~0.03–0.05 R. No se come el edge.
- Alcance: `timeout_velas: 7`, dentro del tope; mediana probable 3–7 días.
- Look-ahead en el código: ninguno. `_percentil` usa sólo `v[i-ventana:i]`; ATR, retorno y `md_*` son de la vela `t`. El test llama a `chequear_lookahead` con los params de la spec y con otros (6 passed).
- Riesgo residual 1: `create_time` (#140) sigue sin confirmarse como momento de la foto; si fuera anterior habría look-ahead leve en `md_log_taker_media`. Declarado en el riesgo (5); ningún test lo cubre; leer el resultado con esa reserva.
- Riesgo residual 2: evidencia C; las entradas se agrupan en días de estrés, el IC es optimista; el control nulo del mismo mes es el contrapeso.
- Menor: descartar días con < 144 filas exige que los 30 días de referencia sean válidos; reduce n en tramos con huecos, es conservador y no sesga a favor.
