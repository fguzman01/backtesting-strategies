# Backlog del sistema

**Generado desde los GitHub Issues** (`bt.backlog`, `backlog.yml`): no se edita a mano. Las tareas se crean y se mueven en los issues; Felipe decide con ✅/❌ (OPERACION.md). Lo anterior a los issues está en `backlog-historico.md`.

## Recomendadas para esta semana

1. **#112** Bajar las métricas de futuros (open interest, largos/cortos, volumen de compradores) de data.binance.vision
2. **#126** Confirmar en Actions las métricas de futuros (paso 2 de #112)
3. **#140** Confirmar create_time y cadencia de las métricas de futuros (paso 2 de #126)

## Espera tu decisión

| # | Tarea | Tipo | Prio | Riesgo | Estado | Qué decidir |
|---|---|---|---|---|---|---|
| [#157](https://github.com/fguzman01/backtesting-strategies/issues/157) | Decidir cómo se refleja en la factory la excepción de T7 apta para real (approved.json dice «sólo paper») | investigacion | P1 | medio | propuesta | aprobar o descartar |
| [#158](https://github.com/fguzman01/backtesting-strategies/issues/158) | Confirmar el secreto BOT_REPO_TOKEN antes del lunes 14-dic (primera corrida de paridad-cupo) | investigacion | P1 | bajo | propuesta | aprobar o descartar |
| [#159](https://github.com/fguzman01/backtesting-strategies/issues/159) | bt.auditoria: chequeo «nivel de la factory vs. nivel del bot» (paperOnly en el informe) | mejora | P2 | bajo | propuesta | aprobar o descartar |
| [#161](https://github.com/fguzman01/backtesting-strategies/issues/161) | Medir el costo de ejecución real de T7 (entrada/stop de la demo vs. paper) antes de encender el real | investigacion | P2 | medio | propuesta | aprobar o descartar |
| [#162](https://github.com/fguzman01/backtesting-strategies/issues/162) | Que el generador no encole ideas cuyos datos la estrategia aún no recibe (3 de 3 bloqueadas el 08-dic) | mejora | P2 | bajo | propuesta | aprobar o descartar |
| [#160](https://github.com/fguzman01/backtesting-strategies/issues/160) | Specs de evento: declarar «tenencia fija» para no repetir el aviso de timeout alto | mejora | P3 | bajo | propuesta | aprobar o descartar |

## En marcha

| # | Tarea | Tipo | Prio | Riesgo | Estado |
|---|---|---|---|---|---|
| [#112](https://github.com/fguzman01/backtesting-strategies/issues/112) | Bajar las métricas de futuros (open interest, largos/cortos, volumen de compradores) de data.binance.vision | mejora | P2 | medio | en-curso |
| [#126](https://github.com/fguzman01/backtesting-strategies/issues/126) | Confirmar en Actions las métricas de futuros (paso 2 de #112) | mejora | P2 | bajo | en-curso |
| [#140](https://github.com/fguzman01/backtesting-strategies/issues/140) | Confirmar create_time y cadencia de las métricas de futuros (paso 2 de #126) | mejora | P2 | bajo | en-curso |
| [#152](https://github.com/fguzman01/backtesting-strategies/issues/152) | Agregar las métricas de futuros por vela (media/percentil de todas las filas del día) para la idea 30 | mejora | P2 | bajo | en-curso |

## Requiere sesión con Felipe

| # | Tarea | Tipo | Prio | Riesgo | Estado |
|---|---|---|---|---|---|
| [#117](https://github.com/fguzman01/backtesting-strategies/issues/117) | Aclarar `paper.desde` en el informe del bot (btc-signal-web) para la revisión de T7 | investigacion | P1 | bajo | requiere-sesion |
| [#136](https://github.com/fguzman01/backtesting-strategies/issues/136) | Destrabar la idea 18: actualizar su fila en ideas.md ahora que #129 y listados.json existen | mejora | P1 | bajo | requiere-sesion |
| [#137](https://github.com/fguzman01/backtesting-strategies/issues/137) | Cola de ideas vacía por 4 corridas del explorador: decidir una familia nueva o reabrir una en pausa | mejora | P2 | bajo | requiere-sesion |

## Hechas (últimas 20)

- [#135](https://github.com/fguzman01/backtesting-strategies/issues/135) Correr `bt.puente --cupo 3` semanal en Actions (única fila «No» de la paridad con el bot) (2026-12-11)
- [#142](https://github.com/fguzman01/backtesting-strategies/issues/142) Datos nuevos: volumen de tomadores por vela y base perpetuo–spot (premiumIndexKlines) (2026-12-10)
- [#145](https://github.com/fguzman01/backtesting-strategies/issues/145) Pasar métricas de futuros y velas de spot a las estrategias (destraba ideas 29, 30 y 32) (2026-12-09)
- [#134](https://github.com/fguzman01/backtesting-strategies/issues/134) bt.puente: leer `desde` del nivel de la estrategia (hoy el aviso de ventana es código muerto con el informe real) (2026-12-08)
- [#129](https://github.com/fguzman01/backtesting-strategies/issues/129) Universo «listados» en bt.spec/bt.evaluar (destraba la idea 18) (2026-12-04)
- [#119](https://github.com/fguzman01/backtesting-strategies/issues/119) bt.auditoria: silenciar el aviso de timeout en specs ya diagnosticadas (2026-12-03)
- [#118](https://github.com/fguzman01/backtesting-strategies/issues/118) bt.puente: avisar si `desde` del informe es posterior al primer trade conocido (2026-12-01)
- [#120](https://github.com/fguzman01/backtesting-strategies/issues/120) Generar results/universo/listados.json en Actions para destrabar la idea 18 (2026-11-30)
- [#111](https://github.com/fguzman01/backtesting-strategies/issues/111) Universo de perpetuos recién listados (desbloquea la idea 18) (2026-11-29)
- [#104](https://github.com/fguzman01/backtesting-strategies/issues/104) Decidir cómo cuentan las pruebas_previas externas en la penalización Bonferroni (2026-11-24)
- [#103](https://github.com/fguzman01/backtesting-strategies/issues/103) Verificar si el paper del bot cobra funding en posiciones de ~3 días (T7) (2026-11-24)
- [#102](https://github.com/fguzman01/backtesting-strategies/issues/102) bt.puente --cupo: bajar solo las velas que faltan en un clon limpio (2026-11-23)
- [#47](https://github.com/fguzman01/backtesting-strategies/issues/47) Revisar la lista NO_CRIPTO del universo dinámico (2026-11-20)
- [#85](https://github.com/fguzman01/backtesting-strategies/issues/85) Backtest de T7 con cupo 3 por dirección en la ventana del paper (para la revisión de los 60 trades) (2026-11-19)
- [#84](https://github.com/fguzman01/backtesting-strategies/issues/84) bt.auditoria: avisar cuando una aprobada no le gana a su madre (2026-11-18)
- [#81](https://github.com/fguzman01/backtesting-strategies/issues/81) Motor: estrategias de corte transversal (ordenar símbolos entre sí cada vela) (2026-11-17)
- [#86](https://github.com/fguzman01/backtesting-strategies/issues/86) Verificar si el motor cobra el funding en futuros 4h y declararlo en la ficha (2026-11-16)
- [#68](https://github.com/fguzman01/backtesting-strategies/issues/68) Comparar TREND_4H_T7 con su madre (TREND_4H sin tope) en desarrollo (2026-11-14)
- [#62](https://github.com/fguzman01/backtesting-strategies/issues/62) Corregir el conteo de «aprobadas» del chequeo de snooping en bt.auditoria (2026-11-11)
- [#63](https://github.com/fguzman01/backtesting-strategies/issues/63) Ficha de approved.json: avgR sin sesgo de supervivencia y comparación con la madre (2026-11-10)

## Descartadas (últimas 20)

- [#45](https://github.com/fguzman01/backtesting-strategies/issues/45) Motor intrabar para scalps (5m–30m)
