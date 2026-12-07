veredicto: observaciones
2026-12-07-listado-corto-dia2

- Repetida / snooping: nada cerrado. Familia `listados` nueva (`pruebas_previas: 0`), sin `madre`. Parámetros (stop 25 %, tope 7 d, día 2) de la idea y de la dirección común de las fuentes, no de datos de este repo. Una sola configuración. `holdout_contaminado: false` creíble.
- Criterio: igual a `PLANTILLA.yaml`. `solo_desarrollo: true` con `medicion: true` es un cribado legítimo.
- Fiel a la idea: respeta sentido (corto), día de entrada y universo. Se aparta en stop (25 % fijo en vez de ATR, porque con una vela no hay ATR) y tenencia (7 d dentro del tope de 14). No bloquea.
- Cupo `max_por_direccion: 3` (riesgo principal): los listados se agrupan en el tiempo y cada corto dura hasta 7 días; el cupo descartará parte de las señales y puede dejar `n < 200`. El desarrollo tendría ~400 listados antes del cupo.
- Auditoría 2026-12-06 (punto 4): pedía filtro de liquidez y control nulo con la misma antigüedad. La spec no tiene ninguno; declara el riesgo, pero el nulo no replica «primeros días de vida» y `supera_nulo_p95` no aísla el efecto listado.
- Costos: la comisión en R es despreciable (~0.008 R). El riesgo real es el llenado y el spread de los primeros días (subestimado, reconocido en la spec). Un hueco sobre el stop puede dar pérdidas > 1 R.
- Evidencia: C y las fuentes se contradicen (IOSG: media +27 %; RockawayX: ~0 a 30 d). La dirección corta sale de resúmenes.
- Universo: `listados` con retirados, sin sesgo de supervivencia; el truncamiento 2020-01-01 se neutraliza con `desde: 2020-02-01`.
- Alcance: stop o timeout a 7 velas diarias.
- Look-ahead: ninguno; el test llama a `chequear_lookahead` con los params de la spec; 4 tests pasan.
- Ambigüedad menor: el `riesgo` es `stop_pct × cierre del día 1` sumado a la entrada real, no 25 % exacto de la entrada.
