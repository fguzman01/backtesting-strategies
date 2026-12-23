veredicto: observaciones

- Fiel a la idea 42. Coinciden percentiles 20/80, ventana 30, salto de 1 ATR, stop 2 ATR, tope 5 velas y desde 2020-04. Los parámetros salen de la idea y no de una corrida.
- Pregunta nueva. La base transversal (2026-12-18, RECHAZADA) ordenaba entre símbolos sin mirar el precio. Esta condiciona al salto del día. La spec lo declara y comparte la variable, así que cuenta como segunda prueba de la familia.
- Criterio igual a PLANTILLA, con n_min 200, `solo_desarrollo`, universo `dinamico` y holdout intacto (`holdout_contaminado: false`). `pruebas_previas: 0` es coherente, porque la prueba de la familia dentro del repo se cuenta sola.
- No encontré look-ahead. `_percentil` excluye la vela actual. El ATR y el retorno usan datos hasta el cierre de `t`. El test llama a `chequear_lookahead` con los params de la spec.
- Riesgo principal: el lado LARGO (base baja con día de alza fuerte) es raro, y n puede quedar por debajo de 200, lo que daría NO_CONCLUYENTE. La spec lo declara.
- `_percentil` devuelve NaN si falta algún `premio_close` en la ventana: un hueco apaga la señal 30 días (conservador). Conviene que el reporte muestre cuántos símbolos o días quedaron sin señal por eso.
- Costos: con stop de 2 ATR diario y 0.2 % ida y vuelta, no se comen el edge. Duración: tope 5 días, dentro del alcance.
