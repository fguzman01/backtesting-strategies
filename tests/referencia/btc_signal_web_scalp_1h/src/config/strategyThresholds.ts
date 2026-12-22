/**
 * Strategy-specific thresholds and configuration
 * 
 * Centralizes all strategy parameters to avoid hardcoded magic numbers
 * scattered throughout the codebase.
 */

/**
 * SWING_1H Strategy Configuration
 * 
 * Low-frequency swing trading (1H timeframe)
 * Designed for Trading Plan Único - single active plan per symbol
 */
export const SWING_1H_THRESHOLDS = {
  // Lifecycle thresholds
  approachingPct: 0.5,           // Entry within 0.5% triggers APPROACHING state
  invalidateFomoR: 0.75,         // Anti-FOMO: invalidate if price moves > 0.75R against setup
  maxLifeHours: 12,              // Expire WAITING/APPROACHING after 12 hours (was 24)
  triggerCrossMode: 'cross',     // Require actual price cross (not "near")
  
  // Notification cooldowns (minutes)
  cooldownMinutes: {
    triggered: 90,               // 90 min cooldown for TRIGGERED notifications
    approaching: 120,            // 120 min cooldown for APPROACHING (notify once)
    terminal: 0,                 // No cooldown for EXPIRED/INVALIDATED/REPLACED
  },
  
  // Quality filters
  minScoreForNotification: 80,   // Minimum score to notify
  maxDistanceForWaiting: 0.35,   // WAITING signals beyond 0.35% from entry are filtered
} as const;

/**
 * SCALP_5M Strategy Configuration
 * 
 * High-frequency scalping (5m timeframe)
 * Multiple signals per symbol+direction allowed
 */
export const SCALP_5M_THRESHOLDS = {
  // Lifecycle thresholds
  approachingPct: 0.15,          // Entry within 0.15% triggers APPROACHING
  invalidateDistance: 0.005,     // Invalidate if price moves 0.5% against
  maxLifeMinutes: 30,            // Expire WAITING after 30 minutes
  
  // Notification cooldowns (minutes)
  cooldownMinutes: {
    default: 10,                 // Default cooldown for all states
  },
  
  // Limits
  maxWaitingPerKey: 1,           // Max 1 WAITING signal per symbol+direction

  // Quality gate for paper bot position opening
  minScoreForPaperBot: 70,       // Only open paper positions for signals scoring >= 70 (lowered from 75 — 2026-05-30)
} as const;

/**
 * SCALP_15M — la misma lógica de SCALP_5M sobre velas de 15 minutos.
 *
 * No es una estrategia nueva: es SCALP_5M en otra escala. Se separa para poder
 * medirlas en paralelo sin que una contamine a la otra.
 *
 * ── Por qué ─────────────────────────────────────────────────────────────────
 * Backtest de 3 años con la compuerta de score, avgR NETO, timeout 480:
 *
 *              5m       15m
 *   BTC      +0.001   +0.072
 *   ETH      +0.057   +0.184
 *   SOL      +0.115   +0.167
 *
 * Tres de tres, y las tres concluyentes en 15m. Valida además fuera de muestra
 * en BTC: desarrollo y holdout positivos en los cinco timeouts probados.
 *
 * Dos efectos que se componen. El esperado: el stop basado en swings es más
 * ancho en velas grandes (0.28% contra 0.50% de mediana), así que la comisión
 * pesa 44% menos. El que NO era predecible: el edge BRUTO también sube
 * (+0.075R → +0.208R en BTC). No es sólo menos peaje — acierta mejor por
 * unidad de riesgo.
 *
 * ── Valores ─────────────────────────────────────────────────────────────────
 * Los de ciclo de vida se escalan ×3 respecto de SCALP_5M, que es la relación
 * entre las velas. El score mínimo y los límites no se tocan: cambiar más de
 * una cosa a la vez haría imposible atribuir la diferencia.
 */
export const SCALP_15M_THRESHOLDS = {
  approachingPct: 0.15,          // igual: es un porcentaje de precio, no de tiempo
  invalidateDistance: 0.005,     // igual, por lo mismo
  maxLifeMinutes: 90,            // 30 x 3

  cooldownMinutes: {
    default: 30,                 // 10 x 3
  },

  maxWaitingPerKey: 1,
  minScoreForPaperBot: 70,       // igual que SCALP_5M, a propósito
} as const;

/**
 * SCALP_30M — el mismo motor una temporalidad más arriba.
 *
 * Mismo criterio que se usó al crear los de 15m: los valores de CICLO DE VIDA se
 * escalan con la relación entre velas (x2 respecto de 15m, x6 respecto de 5m) y
 * el score mínimo y los límites NO se tocan. Cambiar más de una cosa a la vez
 * haría imposible atribuir la diferencia a la temporalidad, que es justamente lo
 * que se está midiendo.
 *
 * Los porcentajes de precio quedan igual a propósito: `approachingPct` y
 * `invalidateDistance` son distancias al entry, no tiempos, y no tienen por qué
 * escalar con la vela.
 */
export const SCALP_30M_THRESHOLDS = {
  approachingPct: 0.15,          // igual: es un porcentaje de precio, no de tiempo
  invalidateDistance: 0.005,     // igual, por lo mismo
  maxLifeMinutes: 180,           // 90 x 2

  cooldownMinutes: {
    default: 60,                 // 30 x 2
  },

  maxWaitingPerKey: 1,
  minScoreForPaperBot: 70,       // igual que las otras dos, a propósito
} as const;

/**
 * SCALP_1H — el mismo motor otra temporalidad más arriba.
 *
 * Mismo criterio que al crear los de 15m y 30m: los valores de CICLO DE VIDA se
 * escalan con la relación entre velas (x2 respecto de 30m) y el score mínimo y los
 * límites NO se tocan. Cambiar más de una cosa a la vez haría imposible atribuir
 * la diferencia a la temporalidad, que es lo único que se quiere medir.
 *
 * ⚠️ NO confundir con SWING_1H_THRESHOLDS. Son dos estrategias distintas sobre la
 * misma vela de 1 hora, con motores distintos: SWING_1H mira cinco series y busca
 * swings; esta corre `evaluateScalp5m`, el motor de tendencia, igual que las de 5m,
 * 15m y 30m. Comparten la temporalidad y nada más.
 */
export const SCALP_1H_THRESHOLDS = {
  approachingPct: 0.15,          // igual: es un porcentaje de precio, no de tiempo
  invalidateDistance: 0.005,     // igual, por lo mismo
  maxLifeMinutes: 360,           // 180 x 2

  cooldownMinutes: {
    default: 120,                // 60 x 2
  },

  maxWaitingPerKey: 1,
  minScoreForPaperBot: 70,       // igual que las otras tres, a propósito
} as const;
/**
 * SCALP_5M_RANGE Strategy Configuration
 *
 * Mean-reversion en mercados neutrales (sin tendencia clara en 4H).
 * Complementa a SCALP_5M: opera cuando ADX(4H) es bajo, comprando cerca
 * del piso del canal Donchian y vendiendo cerca del techo, en vez de
 * esperar rupturas direccionales.
 *
 * 100% paper-only — nunca llega al Real Bot (ver signalPipeline.ts Step 5.7).
 */
export const SCALP_5M_RANGE_THRESHOLDS = {
  // Gate: solo opera cuando NO hay tendencia clara en 4H
  adxMaxForRange: 20,            // ADX(4H) debe estar por debajo de esto

  // Canal Donchian (5m)
  donchianPeriod: 20,

  // RSI extremo para confirmar rebote en el borde del canal
  rsiOversold: 30,                // LONG solo si RSI14 <= 30 cerca del piso
  rsiOverbought: 70,               // SHORT solo si RSI14 >= 70 cerca del techo

  // Tolerancia: qué tan cerca del borde del canal debe estar el precio para considerarse "toque"
  bandTouchTolerancePct: 0.0015,   // 0.15%

  // Límites de riesgo (mismo patrón que SCALP_5M)
  minRiskPct: 0.0050,               // 0.50% mínimo entry→stop
  maxRiskPct: 0.015,                // 1.5% máximo entry→stop

  // Lifecycle
  maxLifeMinutes: 45,               // Expira WAITING después de 45 min (igual que SCALP_5M)

  // Notification cooldowns (minutes)
  cooldownMinutes: {
    default: 10,
  },

  // Límites
  maxWaitingPerKey: 1,

  // Quality gate para abrir posición paper
  minScoreForPaperBot: 70,
} as const;

/**
 * SCALP_5M_BREAKOUT Strategy Configuration
 *
 * Ruptura por compresión de volatilidad (squeeze + breakout con volumen).
 * Complementa a SCALP_5M (tendencia ya confirmada) y SCALP_5M_RANGE (rango
 * ya establecido): sin filtro de ADX, opera puramente sobre estructura de
 * precio/volumen en 5m para capturar el arranque de una tendencia nueva.
 *
 * 100% paper-only — nunca llega al Real Bot (ver signalPipeline.ts Step 5.7,
 * guard vía config/strategies.ts isPaperOnly).
 *
 * Valores de arranque razonables, no calibrados — se ajustan con la muestra
 * real en dev, igual que se hizo con SCALP_5M_RANGE.
 */
export const SCALP_5M_BREAKOUT_THRESHOLDS = {
  // Canal Donchian (5m) para medir compresión y nivel de ruptura
  donchianPeriod: 20,

  // Ventana para el promedio móvil del ancho del canal (detección de squeeze)
  widthLookbackBars: 20,

  // El ancho actual debe ser <= este ratio del ancho promedio para considerarse "comprimido"
  compressionRatio: 0.65,

  // Buffer sobre el borde del canal previo para confirmar ruptura real (no solo "tocar")
  breakoutBufferPct: 0.0008,

  // Confirmación de volumen: la vela de ruptura debe superar este múltiplo del volumen promedio
  volumeLookbackBars: 20,
  minVolumeRatio: 1.3,

  // ATR para el stop (no se apoya en el nivel recién roto, a diferencia de RANGE)
  atrPeriod: 14,
  atrStopMult: 1.2,

  // Límites de riesgo (mismo patrón que SCALP_5M / SCALP_5M_RANGE)
  minRiskPct: 0.0035,
  maxRiskPct: 0.015,

  // Lifecycle — nace TRIGGERED, sin WAITING (igual que SCALP_5M_RANGE)
  maxLifeMinutes: 45,

  // Notification cooldowns (minutes)
  cooldownMinutes: {
    default: 10,
  },

  // Límites
  maxWaitingPerKey: 1, // no usado (nace TRIGGERED), se mantiene por paridad de forma con RANGE

  // Quality gate para abrir posición paper
  minScoreForPaperBot: 70,
} as const;

/**
 * SCALP_5M_PULLBACK Strategy Configuration
 *
 * Compra el retroceso DENTRO de una tendencia confirmada — el momento opuesto
 * al que capturan las otras tres:
 *  - SCALP_5M entra en la RUPTURA del swing high (compra fuerza en máximos).
 *  - SCALP_5M_RANGE necesita ADX bajo (rango establecido), no dispara en tendencia.
 *  - SCALP_5M_BREAKOUT necesita compresión previa (squeeze).
 * Ninguna compra la corrección dentro de una tendencia que sigue intacta.
 *
 * Idea: en un uptrend real el precio no sube en línea recta — retrocede a la
 * EMA20 y rebota. Este motor espera ese toque y entra cuando el precio la
 * recupera (confirmación de que el retroceso terminó), con el stop debajo del
 * mínimo del retroceso: si lo rompe, la tesis falla y se sale barato.
 *
 * 100% paper-only — nunca llega al Real Bot (ver config/strategies.ts).
 *
 * ⚠️ Umbrales de arranque, sin calibrar en producción.
 */
export const SCALP_5M_PULLBACK_THRESHOLDS = {
  // Gate: exige tendencia CLARA en 4H (más estricto que SCALP_5M, que usa 15).
  // Comprar retrocesos sin tendencia de fondo es comprar caídas.
  minAdx4h: 20,

  // Ventana donde se busca el toque a la EMA20 (retroceso reciente).
  // 10 y no 6: con 6 velas se perdían retrocesos que tocaron la EMA un poco antes
  // y recién recuperaron después. Backtest sobre 20.8 días: 6→54.3%, 10→59.4% de
  // acierto. (12 daba 60.0%, pero la diferencia con 10 está dentro del ruido y no
  // hay razón estructural para preferirlo — se eligió 10 para no sobreajustar.)
  pullbackLookbackBars: 10,

  // Qué tan cerca de la EMA20 debe llegar el mínimo para contar como "toque"
  emaTouchTolerancePct: 0.0015, // 0.15%

  // Si el precio ya se alejó demasiado de la EMA20, el rebote ya ocurrió:
  // entrar ahí es perseguir el movimiento con el stop lejos.
  // 0.2% y no 0.4%: exigir entrada más cerca de la EMA mejoró el acierto de forma
  // consistente en todas las ventanas probadas (ej. con look=10: 57.7% → 59.4%).
  maxExtensionFromEmaPct: 0.002, // 0.2%

  // RSI durante el retroceso. Ni sobrecomprado (no hubo corrección) ni
  // desplomado (la tendencia se rompió, no es un pullback).
  rsiLongMin: 38,
  rsiLongMax: 58,
  rsiShortMin: 42,
  rsiShortMax: 62,

  // Buffer bajo el mínimo del retroceso para el stop
  stopBufferPct: 0.0005,

  // Límites de riesgo (mismo patrón que las otras tres)
  minRiskPct: 0.0035,
  maxRiskPct: 0.015,

  // Lifecycle — nace TRIGGERED, sin WAITING
  maxLifeMinutes: 45,

  cooldownMinutes: {
    default: 10,
  },

  maxWaitingPerKey: 1,
  minScoreForPaperBot: 70,
} as const;

/**
 * Market Conditions Filter — "cuándo NO operar"
 *
 * Guardia transversal a TODAS las estrategias de scalping: ante mercados
 * erráticos (spike de noticias, whipsaw violento) ninguno de los tres motores
 * pregunta hoy si lo que ve es una oportunidad o es ruido peligroso. Este
 * filtro responde esa pregunta una sola vez por ciclo.
 *
 * SOLO bloquea entradas nuevas — nunca salidas (ver marketConditions.ts).
 *
 * mode:
 *  - 'SHADOW'  → calcula y loguea el veredicto, pero NO bloquea nada.
 *  - 'ENFORCE' → bloquea generación de señales y apertura de posiciones.
 *
 * ⚠️ Los umbrales de abajo son estimaciones SIN CALIBRAR. Por eso arranca en
 * SHADOW: primero medimos qué habría bloqueado en mercado real, ajustamos, y
 * recién ahí se pasa a ENFORCE (cambio de una línea).
 */
export type MarketConditionsMode = 'SHADOW' | 'ENFORCE';

export const MARKET_CONDITIONS_THRESHOLDS: {
  mode: MarketConditionsMode;
  atrPeriod: number;
  atrBaselineBars: number;
  maxAtrSpikeRatio: number;
  minAtrPctForSpike: number;
  maxAtrPct: number;
  wickLookbackBars: number;
  maxWickDominance: number;
  minCandles: number;
} = {
  mode: 'SHADOW',

  // ATR sobre velas de 5m
  atrPeriod: 14,

  // Ventana para el promedio de ATR contra el que se compara el ATR actual
  atrBaselineBars: 50,

  // Expansión súbita de volatilidad (ATR actual vs su propio promedio).
  // Adimensional → detecta spikes de noticias sin depender de la escala del precio.
  maxAtrSpikeRatio: 2.0,

  // Piso absoluto para que un "spike" cuente como tal.
  // Calibrado con 20.8 días de velas 5m de BTC (ago-2026): sin este piso, el 2.10%
  // de las ventanas bloqueaba, pero buena parte eran falsos positivos — mercado
  // ultra-quieto (ATR 0.03% del precio) que se triplicaba y AÚN así quedaba muy por
  // debajo de la volatilidad normal (mediana 0.085%). Exigir 0.10% absoluto baja el
  // bloqueo por spike a 1.47% y saca justamente esos casos.
  minAtrPctForSpike: 0.001, // 0.10%

  // Techo absoluto de ATR como % del precio. Atrapa volatilidad extrema SOSTENIDA,
  // donde el baseline también está alto y por lo tanto el ratio no se dispararía.
  maxAtrPct: 0.005, // 0.5%

  // Dominancia de mechas sobre cuerpo: precio rechazando ambas direcciones = chop.
  // Es el modo de falla que las dos métricas de ATR no capturan.
  wickLookbackBars: 10,
  maxWickDominance: 0.72,

  // Mínimo de velas para que las métricas sean confiables
  minCandles: 100,
};

/**
 * SWING_1H Gating Filters (hard rejection criteria)
 * 
 * These filters MUST pass before creating/persisting a swing plan.
 * Any candidate failing these gates is rejected without creating a signal.
 */
/**
 * Cuándo un plan SWING vigente se reemplaza por uno nuevo.
 *
 * El umbral anterior era fijo en 0.1% de corrimiento del entry, y con el análisis
 * corriendo cada 2 minutos eso se supera todo el tiempo: sobre 118 planes en
 * producción, 97 (82%) terminaron REPLACED y sólo 13 llegaron a activarse. El
 * plan se pisaba a sí mismo antes de que el precio lo alcanzara.
 *
 * Un 0.1% es razonable para un scalp de 5 minutos; para un plan que debe vivir
 * uno o dos días, es ruido. La tolerancia tiene que escalar con el horizonte.
 */
/**
 * Distancia mínima del stop, como múltiplo del ATR de 4h.
 *
 * El stop de SWING salía del último swing low de 5 MINUTOS, y un swing point es
 * un extremo local: está cerca por definición. Medido sobre 466 momentos, eso
 * daba un riesgo mediano de 0.27% — 0.08 ATR diario — para una operación pensada
 * para durar uno o dos días. El precio lo barría con ruido normal antes de que
 * la tesis tuviera tiempo de resolverse: de 13 planes activados, 5 murieron por
 * tiempo sin tocar ni objetivo ni stop.
 *
 * Subir la temporalidad de los swings no alcanzaba: incluso con swings de 1h el
 * stop quedaba en 0.29 ATR diario. El problema es el método, no la escala.
 *
 * Ahora el stop es el MÁS LEJANO entre el swing estructural y este piso, así que
 * conserva el apoyo en un soporte real cuando ese soporte ya está lo bastante
 * lejos, y garantiza distancia cuando no.
 */
export const SWING_STOP_RULES = {
  /** ATR(4h) ≈ 1.4% del precio → riesgo ~1.4%, unos 0.44 ATR diarios. */
  minStopAtr4hMult: 1.0,
} as const;

export const SWING_REPLACE_RULES = {
  /** Corrimiento mínimo del entry para justificar reemplazar un plan vigente. */
  minEntryShiftPct: 0.8,
  /**
   * O bien el setup nuevo es CLARAMENTE mejor. Sin esto, un plan válido se
   * reemplazaría por otro equivalente sólo porque el precio se movió.
   */
  minScoreImprovement: 8,
} as const;

export const SWING_GATING_FILTERS = {
  // ADX minimum (trend strength gate)
  minAdx: 20, // Require at least some trend (20-25 range)
  
  // Trend alignment requirements
  requireTrend4hEma200: true, // Require price aligned with 4H EMA200 trend
  requireWeeklyRegimeAlignment: false, // Optional: require weekly regime match (can enable for stricter filtering)
  
  // RSI gates by direction
  rsiShortMin: 57, // SHORT only if RSI >= 57 (raised from 52 — requires clearer momentum to short)
  rsiLongMax: 48,  // LONG only if RSI <= 48 (avoid buying overbought)
  
  // Stochastic gates by direction
  stochShortMin: 70, // SHORT only if StochK >= 70 (prefer overbought for shorts)
  stochLongMax: 30,  // LONG only if StochK <= 30 (prefer oversold for longs)
  
  // Entry quality gate
  maxEntryDistancePct: 0.8, // Max 0.8% distance to entry (avoid unrealistic entries)
  
  // Rate limiting
  maxPlansPerSymbolPer24h: 2, // Hard limit: max 2 plans per symbol in 24h

  // Post-close cooldown (minutes) before allowing replacement after a closed position
  postCloseCooldownMinutes: 90,
  
  // Score gate
  minScoreToCreatePlan: 75, // Minimum score required to create and persist plan (raised from 70 for better quality)
} as const;

/**
 * SWING_1H Scoring Weights (granular system)
 * 
 * New scoring system with clear weights and reasons.
 * Total possible: 100 points
 */
export const SWING_SCORING_WEIGHTS = {
  trend4hAlignment: 30,      // +30 if 4H trend aligned with EMA200
  weeklyRegimeAlignment: 20, // +20 if weekly regime aligned with direction
  adxStrength: 20,           // +20 based on ADX level (scaled)
  rsiConfirmation: 15,       // +15 based on RSI extremity
  stochConfirmation: 10,     // +10 based on Stoch extremity
  entryQuality: 5,           // +5 if entry distance is good
} as const;

/**
 * Get strategy-specific thresholds
 */
export function getStrategyThresholds(strategy: 'SWING_1H' | 'SCALP_5M') {
  if (strategy === 'SWING_1H') {
    return SWING_1H_THRESHOLDS;
  }
  return SCALP_5M_THRESHOLDS;
}

/**
 * Get cooldown for a specific state and strategy
 */
export function getCooldownMinutes(
  strategy: 'SWING_1H' | 'SCALP_5M',
  state: string
): number {
  if (strategy === 'SWING_1H') {
    const cooldowns = SWING_1H_THRESHOLDS.cooldownMinutes;
    
    if (state === 'TRIGGERED') return cooldowns.triggered;
    if (state === 'APPROACHING') return cooldowns.approaching;
    if (state === 'EXPIRED' || state === 'INVALIDATED' || state === 'REPLACED') {
      return cooldowns.terminal;
    }
    
    return 60; // Default fallback
  }
  
  // SCALP_5M
  return SCALP_5M_THRESHOLDS.cooldownMinutes.default;
}

/**
 * SWING_1D — recomendación sobre el gráfico diario, para operar a mano.
 *
 * Todos los umbrales están dimensionados a la escala DIARIA. Es una respuesta
 * deliberada al patrón que hizo fracasar a cuatro estrategias de este proyecto:
 * parámetros heredados de otra temporalidad (el stop de RANGE a 0.05% del canal,
 * el de BREAKOUT derivado de un ATR deprimido por su propio squeeze, el de
 * SWING_1H sacado de swings de 5 minutos para un plan de días).
 */
export const SWING_1D_THRESHOLDS = {
  /** Tendencia diaria mínima. Por debajo, la ruptura no tiene con qué sostenerse. */
  minAdx1d: 20,
  /** A partir de acá el score suma el bonus de tendencia fuerte. */
  strongAdx1d: 28,

  /** Ventana de swings, en velas diarias (~2 meses de estructura). */
  swingLookbackDays: 60,

  /** Margen sobre el nivel para considerar rota la estructura. */
  breakoutBufferPct: 0.002,   // 0.2%
  /** No perseguir: si ya se alejó esto del nivel roto, la entrada es mala. */
  maxExtensionPct: 0.02,      // 2%

  /**
   * Piso del stop, en ATR diarios. Un swing point es un extremo local y está
   * cerca por definición; sin piso, el stop de un plan de 9 días quedaría a una
   * fracción del rango de un solo día.
   */
  minStopAtrMult: 1.0,

  /** Riesgo aceptable por operación, sobre el precio de entrada. */
  minRiskPct: 0.015,          // 1.5%
  maxRiskPct: 0.08,           // 8%

  /**
   * Vida del plan: 9 velas diarias. Si en nueve días la tesis no se resolvió,
   * dejó de ser la operación que se evaluó al entrar.
   */
  maxLifeDays: 9,

  /** Informativo: la operación es manual, el bot no aplica apalancamiento. */
  suggestedLeverage: 3,

  minScoreForPaperBot: 70,
  cooldownMinutes: { default: 720 },  // 12h — es un plan diario, no un scalp
  maxWaitingPerKey: 1,
} as const;

/**
 * Símbolos que evalúa SWING_1D.
 *
 * Arranca corto a propósito. Medida sobre 120 días, la correlación de retornos
 * diarios con BTC es: ETH 0.88, XRP 0.87, SOL 0.83, BNB 0.75. Cinco señales
 * LONG simultáneas no serían cinco apuestas sino una apuesta a BTC con cinco
 * veces el tamaño — y con más volatilidad, porque ETH/SOL/XRP se mueven 55-60%
 * anualizado contra el 39% de BTC.
 *
 * Agregar símbolos es agregarlos acá; la decisión de cuántos tolerar en la misma
 * dirección al mismo tiempo es de gestión de riesgo, no de código.
 *
 * BNB agregado el 2026-09-09 sobre evidencia, no sobre intuición. Backtest de 3
 * años por símbolo (GET /api/analysis/backtest?strategy=SWING_1D):
 *
 *   BNB   10 trades  avgR neto +0.580  tramos +0.32 +0.98 +0.48   concluyente
 *   ETH   12 trades  avgR neto +0.494  tramos +0.36 +0.98 +0.32 +0.32  concluyente
 *   BTC   16 trades  avgR neto +0.023  tramos +0.48 -0.84 -0.02 +0.48  NO concluyente
 *   XRP/SOL/LINK/AVAX/ADA: muestra corta o negativo. DOGE y SUI: 0 trades en 3 años.
 *
 * Y es el que menos duplica la apuesta: 0.75 de correlación con BTC contra 0.88
 * de ETH, el más bajo de los cuatro medidos arriba.
 *
 * Lo que NO dice este backtest: que BNB sea mejor que ETH. 10 contra 12 trades
 * no distinguen +0.58 de +0.49. Dice que los dos tienen edge y BTC no.
 *
 * ORO (PAXG) agregado el 2026-09-29, tambien sobre evidencia. Es el primer
 * activo NO cripto del proyecto, y llego despues de que el oro fallara dos
 * veces en intradia (ver DECISIONES.md): con nuestras estrategias de scalp y
 * con una de sesiones disenada para el. En diario funciona, y el mecanismo
 * explica por que fallaba antes:
 *
 *   riesgo del stop     0.65% en intradia  ->  2.88% en diario
 *   peso de la comision 0.15R              ->  0.034R
 *
 * La comision pasa de comerse el 15% del objetivo a comerse el 3%.
 *
 * Backtest sobre PAXG spot, 6 anos (2020-2026), partido en desarrollo y
 * holdout — la unica serie de oro con historia suficiente; el perpetuo de
 * PAXG nace en mar-2025 y el de XAU en dic-2025:
 *
 *   desarrollo  25 trades  68% acierto  avgR neto +0.255  tramos 4/4
 *   holdout     11 trades  73% acierto  avgR neto +0.448  tramos 3/3
 *   juntas      36 trades  avgR +0.314 +-0.132  ->  distinguible de cero
 *
 * Es el UNICO de los cuatro simbolos que pasa esa barra: BTC, ETH y BNB
 * tienen muestras demasiado chicas (15, 9 y 13) para separarse del cero.
 *
 * Y por el criterio de correlacion que usa el parrafo de arriba es el mejor
 * candidato que hemos tenido: correlacion +0.57 con BTC (ETH +0.88, BNB
 * +0.79) y volatilidad anualizada 25% (BTC 41%, ETH 59%). No duplica la
 * apuesta cripto: es la unica senal que puede dispararse cuando todo lo
 * demas esta quieto, que era la idea original detras de agregar SOL.
 *
 * PAXG y no XAU pese a que XAU mueve 20 veces mas volumen: el motor necesita
 * profundidad para que la EMA200 diaria converja, y PAXG tiene 552 velas
 * diarias contra 293. Los dos alcanzan para el tamano que se opera.
 *
 * Lo que NO dice: cuanto rinde. n=36 en seis anos deja el intervalo en +0.05
 * a +0.58, y a ~6-10 operaciones por ano la validacion en vivo es de un ano.
 */
export const SWING_1D_SYMBOLS = ['BTC', 'ETH', 'BNB', 'PAXG'] as const;

/**
 * Símbolos ADICIONALES sobre los que se evalúa SCALP_5M, sólo en paper.
 *
 * BTC no está en esta lista: lo evalúa el cron principal, que es el único
 * camino que alimenta al Real Bot. Acá viven los símbolos que se están
 * midiendo, y su cron es aparte a propósito — el mismo criterio que SWING_1D:
 * no tocar la ruta de 2 minutos de la que depende el dinero real.
 *
 * SOL entra el 2026-09-09 sobre el backtest de 3 años (velas en disco,
 * reproducible), con la compuerta de score del bot y timeout 480:
 *
 *   SOL   3008 trades  avgR neto +0.114  totalR +343.8  CONCLUYENTE
 *         tramos +0.19 +0.10 +0.12 +0.05, todos positivos
 *   ADA   3095 trades  +0.043  no concluyente
 *   LINK  2921 trades  +0.021  no concluyente, último año negativo
 *   BNB   1279 trades  -0.004  no concluyente
 *   BTC    726 trades  +0.001 en desarrollo
 *
 * Es la primera configuración del proyecto que pasa la compuerta de
 * concluyente. Tres advertencias que van con el número:
 *  · se eligió el mejor de 6 símbolos, así que el +0.114 real será menor;
 *  · viene decayendo (+0.19 → +0.05 entre el primer y el último trimestre);
 *  · en los últimos 12 meses BTC (+0.164) le ganó a SOL (+0.047).
 *
 * Por eso entra en PAPER y no en real: la lista de acá no puede llegar al Real
 * Bot ni queriendo, porque el cron que la recorre no es el que lo alimenta.
 *
 * ⚠️ Las CUATRO posiciones de SOL anteriores al 2026-09-11 (paper #136, #137,
 * #139 y #140) NO valen como evidencia y hay que descartarlas al evaluar SOL.
 * Entraron todas con disparo falso: hasta ese día checkAndUpdateWaitingScalp
 * comparaba el entry de cualquier símbolo contra el precio de BTC, así que cada
 * señal de SOL pasaba a TRIGGERED en el ciclo siguiente a nacer, sin que SOL
 * hubiera tocado el nivel. Verificado con la #2283: se marcó TRIGGERED a las
 * 13:30:24 con SOL en 101.05 y entry 101.64; SOL recién tocó 101.64 a las 13:40.
 * Las cuatro terminaron en stop (-8.15 USD, 0% de acierto), y ese 0% no mide la
 * estrategia en SOL: mide entradas en niveles que SOL no alcanzó.
 *
 * No se filtran de las estadísticas por código, mismo criterio que con los 13
 * trades de SWING_1H que corrieron con el timeout equivocado: un filtro
 * silencioso esconde que los trades ocurrieron. La muestra de SOL empieza de
 * cero desde el 2026-09-11.
 */
/**
 * Vacío desde el 2026-09-28: SOL pasó de SCALP_5M a SCALP_15M.
 *
 * La idea original era que SOL generara operaciones cuando BTC estuviera
 * quieto. El motor nunca dependió de BTC —lee las velas de 5m, 4H y 1W del
 * propio símbolo—, pero la lógica de 5 minutos no produce en SOL edge
 * suficiente para pagar su propia entrada:
 *
 *   backtest holdout, avgR neto   entrando al plan   con su deslizamiento real
 *   SCALP_5M  en SOL                   +0.047 (2/4)        -0.032 (1/4 tramos)
 *   SCALP_15M en SOL                   +0.099 (4/4)        +0.074 (4/4 tramos)
 *
 * SOL entra +0.48R tarde de mediana (BTC, +0.09R): sus posiciones casi
 * siempre las promueve el cron, y la validación 3.7 le pone un piso de 0.25R
 * al deslizamiento. En 15m el stop es casi el doble de ancho, así que el
 * mismo desvío en dólares pesa la mitad en R — y lo mismo la comisión.
 *
 * En vivo coincidía: 17 trades, 65% de acierto y -4.91 USD. Acertar dos de
 * cada tres veces y perder plata es la firma de ganar poco y perder mucho.
 *
 * La lista se deja vacía en vez de borrar el cron: volver a agregar un
 * símbolo es una línea, y tocar `scheduler.ts` es riesgoso (su array de
 * `delays` está alineado por posición).
 */
export const SCALP_5M_PAPER_SYMBOLS = [] as const as readonly string[];

/**
 * Grids que se muestran en el digest y en `info`, y en qué temporalidades.
 *
 * Decidido con Felipe el 2026-09-28, con medición:
 *
 * | | oscilaciones/día | vida del rango | osc. por re-centrado |
 * |---|---|---|---|
 * | BTC 1H (3.6% de ancho) | 41.0 | 13.1 h | 22.4 |
 * | ORO 4H (5.4% de ancho) | 13.4 | 96.3 h | **53.8** |
 *
 * El 1H de BTC sale: llena mucho pero el precio se le escapa cada 13 horas, y
 * cada re-centrado realiza la pérdida direccional de haber quedado en el
 * borde. Con ~55 re-centrados al mes eso se come el ingreso, que es
 * exactamente lo que Felipe venía observando.
 *
 * El oro entra en 4H: cobra menos por día (oscila 3 veces menos que BTC) pero
 * lo cobra durante cuatro días seguidos antes de pedir una intervención.
 *
 * Lo que NO se pudo medir: cuánto cuesta cada re-centrado. Depende del
 * apalancamiento y de dónde estaba el precio al salir del rango.
 */
/**
 * Grid alternativo NEUTRAL sin stop (decisión de Felipe, 2026-12-03).
 *
 * Ajuste del mismo día, con los números a la vista: el rango va CENTRADO en el precio
 * (mismo ancho que el de la temporalidad) y el apalancamiento es por activo, BTC 2x
 * y oro 3x. Con el rango del motor, BTC estaba en el cuarto de abajo (54k en
 * 49k–70k): el 76% de los niveles eran ventas y a 3x liquidaba si subía a ~89k.
 * Centrado, el grid queda mitad compras y mitad ventas; a 2x no liquida hacia abajo
 * y hacia arriba haría falta que BTC más que se duplique. El oro, mucho menos
 * volátil, a 3x.
 *
 * Una sola regla y un solo modo, para probar el grid sin cambiar de modo a cada
 * rato: siempre NEUTRAL, sólo se mueven el mínimo y el máximo. Sin stop: centrado, un
 * grid neutral lleno de un lado opera la mitad de lo apalancado (ver
 * liquidacionGridNeutral). La regla de salida es de ganancia: cuando BingX
 * marca +5%, cerrar y crear uno nuevo con el rango de ese momento. El bot no ve el
 * grid de BingX: lo lee Felipe; el bot sólo muestra el rango y la regla.
 *
 * Va EN PARALELO a las recomendaciones de siempre, no las reemplaza. Contexto: el
 * 9-oct se descartó el NEUTRAL permanente porque en BingX no admite rango dinámico:
 * el rango se mueve a mano (con el rango del motor, cada ~11.5 días; DECISIONES.md).
 * Acá se acepta a sabiendas a cambio de no cambiar el modo. Y como la ganancia del
 * grid no se reinvierte sola, recrearlo es también la forma de capitalizarla.
 *
 * Cada grid usa el ANCHO de su temporalidad principal (la primera de GRIDS_OPERADOS),
 * centrado en el precio: BTC el del 1D, oro el del 4H.
 */
export const GRID_NEUTRAL = {
  apalancamiento: { BTCUSDT: 2, XAUUSDT: 3 } as Readonly<Record<string, number>>,
  apalancamientoPorOmision: 2,
  cerrarConGananciaPct: 0.05,
} as const;

export const GRIDS_OPERADOS: ReadonlyArray<{
  symbol: string;
  etiqueta: string;
  /** Temporalidades a mostrar, en orden. '1d' es el mandante del motor. */
  timeframes: ReadonlyArray<'1d' | '4h' | '1h'>;
}> = [
  { symbol: 'BTCUSDT', etiqueta: 'BTC', timeframes: ['1d', '4h'] },
  { symbol: 'XAUUSDT', etiqueta: 'ORO', timeframes: ['4h'] },
];
