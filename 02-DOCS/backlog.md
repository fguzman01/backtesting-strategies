# Backlog del sistema

**Generado desde los GitHub Issues** (`bt.backlog`, `backlog.yml`): no se edita a mano. Las tareas se crean y se mueven en los issues; Felipe decide con ✅/❌ (OPERACION.md). Lo anterior a los issues está en `backlog-historico.md`.

## Recomendadas para esta semana

1. **#186** SCALP_1H 3/3: caso de paridad en bt.validacion (−0.128, n≈6250) y habilitar la idea 44 (parte de #179)
2. **#201** Error estándar agrupado por día o semana en bt.metrics y nueva lectura de T7
3. **#112** Bajar las métricas de futuros (open interest, largos/cortos, volumen de compradores) de data.binance.vision

## Espera tu decisión

| # | Tarea | Tipo | Prio | Riesgo | Estado | Qué decidir |
|---|---|---|---|---|---|---|
| [#217](https://github.com/fguzman01/backtesting-strategies/issues/217) | bt.evaluar: no escribir «pasa el cribado» en specs de medición cuando la diferencia contra la madre es ≤ 0 (+ chequeo en bt.auditoria) | mejora | P1 | medio | propuesta | aprobar o descartar |
| [#218](https://github.com/fguzman01/backtesting-strategies/issues/218) | Anotar que ninguna salida alternativa mejora a T7 (idea 49) y corregir el texto engañoso de ideas.md | investigacion | P2 | bajo | propuesta | aprobar o descartar |
| [#219](https://github.com/fguzman01/backtesting-strategies/issues/219) | Specs de evento: usar salida tenencia_fija en la plantilla y en las próximas specs | mejora | P3 | bajo | propuesta | aprobar o descartar |

## En marcha

| # | Tarea | Tipo | Prio | Riesgo | Estado |
|---|---|---|---|---|---|
| [#186](https://github.com/fguzman01/backtesting-strategies/issues/186) | SCALP_1H 3/3: caso de paridad en bt.validacion (−0.128, n≈6250) y habilitar la idea 44 (parte de #179) | mejora | P1 | medio | en-curso |
| [#201](https://github.com/fguzman01/backtesting-strategies/issues/201) | Error estándar agrupado por día o semana en bt.metrics y nueva lectura de T7 | mejora | P1 | medio | en-curso |
| [#112](https://github.com/fguzman01/backtesting-strategies/issues/112) | Bajar las métricas de futuros (open interest, largos/cortos, volumen de compradores) de data.binance.vision | mejora | P2 | medio | en-curso |
| [#126](https://github.com/fguzman01/backtesting-strategies/issues/126) | Confirmar en Actions las métricas de futuros (paso 2 de #112) | mejora | P2 | bajo | en-curso |
| [#202](https://github.com/fguzman01/backtesting-strategies/issues/202) | Reabrir la familia tendencia con presupuesto de pruebas y alternancia mejorar/nuevo | mejora | P2 | bajo | en-curso |
| [#204](https://github.com/fguzman01/backtesting-strategies/issues/204) | Abrir intradía cuando cierre #185: SCALP_1H e idea 44 primero | mejora | P2 | medio | en-curso |
| [#191](https://github.com/fguzman01/backtesting-strategies/issues/191) | bt.auditoria: leer paridad-cupo.md y avisar si el backtest queda fuera del IC del paper o el reporte tiene > 14 días | mejora | P3 | bajo | en-curso |

## Requiere sesión con Felipe

| # | Tarea | Tipo | Prio | Riesgo | Estado |
|---|---|---|---|---|---|
| [#161](https://github.com/fguzman01/backtesting-strategies/issues/161) | Medir el costo de ejecución real de T7 (entrada/stop de la demo vs. paper) antes de encender el real | investigacion | P1 | medio | requiere-sesion |
| [#189](https://github.com/fguzman01/backtesting-strategies/issues/189) | El informe del bot debe traer paperOnly/aptaReal para que el chequeo de nivel deje de dar «sin dato» | mejora | P2 | bajo | requiere-sesion |

## Hechas (últimas 20)

- [#203](https://github.com/fguzman01/backtesting-strategies/issues/203) Criterios de aprobación para estrategias con ganancias asimétricas (tendencia) (2026-12-24)
- [#185](https://github.com/fguzman01/backtesting-strategies/issues/185) SCALP_1H 2/3: entrada al cruce con velas de 1m en el motor, detrás de un parámetro (parte de #179) (2026-12-23)
- [#184](https://github.com/fguzman01/backtesting-strategies/issues/184) SCALP_1H 1/3: portar la señal a la factory con oráculo y test sin look-ahead (parte de #179) (2026-12-23)
- [#190](https://github.com/fguzman01/backtesting-strategies/issues/190) bt.auditoria: aviso «familia con ≥ 5 pruebas sin positivas» (rotación de familias) (2026-12-22)
- [#140](https://github.com/fguzman01/backtesting-strategies/issues/140) Confirmar create_time y cadencia de las métricas de futuros (paso 2 de #126) (2026-12-21)
- [#160](https://github.com/fguzman01/backtesting-strategies/issues/160) Specs de evento: declarar «tenencia fija» para no repetir el aviso de timeout alto (2026-12-21)
- [#179](https://github.com/fguzman01/backtesting-strategies/issues/179) SCALP_1H en la factory: portar la señal y operar como el bot (para la idea 44) (2026-12-18)
- [#162](https://github.com/fguzman01/backtesting-strategies/issues/162) Que el generador no encole ideas cuyos datos la estrategia aún no recibe (3 de 3 bloqueadas el 08-dic) (2026-12-18)
- [#159](https://github.com/fguzman01/backtesting-strategies/issues/159) bt.auditoria: chequeo «nivel de la factory vs. nivel del bot» (paperOnly en el informe) (2026-12-17)
- [#158](https://github.com/fguzman01/backtesting-strategies/issues/158) Confirmar el secreto BOT_REPO_TOKEN antes del lunes 14-dic (primera corrida de paridad-cupo) (2026-12-14)
- [#152](https://github.com/fguzman01/backtesting-strategies/issues/152) Agregar las métricas de futuros por vela (media/percentil de todas las filas del día) para la idea 30 (2026-12-14)
- [#157](https://github.com/fguzman01/backtesting-strategies/issues/157) Decidir cómo se refleja en la factory la excepción de T7 apta para real (approved.json dice «sólo paper») (2026-12-13)
- [#137](https://github.com/fguzman01/backtesting-strategies/issues/137) Cola de ideas vacía por 4 corridas del explorador: decidir una familia nueva o reabrir una en pausa (2026-12-13)
- [#117](https://github.com/fguzman01/backtesting-strategies/issues/117) Aclarar `paper.desde` en el informe del bot (btc-signal-web) para la revisión de T7 (2026-12-13)
- [#136](https://github.com/fguzman01/backtesting-strategies/issues/136) Destrabar la idea 18: actualizar su fila en ideas.md ahora que #129 y listados.json existen (2026-12-13)
- [#135](https://github.com/fguzman01/backtesting-strategies/issues/135) Correr `bt.puente --cupo 3` semanal en Actions (única fila «No» de la paridad con el bot) (2026-12-11)
- [#142](https://github.com/fguzman01/backtesting-strategies/issues/142) Datos nuevos: volumen de tomadores por vela y base perpetuo–spot (premiumIndexKlines) (2026-12-10)
- [#145](https://github.com/fguzman01/backtesting-strategies/issues/145) Pasar métricas de futuros y velas de spot a las estrategias (destraba ideas 29, 30 y 32) (2026-12-09)
- [#134](https://github.com/fguzman01/backtesting-strategies/issues/134) bt.puente: leer `desde` del nivel de la estrategia (hoy el aviso de ventana es código muerto con el informe real) (2026-12-08)
- [#129](https://github.com/fguzman01/backtesting-strategies/issues/129) Universo «listados» en bt.spec/bt.evaluar (destraba la idea 18) (2026-12-04)

## Descartadas (últimas 20)

- [#45](https://github.com/fguzman01/backtesting-strategies/issues/45) Motor intrabar para scalps (5m–30m)
