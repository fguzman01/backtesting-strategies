# Referencia de SCALP_1H (copia de btc-signal-web)

Copia sin cambios de los archivos de `fguzman01/btc-signal-web`, rama `dev`, commit `d270de3` (2026-12-22), que definen SCALP_1H en el bot. Sirve de oráculo para los tests de paridad, igual que `tests/referencia/tendencia_diaria_ref.py`. No se ejecuta ni se importa desde `bt`.

SCALP_1H es el motor de tendencia `evaluateScalp5m` corriendo sobre velas de 1 hora, con los umbrales de `SCALP_1H_THRESHOLDS`.

## Qué mirar para cada issue

**#184 (la señal):**
- `src/lib/strategy/scalp5mEngine.ts`: el motor (`evaluateScalp5m`), con el puntaje y las condiciones de entrada.
- `src/config/strategyThresholds.ts`: `SCALP_1H_THRESHOLDS` (puntaje mínimo, cooldown, etc.).
- `src/lib/backtest/runner.ts`: cómo el backtest del bot arma el contexto (régimen semanal, gate de tendencia 4h, ADX) y llama al motor para `SCALP_1H`.
- `src/lib/indicators/`, `src/lib/strategy/swings.ts`, `src/lib/strategy/evaluation.ts` y `src/lib/types/trading.ts`: lo que el motor usa.
- `src/config/strategies.ts`: el registro de SCALP_1H (símbolos, TP1, timeout).

**#185 (entrar como el bot):**
- `src/lib/backtest/outcome.ts`: la simulación de la entrada con las dos puertas y el llenado al mercado.
- `src/lib/backtest/types.ts`: la opción `puertas` y `maxDeslizamientoR`.
- `src/lib/backtest/intrabar.ts`: el recorrido por velas de 1m.
- `src/lib/backtest/replay.ts`: el replay de señales en espera como el bot.
- `src/config/strategies.ts`: `MAX_DESLIZAMIENTO_R = 0.6` y `deslizamientoEnR`.

`strategies.ts` lee variables de entorno del bot (solo sus nombres aparecen aquí, sin valores); no hacen falta para la paridad.
