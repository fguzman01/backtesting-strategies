# Alcance: qué estrategias busca la factory

Definido con Felipe el 2026-10-31.

## Objetivo
**Encontrar estrategias rentables.** El tipo de estrategia no importa: tendencia, ruptura,
reversión, funding, momentum relativo, pares, estacionalidad, lo que sea. Lo que importa es que
pase el criterio pre-registrado, neto de comisión, en desarrollo y en holdout.

## Horizonte (esto sí es restricción)

| Sí | Temporalidad de la señal | Duración típica del trade |
|---|---|---|
| Scalp | 5m, 15m, 30m, 1h | minutos a horas |
| Swing | 1h, 4h | horas a pocos días |
| Diario | 1d | algunos días a ~2 semanas |
| Swing largo (desde 2026-11-17) | 4h, 1d | hasta ~4 semanas |

**No:** nada con señal semanal (1w) o mensual, nada de posiciones de meses, nada de buy-and-hold.

Regla operativa (Felipe, 2026-11-17; antes mediana ≤ 7 y tope ≤ 14 días):
- La señal se genera entre **5m y 1d**.
- La **duración mediana** del trade es de **14 días o menos**, y la spec debe fijar un
  `timeout_velas` que corte como máximo a los **28 días**.

Recordatorio de `decisiones.md`: en temporalidades chicas la comisión pesa mucho en R
(un stop de 0.47% paga ~0.2R). Una idea de scalp en 5m tiene que explicar por qué su edge bruto
supera eso.

## Activos
**Cualquier activo que se pueda operar en Binance** y tenga historia en data.binance.vision:
futuros USDⓈ-M primero (es lo que opera el bot) y spot cuando haga falta más historia
(p. ej. PAXG). Cripto es el punto de partida, pero no un límite: también entra cualquier otro
activo que Binance liste (oro, etc.).

**Excepción sólo para medir (Felipe, 2027-01-02, idea 54):** una spec con `universo.mercado: externo` usa
velas diarias de fuera de Binance (`bt.externos`, lista cerrada de ETF y divisas con ~20 años de historia)
para preguntar si un mecanismo existe en mercados con más historia que los de Binance. Tiene que ser
`medicion: true`: nunca entra a `approved.json`, y lo operable se decide aparte sobre lo que Binance liste.

## Prioridad en la fase inicial
Empezar por las familias que ya corre btc-signal-web, porque hay números con qué validar el motor
y el resultado se puede usar enseguida:
- SCALP en 15m / 30m / 1h (motor de tendencia)
- SWING_1H
- SWING_1D / diario (incluido oro)

Después se abre a otros tipos y activos. La rutina diaria alterna entre "mejorar o extender lo
conocido" (otros símbolos, otras temporalidades dentro del rango) e "idea nueva".

## Decisiones de alcance (Felipe)

- **2027-01-01 · Excepción para UNA spec: `2027-01-01-trend1d-tope-28d`** (TREND_1D con tope de 28 días) se juzga con
  mediana ≤ 28 días en vez de 14. El tope sigue en 28 días y el alcance general no cambia. Se declara en la spec con
  `excepcion_alcance` (quién, cuándo, por qué); `bt.spec` sólo la acepta si la decidió Felipe.

- **2026-11-17 · Se amplía el horizonte a trades de hasta 4 semanas** (mediana ≤ 14 días, tope ≤ 28). Motivo: en 17
  días se evaluaron 8 estrategias y sólo pasó una; a 5m–1d con trades de horas la comisión (0,2 % ida y vuelta) se
  come casi todo, y lo que tiene mejor evidencia en cripto (momentum y tendencia a semanas) quedaba afuera o en el
  borde. El bot ya maneja posiciones de días (TREND). Lo ya medido no se re-evalúa: una pregunta cerrada por
  alcance (p. ej. chandelier-14d, rechazada por mediana 14 d > 7) sólo vuelve como spec nueva con su pre-registro,
  y cuenta en la corrección por pruebas de su familia.

- **2026-11-01 · Familia de tendencia diaria (TREND_1D y variantes).** El edge crece con la
  duración (+0.087 con tope de 7 días → +0.148 con 14 → +0.545 sin tope, ~22 días de media), así que
  con este alcance no pasa. **Se mantiene el alcance, sin excepción.** Se espera el resultado de
  TREND_4H con tope de 7 días (idea #2); si falla, **se cierra la familia de tendencia en la
  factory** y se buscan otros tipos de estrategia. TREND_1D sin tope sigue corriendo en paper en
  btc-signal-web, fuera de la factory.
- **2026-11-02 · Resultado de TREND_4H.** `2026-11-02-trend4h-tope-7d` salió **APROBADA** (desarrollo
  +0.245 [+0.178, +0.312], holdout +0.036): la condición de cierre no se cumplió y **la familia de
  tendencia sigue abierta en 4h**. Pero el holdout es débil (ver `reglas-de-medicion.md`): con el
  criterio endurecido ese mismo día no habría pasado. Recomendación: sólo paper.
- **2026-11-01 · Motor y datos.** Se aprueban (a) que el motor conozca la posición abierta para
  simular trailing desde la entrada, breakeven y salidas parciales TP1/TP2, como el bot real; y
  (b) más historia (spot 2017–2019 donde no hay futuros) y robustez automática en cada reporte
  (costos +50% y sin las 10 mejores operaciones).
