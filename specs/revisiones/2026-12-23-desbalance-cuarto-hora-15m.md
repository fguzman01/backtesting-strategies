veredicto: observaciones

- Fiel a la idea 34: minuto 00, percentiles 90/10, 720 valores, stop 1.5 ATR de 1h y tope de 48 velas. El signo (continuación) se deduce del mecanismo y la spec lo declara, porque la fuente no se pudo leer. No prueba el signo contrario. Si el resultado es negativo, no se debe invertir el signo (sería otra spec, otra prueba).
- No encontré look-ahead. El ATR de 1h está desplazado con `shift(1)` y se reindexa por `floor("1h")`, así que en la vela 00–15 sólo entran horas cerradas. El percentil excluye la vela actual. El test llama a `chequear_lookahead` con los params de la spec.
- Costos, riesgo central: 0.2 % ida y vuelta contra un stop de 1.5 ATR de 1h (~0.3–0.4 R por operación en majors). Un R² del 3 % difícilmente lo cubre. Es probable que se rechace por costos; la spec ya lo anticipa.
- Señal de 15m: stop y timeout caen en velas de 15m. El stop de ≥ 1.5 ATR de 1h rara vez se toca en la misma vela de entrada, así que el orden intrabar pesa poco. El reporte debería indicar si se usó `velas_1m`.
- Un solo NaN en `D` (volumen 0 o hueco) dentro de las 720 horas apaga la señal 30 días: conservador, pero puede reducir n (n_min 300).
- Las columnas `taker_buy_base` siguen sin confirmarse (`metricas-confirmar.yml`). Si el orden difiriera, el resultado no se lee. La spec lo declara.
- Familia flujo_tomadores: 4 o más pruebas en el repo, todas rechazadas en 1d. El ajuste por pruebas ya endurece el criterio (~2.2 EE). El mecanismo (reloj a 15m) es distinto: no es repetida.
- Criterio igual a PLANTILLA, `solo_desarrollo` y holdout intacto.
