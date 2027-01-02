# CLAUDE.md — backtesting-strategies

Punto de entrada para cualquier agente que trabaje en este repo. Leelo completo antes de tocar nada.

## Qué es

Una **factory de backtesting**: entra una idea de estrategia, sale un veredicto auditable
(APROBADA / OBSERVACION / RECHAZADA / NO CONCLUYENTE) contra un criterio escrito **antes** de correr.
Las aprobadas y en observación pasan a `results/approved.json` con su `nivel` (observación = sólo
paper), que consume `fguzman01/btc-signal-web` para operarlas en
paper y después en real. Objetivo de régimen: **una estrategia evaluada por día**.

Diseño completo de la factory: `02-DOCS/factory.md` (diagrama de agentes y flujo: `02-DOCS/diagrama-factory.mmd`).
**Qué estrategias se buscan (horizonte, activos, prioridad): `02-DOCS/alcance.md`.** Resumen:
cualquier tipo de estrategia que sea rentable, en cualquier activo operable en Binance, siempre
de scalp a diario (señal entre 5m y 1d, trades de horas a pocos días). Nada semanal ni de meses.

## Reglas (no sugerencias)

0. **Antes de proponer evaluar algo, buscá en `02-DOCS/decisiones.md`.** Está indexado por la
   pregunta. Lo que ya se midió no se vuelve a medir igual; una pregunta cerrada sólo se reabre con
   datos nuevos, más muestra o un mecanismo distinto. Al cerrar una pregunta, agregá una línea ahí.
1. **Pre-registro primero.** Ninguna corrida sin su spec en `specs/` con hipótesis, reglas,
   universo, ventana y criterio de aprobación. Cambiar el criterio después de ver el número
   invalida la evaluación.
2. **El holdout se mira una vez.** Corte fijo en `2025-09-09` (`bt.splits.HOLDOUT_DESDE`). El
   desarrollo no lo toca; el código recorta la ventana si no se pide explícitamente.
3. **Ningún avgR se cita sin su ventana y su config.** Un número sin ventana es una anécdota.
   Toda corrida queda registrada sola en `results/mediciones.jsonl` (`bt.bitacora`).
4. **Resultados en R, netos de comisión.** `avgRNeto` decide; el win rate es contexto.
5. **Sin look-ahead.** Una señal en la vela `t` sólo usa datos hasta el cierre de `t` y se ejecuta
   en la apertura de `t+1`. `bt.checks.chequear_lookahead` lo verifica; todo test de estrategia lo usa.
6. **Determinismo.** La misma spec sobre los mismos datos da el mismo número. Si no, es un bug.
7. **Lo que llega a dinero real lo aprueba Felipe.** Tocar `results/approved.json` siempre va por PR.
8. **El auditor tiene la última palabra sobre el proceso.** Si `python -m bt.auditoria` da una
   violación (❌), se arregla antes de seguir evaluando.

## Mapa

| Ruta | Qué |
|---|---|
| `02-DOCS/` | Brain: decisiones, reglas de medición, datos, diseño de la factory |
| `specs/` | Pre-registros (`AAAA-MM-DD-<slug>.yaml`) |
| `src/bt/data.py` | Descarga velas de data.binance.vision → `data/klines/` (fuera de git) |
| `src/bt/externos.py` | Velas 1d de fuera de Binance (Yahoo, lista cerrada), sólo para specs `medicion` con `mercado: externo` (excepción de Felipe, 2027-01-02) |
| `src/bt/engine.py` | Simulador por barras, dos modelos de llenado; trailing desde la entrada, breakeven y TP1/TP2 parcial |
| `src/bt/metrics.py` | avgR, ±2 EE, tramos, concluyente |
| `src/bt/splits.py` | Holdout fijo |
| `src/bt/checks.py` | Chequeos anti-sesgo |
| `src/bt/bitacora.py` | Registro de corridas |
| `src/bt/run.py` | CLI: corre una estrategia y registra |
| `src/bt/validacion.py` | Casos conocidos de btc-signal-web que el motor debe reproducir (Fase 2) |
| `src/bt/spec.py` | Carga y valida pre-registros (incluye el alcance: 5m–1d, timeout ≤ 28 días) |
| `src/bt/evaluar.py` | Evalúa una spec: desarrollo → criterio → holdout una vez → reporte / approved.json |
| `src/bt/nulo.py` | Control nulo: entradas al azar con la misma duración y riesgo |
| `src/bt/sitio.py` | Dashboard estático para GitHub Pages |
| `src/bt/auditoria.py` | Auditor determinista: ¿se cumple la metodología? (corre en el CI) |
| `.claude/agents/auditor.md` | Agente auditor: proceso, metodología, rechazadas y paridad con el bot real; propone mejoras (semanal) |
| `02-DOCS/ideas.md` | Cola de ideas: de acá sale la próxima spec. Las ideas de rechazadas exigen un mecanismo nuevo |
| `.claude/agents/investigador.md` | Rutina diaria: idea en cola → spec + estrategia + test → PR con auto-merge |
| `.claude/agents/revisor.md` | Revisor de sesgos con contexto limpio: critica cada spec antes del PR (`specs/revisiones/<id>.md`); «bloquea» frena el auto-merge |
| `.claude/agents/puente.md` | Rutina semanal: trae el informe del paper del bot (rama `factory-paper`) y los issues `retro` → `02-DOCS/retroalimentacion.md` |
| `src/bt/puente.py` | Lee el informe del bot, lo resume y lo anota; el auditor avisa si una aprobada rinde peor en paper |
| `.github/workflows/sincronizar-bot.yml` | Al cambiar `approved.json`, abre solo el PR con la copia en btc-signal-web (`dev`) |
| `OPERACION.md` | **Marco de operación autónoma** en la factory (roles diarios, Telegram, qué pasa solo y qué pide ✅). El marco genérico y canónico está en `MARCO.md` de fguzman01/operador |
| `src/bt/operador.py` | Tarjetas y cierre del día al grupo de Telegram vía el operador (`tarjetas.yml`, `cierre.yml` 21:00) |
| `.operador.yml` | Configuración del marco para este repo: etiquetas de los issues, grupo de Telegram |
| `.claude/agents/disenador.md` | Diseñador + atención de pedidos (19:45): plan en el issue → `estado:diseñada` → tarjeta a Felipe |
| `.claude/agents/desarrollador.md` | Desarrollador (05:15 lun–vie): UN issue `en-curso` → PR `[dev]` con `Closes #N`, revisado por `revisor-codigo` |
| `.claude/agents/po.md` | Analista/PO: mantiene las tareas del sistema como GitHub Issues (`estado:` `tipo:` `prio:` `riesgo:`) |
| `02-DOCS/backlog.md` | Vista **generada** desde los issues (`bt.backlog`, `backlog.yml`); no se edita a mano |
| `.claude/agents/explorador.md` | Rutina semanal: investiga estrategias conocidas → `02-DOCS/catalogo.md` → cola de ideas |
| `02-DOCS/catalogo.md` | Catálogo de estrategias conocidas con su evidencia (A–D) y **mapa de familias** (≥ 3 abiertas), mantenido por el explorador |
| `.claude/agents/generador.md` | Rutina lun y jue: arma ideas desde los datos que ya hay (datos × mecanismo × horizonte) → cola de cribado |
| `scripts/rutas_automerge.py` | Qué rutas puede fusionar sola la rutina (usado por `automerge.yml`) |
| `src/bt/strategies/` | Una estrategia por archivo, función `senales(df, **params)`. `tendencia_donchian` = TREND_1D |
| `tests/referencia/` | Copias de scripts de btc-signal-web usadas como oráculo en los tests de paridad |
| `results/` | `mediciones.jsonl`, reportes, `approved.json` |
| `src/bt/universo.py` | Universo sin sesgo de supervivencia: los más operados de cada mes, con los retirados (`results/universo/`) |
| `src/bt/adelante.py` | Prueba hacia adelante mensual de lo aprobado, con datos posteriores a su evaluación (`adelante.yml`) |
| `src/bt/cartera.py` | Las aprobadas juntas: peor caída de la cartera y correlación mensual (`results/reports/cartera.md`, mensual) |
| `src/bt/resumen.py` | Resumen semanal a Felipe por Telegram (`resumen.yml`, lunes) |
| `src/bt/contrato.py` | Formato de `approved.json` que lee btc-signal-web (Fase 5); se valida en el CI |

## Comandos

```bash
pip install -e '.[dev]'
pytest
ruff check .
python -m bt.data BTCUSDT 1d 2020-01            # baja velas
python -m bt.run donchian_breakout BTCUSDT 1d --nota "prueba"
python -m bt.validacion --bajar                  # Fase 2: ¿reproduce btc-signal-web?
python -m bt.evaluar specs/<id>.yaml --bajar     # evalúa un pre-registro
python -m bt.sitio                               # genera _site/index.html
python -m bt.auditoria                           # ¿se cumple la metodología?
```

## Proyecto hermano

`fguzman01/btc-signal-web` tiene el motor original en TypeScript (`src/lib/backtest/`) y la
historia completa de mediciones (`DECISIONES.md`, `data/mediciones.jsonl`). Las convenciones de
este repo (R, comisión 0.05%/lado, llenado conservador, holdout 2025-09-09, esquema de la
bitácora) salen de ahí a propósito, para que los números sean comparables.
