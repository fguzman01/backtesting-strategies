veredicto: observaciones
2027-01-01-fin-de-semana-tradfi

- Fiel a la idea (7b): la entrada es a las 09:00 ET y no a las 09:30. Lo explica el propio límite de la idea (velas de 1h) y Felipe lo aprobó en la sesión (fila 53 de `ideas.md`), así que no bloquea. Ojo: la media hora 09:00–09:30 incluye el re-anclaje de la apertura. El número mezcla «la apertura corrige» con «la sesión del lunes corrige», y la idea sólo medía lo segundo. Además pasa de un coeficiente a R por signo, con stop: un rFS mínimo pesa lo mismo que uno grande.
- `hipotesis`, lectura (b): `bt.evaluar` no la aplica y es asimétrica. La continuación se decide sólo con el IC del bruto, sin `tramos_positivos_minimo`, `supera_nulo_p95`, `estabilidad_minima` ni ajuste. La spec de continuación se mediría sobre la misma ventana (todo hasta 2026-12-31), o sea doble uso de los datos. Conviene dejar escrito que esa 2.ª prueba se juzga sólo hacia adelante (desde 2027-01-01) o con los mismos filtros.
- Costos (`config`): `deslizamiento_pct: 0` entrando a las 09:00 ET, antes de la apertura de NYSE, y en nombres finos (AAOI, AXTI, RUM, GPRO, EIDO…). La comisión en R está bien declarada (0.02–0.1R), pero el spread del libro a esa hora puede superarla. Costo al borde.
- Stop de 4 ATR(120) en SPY, QQQ, KO y JNJ: queda a ~1 % y puede saltar a menudo, lo que recorta rL. Ya está declarado; la estabilidad sólo informa sobre el stop.
- Muestra: el n efectivo son ~40–50 semanas. `eeSemana` agrupa por semana ISO de apertura, así que coincide con agruparlas por fin de semana ✓. En `results/universo/listados.json` el primero aparece el 2026-02-02 (HOOD) y la mayoría desde abril, así que las primeras semanas pesan poco.
- 11 de los 157 símbolos no están en `listados.json`: NVDA, TSLA, QQQ, MU, MSTR, GOOGL, INTC, MRVL, CRCL, EWY y SNDK. Hay que confirmar que tienen velas de 1h; si no, el universo real es más chico que el declarado.
- Sin look-ahead:
  - `ref` y `momento_ref` sólo hacen ffill.
  - El ATR es de Wilder y no es centrado.
  - La señal usa la vela que cierra a las 09:00 ET y la salida se aplica en la apertura siguiente.
  - `chequear_lookahead` se llama con los params de la spec y con ×0.8.
  - Los 9 feriados de 2026 de `FERIADOS_NYSE` están bien.
  - Los 7 tests pasan y `bt.spec` valida la spec sin errores.
- Lo que está en regla:
  - El criterio es igual o más exigente que la plantilla (`n_minimo` 300).
  - La familia es nueva y `pruebas_previas: 0` cuadra con `decisiones.md`.
  - La lista fija coincide exacto con `ACCIONES_EEUU` y está justificada.
  - No hay holdout, según la regla de la ventana no cripto.
