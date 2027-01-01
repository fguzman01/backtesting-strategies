# Reglas de medición

Heredadas de btc-signal-web, cada una con el incidente que la justificó.

## Unidad: R
R = resultado / riesgo asumido al entrar (distancia entrada–stop). No se mueve con el tamaño de la
orden ni con el apalancamiento, así que es comparable en el tiempo y entre activos.

- `rBruto` = (salida − entrada) / riesgo × dirección
- `feeR` = comisión por lado × 2 × entrada / riesgo
- `rNeto` = `rBruto` − `feeR` ← **esto decide**

La comisión en R depende del tamaño del stop: SWING_1D con stop de 2.88% paga 0.034R; un scalp de
5m con stop de 0.47% paga ~0.2R y murió por eso. La frontera no es la temporalidad, es cuánto pesa
la comisión sobre el stop.

## Llenado: dos modelos
Dentro de una vela no se sabe si tocó primero el stop o el objetivo.
- **conservador**: el adverso primero. Es el que se reporta.
- **optimista**: el favorable primero. La diferencia entre los dos es la incertidumbre
  irreducible del backtest; si es grande, el resultado no es concluyente.

Si la vela abre más allá del stop (gap), se sale a la apertura, no al stop.

**Deslizamiento ≠ compuerta.** Hasta el 2026-10-11 btc-signal-web usaba el mismo parámetro para
decidir qué operaciones eran elegibles y a qué precio entraban; eso descartaba justo las que van
derecho al stop y sesgaba todo a favor. Aquí el deslizamiento sólo mueve el precio de entrada.

## Holdout
Fijo en **2025-09-09** (no relativo a hoy). Desarrollo = antes; holdout = desde ahí. Se mira una
vez, sobre la candidata final. Una corrida que cruza el corte es "mixto" y no valida nada.

Incidente: un `dias=365` relativo a la fecha de corrida cubría justo el período que horas después
pasó a ser holdout; dos "resultados contradictorios" eran la misma ventana.

**`solo_desarrollo: true`** (sólo con `medicion: true`): la spec mide únicamente el período de
desarrollo. `evaluar()` no corre ningún tramo de holdout (ni hija, ni madre, ni estabilidad), el
veredicto queda NO_CONCLUYENTE («holdout no mirado») y la corrida no cuenta como mirada del holdout.
Sirve para comparar variantes de una familia cuyo holdout ya está agotado.

## Ventana no cripto (Felipe, 2027-01-01)
Los perpetuos TradFi de Binance (metales, petróleo, acciones, ETF, divisas) empiezan en 2026, después del
corte del holdout: con la regla de arriba no tienen desarrollo. Para ideas sobre esos mercados (lista fija, nunca
el universo cripto por defecto) el desarrollo es **toda la historia hasta el 2026-12-31** (corte fijo
`2027-01-01` UTC). No hay holdout propio: se entra por cribado y lo posterior al corte es la **prueba hacia
adelante** (≥ 6 meses), como en tendencia (#202). El corte no se corre para sumar datos.
En la spec: `ventana_no_cripto: true`, sólo con `medicion: true`, `solo_desarrollo: true` y una lista fija de
símbolos de `bt.tradfi` (`SIMBOLOS_NO_CRIPTO`; las acciones y ETF de EE. UU. están en `ACCIONES_EEUU`, clasificadas
a mano). El motor no recorta en 2025-09-09, corta en `bt.tradfi.CORTE_NO_CRIPTO` y la bitácora anota el tramo
`desarrollo-no-cripto` (#240). La etapa 2 (confirmación hacia adelante de lo que pase el cribado) todavía no
está en el motor: se agrega si algo pasa.

## Concluyente
Mismas reglas que `btc-signal-web/src/lib/backtest/metrics.ts` (implementadas en `bt.metrics`).
Un resultado **no** es concluyente si pasa cualquiera de estas:
- Menos de 10 trades resueltos.
- La brecha entre modelo optimista y conservador es mayor que el propio avgR (el signo lo decide
  un supuesto sobre el orden intra-vela, no los datos).
- Los tramos temporales (2 a 4; cuentan los que tienen ≥ 3 trades) no coinciden en signo.
- La dispersión entre tramos supera el doble del avgR global.

**Specs con id desde 2026-12-23 (regla nueva, #203):** las dos últimas condiciones (signo y dispersión
entre tramos) dejan de marcar «no concluyente»; en su lugar el criterio pide **al menos 3 de 4 tramos
positivos** (`tramos_positivos_minimo`, 3 por defecto; con menos de 4 tramos se exigen todos los que haya).
Muestra corta y brecha entre modelos de llenado siguen igual. Las specs anteriores se evalúan con la regla
vieja (mismo número, regla 6).

Y aun siendo concluyente, sólo se aprueba si el **intervalo ±2 EE excluye el cero** y se cumple
el criterio pre-registrado.

## Error estándar agrupado por apertura (#201, aprobado por Felipe el 2026-12-22)
El ±2 EE de `intervalo` supone que cada operación es independiente. En estrategias direccionales sobre
muchos símbolos las operaciones abren juntas, así que el error real es mayor (×1.5–1.8 medido sobre las
curvas guardadas de T7; en largo+corto a la vez, ×0.9–1.0). `bt.metrics` entrega ahora, junto al `ic95` de
siempre (que no cambia), `eeDia`, `eeSemana` (EE de la media con las operaciones agrupadas por fecha de
apertura), `eeAgrupado` = **el mayor entre el ingenuo, el de día y el de semana**, e `ic95Agrupado`.
- **Regla para specs nuevas:** desde el id `2026-12-30` (`bt.spec.EE_AGRUPADO_DESDE`, paso 2 de #201,
  decidido por Felipe el 2026-12-29), `bt.evaluar` decide con `eeAgrupado`/`ic95Agrupado`: el criterio
  «±2 EE fuera del cero» y el ajuste por pruebas de la familia. El reporte muestra los dos EE. Las
  evaluaciones ya hechas y las specs con id anterior se leen con el EE ingenuo de siempre (regla 6: mismo
  número, no se re-evalúan). La robustez y el holdout (que deciden por avgR, no por EE) no cambian; la prueba hacia adelante
  (`bt.adelante`) sigue con el EE ingenuo y queda fuera de este paso.
- Con una operación por grupo el agrupado es idéntico al ingenuo (test).

## Criterio de holdout (endurecido el 2026-11-02)
Pasar el holdout con «avgR > 0» resultó demasiado fácil: `2026-11-02-trend4h-tope-7d` se aprobó con
+0.036 en holdout, el intervalo en el cero, negativo sin sus 10 mejores operaciones y conservando
sólo el 15% del avgR de desarrollo. Desde ahora, por defecto, el holdout además tiene que:
- **aguantar costos ×1.5** (avgR > 0);
- **no depender de pocas operaciones** (sin las 10 mejores, avgR ≥ 0);
- **conservar al menos 1/3 del avgR de desarrollo** (si se degrada más, era sobreajuste o un
  régimen que ya pasó).

**Desde las specs con id 2026-12-23 (#203):** «sin las 10 mejores» pasa a **sin el 1 % mejor de las
operaciones del holdout (mínimo 1)**: n=1000 saca 10, n=300 saca 3. Conservar ≥ 1/3 del avgR de desarrollo
no cambia (Felipe, 2026-12-22).

Las specs pueden aflojar alguno sólo justificándolo en la hipótesis. Las evaluaciones ya hechas no
se re-evalúan.

## Dos niveles: aprobada y observación (desde 2026-11-02)

Pedido de btc-signal-web sobre la primera aprobada. Si pasa desarrollo:
- **APROBADA** (`nivel: aprobada`): el holdout cumple todos los criterios estrictos **y** no está
  contaminado. Es la única candidata a real (decisión de Felipe, después del paper).
- **OBSERVACION** (`nivel: observacion`): holdout positivo pero falla algún criterio estricto, o
  contaminado. Entra a `approved.json` sólo para paper: se observa, no se concluye.
- **RECHAZADA**: holdout sin operaciones o con avgR neto ≤ 0.

**Holdout contaminado:** la spec lo declara (`holdout_contaminado: true`) o la evaluación lo deduce
(otra de la misma `familia` ya miró el holdout). Una variante de algo ya mirado necesita otra
evidencia: nunca pasa de observación con ese holdout.

**La ficha** que acompaña cada aprobada u observación (reporte y `approved.json`): `n_pruebas` y
`variantes` de la familia, `holdout_contaminado`, `preregistro` (commit y fecha en que la spec entró
al repo, verificable contra la fecha de la evaluación), peor caída en R por tramo, el cupo
(`max_por_direccion`) y, si tiene `madre`, la comparación en el mismo período y tokens (diferencia de
avgR con ±2 EE —conservador: suma varianzas aunque las muestras se solapan— y la peor caída de cada
una). El auditor avisa si falta algo.

**Cupo de cartera:** `config.max_por_direccion` simula el tope del bot (posiciones abiertas por
dirección entre todos los símbolos, en orden de tiempo y de símbolo). Aproximación: cada símbolo se
simula por separado, así que una señal descartada por el cupo no libera ese símbolo para otra.

## Sesgo de supervivencia: universo dinámico (desde 2026-11-03)

Medir en los tokens que siguen vivos hoy deja afuera a los que murieron (LUNA, FTT, SRM...), justo
los que más cayeron: infla cualquier estrategia que compre. `universo.dinamico: {top: N}` usa, para
cada mes, los N perpetuos USDT con más volumen en dólares el mes ANTERIOR (sin look-ahead), con al
menos 3 meses de historia, sin monedas estables ni perpetuos de activos tradicionales (acciones, ETF,
oro, petróleo: `bt.tradfi.SIMBOLOS_NO_CRIPTO`, lista a mano y la única), incluidos los que Binance retiró
después. Lo listado desde `bt.tradfi.INICIO_TRADFI` (dic-2025) que entra al top tiene que estar clasificado
en `bt.tradfi` (no cripto, o `CRIPTO_REVISADOS`): si no, el auditor falla (Felipe, 2027-01-01). La tabla empieza
en **2020-04** (antes no hay 3 meses de historia de futuros). Sólo
cuentan las señales de los meses en que el token era del top; una posición abierta sigue hasta su
salida. Un retirado sin velas en un tramo se anota en `simbolosSinDatos` y no es un error. La tabla
(`results/universo/futures-usdt.json`) se versiona y se actualiza sola cada mes. Es el universo por
defecto de las specs nuevas; las evaluaciones ya hechas no cambian.

## Prueba hacia adelante (desde 2026-11-03)

El holdout fijo se gasta con cada mirada. Cada mes `adelante.yml` corre cada aprobada u observación
con la misma spec, pero sólo sobre los datos POSTERIORES al fin del holdout que se miró al evaluarla:
nadie los vio al diseñarla. Con menos de 30 operaciones no se concluye. Si queda positiva con ±2 EE
fuera del cero, una observación es *candidata a subir*; si queda negativa, cualquier aprobada es
*candidata a bajar*. Es una sugerencia: el nivel lo cambia Felipe por PR (`results/reports/adelante.md`,
y el auditor lo avisa).

**Observación sin holdout (`confirmacion: adelante`, Felipe, 2027-01-01, #202).** Una spec `solo_desarrollo`
sin madre que pasa TODO el criterio de desarrollo (incluido el ajuste por pruebas de su familia) puede ir a
`approved.json` como `observacion` (sólo paper) con `confirmacion: adelante` y el holdout vacío. Es el camino
que #202 dejó escrito para tendencia («lo que pase desarrollo se confirma hacia adelante, no con el holdout
ya mirado 3 veces»). La prueba hacia adelante cuenta desde la fecha de la evaluación. Nunca entra sola: la pone
una persona con `python -m bt.evaluar --observacion-adelante <id>` y Felipe la fusiona por PR; el auditor falla
si la evaluación no cumple. Para subir a `aprobada` valen los mismos umbrales que cualquier observación
(≥ 6 meses hacia adelante, ≥ 100 trades, avgR − 2 EE > 0).

## Estabilidad de parámetros (desde 2026-11-03)

Si una estrategia pasa desarrollo, antes de mirar el holdout se corre otra vez en desarrollo con
TODOS sus parámetros numéricos ×0.8 y ×1.2 a la vez (un entero que no cambiaría al redondear se mueve
en 1). Un edge real no depende de los números exactos que se eligieron; uno sobreajustado se cae con
el vecino. Por ahora **informa** (reporte, ficha y aviso del auditor si un vecino conserva menos de la
mitad del avgR). Si la spec pone `criterio_aprobacion.estabilidad_minima` (p. ej. 0.5), decide: no
cumplirla rechaza sin gastar el holdout. Nunca se usa para elegir parámetros: los vecinos no se
"prueban para quedarse con el mejor".

**Desde el 2026-11-08 decide por defecto** (Felipe, issue #46): la PLANTILLA trae
`estabilidad_minima: 0.5`. Es un piso contra lo claramente frágil, no una calibración fina: las dos
evaluaciones que la midieron conservaron 82–91%. Las specs ya evaluadas no cambian.

## Corrección por número de pruebas (desde 2026-11-04)

Con ±2 EE, de cada 40 ideas sin edge una pasa por azar. Si en una familia se prueban muchas
variantes, la que "funcionó" puede ser esa. Con `criterio_aprobacion.ajuste_por_pruebas: true` (por
defecto en las specs nuevas), el avgR de desarrollo tiene que quedar a más de `z` errores estándar del
cero, con `z` de Bonferroni sobre `n_pruebas` (las variantes de la familia en este repo, más
`pruebas_previas`, más ella): 1 → 1.96, 2 → 2.24, 5 → 2.58, 8 → 2.73, 20 → 3.02. Es conservador a
propósito: las variantes de una familia se parecen y no son pruebas independientes. Las
evaluaciones ya hechas no cambian.

**Pruebas externas (Felipe, 2026-11-24, #104):** las mediciones de la misma familia hechas fuera de este repo
(btc-signal-web, otro activo u otra variante de la estrategia) **cuentan igual** en `pruebas_previas`. Es la opción
conservadora: una familia muy probada exige más, venga de donde venga la prueba. No se descuentan pruebas de
otro activo ni de otra temporalidad.

## Cribado en dos etapas (desde 2026-11-17)

Para que entren más ideas al embudo sin gastar el holdout (Felipe, 2026-11-17):

1. **Etapa 1, cribado:** una idea con evidencia **C** (o una B dudosa) se mide con una spec de medición
   (`medicion: true`, `solo_desarrollo: true`) con el **criterio de desarrollo completo** (avgR neto y ±2 EE,
   tramos, nulo, estabilidad, ajuste por pruebas). Nunca mira el holdout. Si pasa todo lo de desarrollo, el
   veredicto es NO_CONCLUYENTE con el único motivo «holdout no mirado» y `ideas.md` anota **«pasa el cribado»**.
2. **Etapa 2, confirmación:** la idea que pasó el cribado se pre-registra de nuevo **con la misma regla y los
   mismos parámetros** (nada se afina con lo visto), sin `medicion`. Su desarrollo ya se sabe que pasa: **lo que
   decide es el holdout**, mirado una vez, con el criterio de holdout de siempre.

Las dos etapas cuentan como pruebas de la familia en la corrección por número de pruebas. Una idea que no pasa
el cribado queda rechazada como cualquier otra (`decisiones.md`). La evidencia **D** no entra ni al cribado.

## Control nulo
Cuando aplique, comparar contra entradas al azar con la misma frecuencia y salida (TREND_1D en oro
se rechazó porque el azar rendía más que la regla).

## La brecha simulado-vs-vivo
Al 2026-10-11, producción de btc-signal-web: 91 trades, −0.332R, mientras el backtest daba ~0.
Deslizamiento y cooldowns ya descartados como causa. Hasta explicarla, un backtest positivo es
condición necesaria, no suficiente: por eso lo aprobado pasa primero por paper.

**Universo «listados» (desde 2026-12-04):** `universo.listados: {desde_dia: 1, hasta_dia: 14}` toma todos
los perpetuos de `results/universo/listados.json` (retirados incluidos; lo arma `bt.universo --listados`,
workflow `listados.yml`; sin el archivo falla diciendo cómo generarlo). De cada uno sólo cuentan las
señales de los días `desde_dia`–`hasta_dia` desde su primera vela diaria (día 1 = esa vela, conocida al
momento de la señal: sin look-ahead). Es para estudios de eventos de listado; no se combina con `dinamico`.
