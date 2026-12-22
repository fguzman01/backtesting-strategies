/**
 * Arma y corre un backtest para una estrategia sobre un rango histórico.
 *
 * Acá vive el pegamento —traer velas, construir las ventanas, elegir el
 * evaluador— para que el endpoint quede fino y la lógica sea reutilizable
 * desde cualquier otro lado sin arrastrar HTTP.
 */

import type { Candle, Regime, Timeframe } from '@/lib/types/trading';
import { tp1MultRDe } from '@/config/strategies';
import { fetchKlineRange, type Kline } from '@/lib/analysis/klineRange';
import { existeEnDisco, leerRango } from './klineStore';
import { evaluateSwing1d } from '@/lib/strategy/swing1dEngine';
import { evaluateSwing } from '@/lib/strategy/engine';
import { evaluateScalp5mPullback } from '@/lib/strategy/scalp5mPullbackEngine';
import { evaluateScalp5mBreakout } from '@/lib/strategy/scalp5mBreakoutEngine';
import { evaluateScalp5m } from '@/lib/strategy/scalp5mEngine';
import { evaluateScalp5mRange } from '@/lib/strategy/scalp5mRangeEngine';
import { adx } from '@/lib/indicators/adx';
import {
  SCALP_5M_THRESHOLDS,
  SCALP_5M_PULLBACK_THRESHOLDS,
  SCALP_5M_RANGE_THRESHOLDS,
  SCALP_5M_BREAKOUT_THRESHOLDS,
  SCALP_15M_THRESHOLDS,
  SCALP_30M_THRESHOLDS,
  SCALP_1H_THRESHOLDS,
  SWING_1D_THRESHOLDS,
  SWING_GATING_FILTERS,
} from '@/config/strategyThresholds';
import { ema } from '@/lib/indicators/math';
import { detectRegimeWeekly } from '@/lib/strategy/rules';
import { logWithTime } from '@/lib/utils/logger';
import { replay, velasHasta, type ResultadoDeReplay } from './replay';
import { construirIndice, ventanaEnMomento, momentosDeMuestreo, MS_1M } from './intrabar';
import { construirInforme, type Informe } from './metrics';
import type { ConfigDeSalida } from './types';

const aCandle = (k: Kline): Candle => ({
  time: k.t, open: k.o, high: k.h, low: k.l, close: k.c, volume: k.v,
});

/**
 * SCALP_15M es el MISMO motor que SCALP_5M sobre velas de 15 min (así corre en
 * vivo: scalp-15m/route.ts llama evaluateScalp5m(..., '15m')). Está aparte para
 * que el informe salga con su nombre y sus umbrales, y para que la revisión
 * de las estrategias lentas tenga contra qué calibrar (ver PERFIL_REVISION).
 */
export type EstrategiaSoportada =
  | 'SWING_1D'
  | 'SCALP_5M_PULLBACK'
  | 'SCALP_5M'
  | 'SCALP_15M'
  /**
   * Reversión a la media: opera cuando NO hay tendencia (ADX 4h bajo),
   * comprando el piso y vendiendo el techo de un canal Donchian. Es la
   * condición OPUESTA a las otras tres, y por eso entró acá: las de
   * tendencia no encuentran señal en oro (bruto +0.08R contra +0.32R en
   * BTC), y la hipótesis a medir es si la reversión sí.
   *
   * Está `retired` en el registro, así que esto no la reactiva en
   * producción — sólo la hace medible.
   */
  | 'SCALP_5M_RANGE'
  | 'SCALP_5M_BREAKOUT'
  /** El mismo motor de tendencia que SCALP_5M/SCALP_15M, sobre velas de 30m. */
  | 'SCALP_30M'
  /**
   * El mismo motor de tendencia sobre velas de 1 hora. NO es SWING_1H, que corre
   * otro motor sobre la misma temporalidad — ver el comentario de SCALP_1H en
   * config/strategies.ts.
   */
  | 'SCALP_1H'
  /**
   * El MISMO motor que SWING_1D, una temporalidad más abajo: decide sobre
   * velas de 4h con el contexto de las diarias, en vez de diarias con el
   * contexto semanal. No existe en producción — está acá para responder si hay
   * un punto medio entre el intradía (que falla en oro) y el diario (que
   * funciona).
   */
  | 'SWING_4H'
  /**
   * La estrategia que corre en produccion desde el principio y que nunca se
   * habia podido simular: su motor pedia sus propias velas por dentro. Sus
   * parametros (ADX>=20, RSI<=48 en LONG, score>=75, stop por ATR de 4h) se
   * eligieron a mano y jamas tuvieron una corrida que los respaldara.
   */
  | 'SWING_1H'
  /**
   * El MISMO motor de SWING_1H un horizonte mas arriba. Es la pregunta que
   * origino todo esto: si las estrategias de menos riesgo rinden mejor, una
   * version mas lenta del swing deberia rendir mas que la de 1h.
   *
   * No se confunde con SWING_4H, que es el motor de SWING_1D bajado una
   * temporalidad. Son dos motores distintos sobre la misma temporalidad, y los
   * dos nombres existen a proposito para poder compararlos.
   */
  | 'SWING_1H_EN_4H';

export interface ParametrosDeBacktest {
  strategy: EstrategiaSoportada;
  symbol: string;
  desde: number;
  hasta: number;
  outcome: ConfigDeSalida;
  /**
   * Valores de `timeoutMin` a comparar en una sola pasada.
   *
   * Existe por el rate limit: un año de velas de 5m son ~110 requests, y
   * repetir la corrida por cada valor del barrido serían ~770 contra Binance.
   * Las velas se traen UNA vez y sólo se repite el replay, que es cómputo local.
   */
  timeouts?: number[];
  /**
   * Score mínimo para abrir. Por defecto, el de la estrategia. Ponerlo en 0
   * mide la población COMPLETA de señales, que no es lo que opera el bot.
   */
  minScore?: number;
  /** Ver el comentario en la ruta: sólo para el control de fidelidad. */
  /**
   * De dónde salen las velas. 'auto' (default) usa disco si la serie está
   * bajada y cae a la API si no. 'disco' falla si no está, que es lo que se
   * quiere cuando el resultado tiene que ser reproducible.
   */
  fuente?: 'auto' | 'disco' | 'api';
  /**
   * Temporalidad de las velas de decisión. Default '5m', que es lo que corre
   * en producción.
   *
   * La motivación es aritmética: feeR = comisión x 2 / riesgo%, y el riesgo de
   * un stop basado en swings crece con la raíz del tiempo. Medido sobre BTC, la
   * mediana pasa de 0.28% en 5m a 0.50% en 15m, o sea que la comisión pesa un
   * 44% menos. Si el edge BRUTO se mantiene al cambiar de escala —que es justo
   * lo que esto viene a medir y no a suponer— el neto mejora solo.
   */
  timeframe?: string;
  permitirSolapadas?: boolean;
  /** Señales en espera como el bot (refresco, reemplazo, sin bloquear el token). Ver replayConEspera. */
  esperaComoElBot?: boolean;
  /**
   * Modelar los cooldowns del paper bot tras cerrar. **Default true**: es lo que el
   * bot hace, asi que simular sin ellos mide otra cosa. Se apaga para medir cuanto
   * cuestan.
   */
  cooldownPorMotivo?: boolean;
  /**
   * Minutos entre evaluaciones. Con este valor puesto se activa el muestreo
   * intra-vela: se reconstruye la vela de 5m en formación desde datos de 1m,
   * como la ve el motor en vivo. Sin él se evalúa sólo en cierres de vela, que
   * pierde ~29% de los setups (ver intrabar.ts).
   */
  granularidadMin?: number;
  /** Ver VarianteGate4h. Default 'normal' = producción. */
  gate4h?: VarianteGate4h;
}

export interface SalidaDeBacktest {
  /**
   * Series que Binance cortó por el techo de requests. Si esto no viene vacío,
   * la ventana REAL es más corta que la pedida y `ventana` es la que manda.
   * Antes se descartaba el flag y una corrida de 365 días podía cubrir 138 sin
   * avisar — el mismo modo de falla silencioso que ya apareció dos veces en
   * este módulo.
   */
  seriesTruncadas: string[];
  /** Qué fuente alimentó cada serie: 'disco' (reproducible) o 'api'. */
  fuentes: Record<string, 'disco' | 'api'>;
  strategy: string;
  symbol: string;
  ventana: { desde: string | null; hasta: string | null };
  velasUsadas: Record<string, number>;
  requests: number;
  embudo: ResultadoDeReplay['motivos'];
  evaluaciones: number;
  salteadasPorPosicionAbierta: number;
  informe: Informe;
  lectura: string;
  /**
   * Un resultado por cada timeout pedido, todos sobre las MISMAS velas. Sólo se
   * puebla si se pidió el barrido.
   */
  barridoDeTimeout?: Array<{
    timeoutMin: number;
    trades: number;
    avgR: number;
    avgRNeto: number;
    winRatePct: number;
    totalRNeto: number;
    pctTimeout: number;
    tramos: number[];
    concluyente: boolean;
    porQueNoConcluyente: string[];
  }>;
  /**
   * Las entradas individuales, no sólo el agregado. Existen para poder cruzar
   * el backtest contra los trades que el bot registró de verdad: sin la lista,
   * un backtest sólo se puede comparar consigo mismo.
   */
  trades: Array<{
    abiertoEn: string;
    direction: string;
    score: number;
    entryPrice: number;
    stopPrice: number;
    motivo: string;
    rNeto: number;
    ambiguo: boolean;
    /** Cuándo cerró. Para simular una cartera hay que saber cuánto tiempo estuvo abierta. */
    cerradoEn: string | null;
    /** Excursión máxima a favor y en contra, y distancia al TP1, en R del llenado. */
    mfeR: number;
    maeR: number;
    tp1R: number | null;
    puerta: 1 | 2 | null;
    deslizamientoR: number | null;
  }>;
}

/**
 * Cuánta historia previa hay que traer ANTES del inicio de la ventana para que
 * los indicadores estén calientes en la primera vela evaluada. Es exactamente
 * lo que el motor pide en vivo: si acá se trajera más, el backtest mediría una
 * EMA200 distinta a la de producción (ver el comentario de `replay.ts`).
 */
/** Milisegundos por vela, para detectar series que terminan antes de lo pedido. */
const MS_POR_INTERVALO: Record<string, number> = {
  '1m': 60_000,
  '5m': 5 * 60_000,
  '15m': 15 * 60_000,
  '30m': 30 * 60_000,
  '1h': 3_600_000,
  '4h': 4 * 3_600_000,
  '1d': 86_400_000,
  '1w': 7 * 86_400_000,
};

const VENTANA: Record<EstrategiaSoportada, { principal: number; velas: string }> = {
  SWING_1D: { principal: 260, velas: '1d' },
  SCALP_5M_PULLBACK: { principal: 300, velas: '5m' },
  SCALP_5M: { principal: 300, velas: '5m' },
  SCALP_15M: { principal: 300, velas: '15m' },
  SCALP_30M: { principal: 300, velas: '30m' },
  SCALP_1H: { principal: 300, velas: '1h' },
  SCALP_5M_RANGE: { principal: 300, velas: '5m' },
  SCALP_5M_BREAKOUT: { principal: 300, velas: '5m' },
  SWING_4H: { principal: 260, velas: '4h' },
  SWING_1H: { principal: 300, velas: '1h' },
  SWING_1H_EN_4H: { principal: 300, velas: '4h' },
};

/**
 * Las cinco series que come el motor de SWING_1H, por rol y no por temporalidad.
 *
 * `SWING_1H` es exactamente lo que corre en produccion. `SWING_1H_EN_4H` es la
 * misma estrategia un horizonte arriba: el setup pasa a decidirse en 4h y la
 * tendencia en diarias.
 *
 * El regimen NO sube a mensual aunque la escala lo pediria: Binance tiene velas de
 * 1M, pero dos anos de historia son 24 puntos y la EMA200 del regimen nunca se
 * formaria. Queda semanal, y eso significa que la variante tiene el regimen un poco
 * mas reactivo de lo que le corresponderia. Es una diferencia conocida, no un
 * descuido.
 */
const SERIES_SWING1H: Record<'SWING_1H' | 'SWING_1H_EN_4H', {
  entrada: string; setupGrueso: string; setupFino: string; tendencia: string; regimen: string;
}> = {
  SWING_1H:       { entrada: '5m',  setupGrueso: '30m', setupFino: '1h', tendencia: '4h', regimen: '1w' },
  SWING_1H_EN_4H: { entrada: '15m', setupGrueso: '1h',  setupFino: '4h', tendencia: '1d', regimen: '1w' },
};

/**
 * Score mínimo por estrategia, el mismo que aplica el bot antes de abrir.
 * Modelarlo NO es opcional: sin él el backtest mide una población distinta de
 * la que opera el bot, y el signo del resultado puede cambiar.
 */
export const MIN_SCORE: Record<EstrategiaSoportada, number> = {
  SWING_1D: SWING_1D_THRESHOLDS.minScoreForPaperBot,
  SCALP_5M: SCALP_5M_THRESHOLDS.minScoreForPaperBot,
  SCALP_5M_PULLBACK: SCALP_5M_PULLBACK_THRESHOLDS.minScoreForPaperBot,
  SCALP_15M: SCALP_15M_THRESHOLDS.minScoreForPaperBot,
  SCALP_30M: SCALP_30M_THRESHOLDS.minScoreForPaperBot,
  SCALP_1H: SCALP_1H_THRESHOLDS.minScoreForPaperBot,
  // RANGE puntúa en otra escala (40-85, base 55): con el 70 de los scalps
  // de tendencia se descartaría casi todo lo que emite.
  SCALP_5M_RANGE: SCALP_5M_RANGE_THRESHOLDS.minScoreForPaperBot,
  // BREAKOUT puntúa en la misma escala que RANGE (40-85, base 55), pero su
  // umbral SÍ es 70 y no es decorativo: con base 55 + los dos bonus posibles
  // (5 o 10 por compresión, 8 o 15 por volumen) el peor combo da 68 y queda
  // fuera. Modelar el gate descarta las rupturas más flojas, como en vivo.
  SCALP_5M_BREAKOUT: SCALP_5M_BREAKOUT_THRESHOLDS.minScoreForPaperBot,
  SWING_4H: SWING_1D_THRESHOLDS.minScoreForPaperBot,
  // Cero A PROPOSITO, y es la unica de la tabla. El gate de score de SWING_1H
  // (`minScoreToCreatePlan: 75`) vive DENTRO de validateSwingCandidate, que el
  // motor llama antes de emitir: una senal que sale del motor ya lo paso.
  // Repetirlo aca lo aplicaria dos veces sobre la misma escala y descartaria
  // planes que en vivo si se crean.
  SWING_1H: 0,
  SWING_1H_EN_4H: 0,
};

/** Las dos estrategias que deciden sobre velas de 5m comparten todo el andamiaje. */
const ES_5M = (e: EstrategiaSoportada) =>
  e === 'SCALP_5M' ||
  e === 'SCALP_5M_PULLBACK' ||
  e === 'SCALP_15M' ||
  e === 'SCALP_30M' ||
  e === 'SCALP_1H' ||
  e === 'SCALP_5M_RANGE' ||
  e === 'SCALP_5M_BREAKOUT';
/** Las que usan el motor de tendencia (evaluateScalp5m), en 5m o en 15m. */
/**
 * Régimen semanal calculado COMO EL BOT (detectRegimeWeekly en rules.ts): precio
 * contra EMA20 y EMA50 semanales, con NEUTRAL cuando no están alineadas, y con la
 * semana EN FORMACIÓN —cuyo cierre es el precio del momento—, que es lo que el
 * cron ve al pedir las velas de 1w.
 *
 * Hasta el 2026-10-18 el backtest usaba otra regla (precio contra EMA200 semanal,
 * sólo BULL/BEAR, sobre la última semana cerrada). El régimen vale ±8 puntos: la
 * semana del 12-oct el bot veía NEUTRAL y el backtest BULL, y las mismas señales
 * (mismo stop al centavo) salían 85 en vivo y 67 en el backtest, que las
 * descartaba por debajo de 70. Ver DECISIONES.md.
 *
 * La EMA de la semana en formación se obtiene sin recalcular la serie:
 * EMA = k·precio + (1−k)·EMA(última cerrada).
 */
export function regimenSemanalComoElBot(w1: Candle[]): (kCerrada: number, precio: number) => Regime {
  const cierres = w1.map(c => c.close);
  const e20 = ema(cierres, 20);
  const e50 = ema(cierres, 50);
  const k20 = 2 / 21, k50 = 2 / 51;
  return (k, precio) => {
    const a = e20[k], b = e50[k];
    if (a === undefined || b === undefined || isNaN(a) || isNaN(b)) return 'NEUTRAL';
    const snap = { EMA20: k20 * precio + (1 - k20) * a, EMA50: k50 * precio + (1 - k50) * b };
    return detectRegimeWeekly(snap as Parameters<typeof detectRegimeWeekly>[0], precio);
  };
}

const MS_4H = 4 * 3_600_000;

/**
 * ADX14 y EMA del gate de 4H con la vela EN FORMACIÓN, como los ve el bot
 * (2026-10-18). Hasta entonces el modo intrabar usaba la última vela de 4H
 * CERRADA: hasta casi 4 horas de atraso en el gate (precio vs EMA200, ADX ≥ 15)
 * y en el bonus de +10 por ADX ≥ 25.
 *
 * Sin recalcular la serie en cada muestreo: se guarda el estado de Wilder de las
 * velas cerradas (mismo cálculo que indicators/adx.ts) y se le aplica un paso más
 * con la vela que se está formando. Igual con la EMA.
 */
export function contexto4hComoElBot(h4: Candle[], periodoEma: number, periodo = 14) {
  const n = h4.length;
  const sTR = new Array<number>(n).fill(NaN), sP = new Array<number>(n).fill(NaN), sM = new Array<number>(n).fill(NaN);
  const adxV = new Array<number>(n).fill(NaN);
  const paso = (prev: Candle, v: { high: number; low: number; close: number }) => {
    const tr = Math.max(v.high - v.low, Math.abs(v.high - prev.close), Math.abs(v.low - prev.close));
    const up = v.high - prev.high, down = prev.low - v.low;
    return { tr, pdm: up > down && up > 0 ? up : 0, mdm: down > up && down > 0 ? down : 0 };
  };
  const dxDe = (tr: number, p: number, m: number) => {
    if (tr === 0) return 0;
    const pdi = 100 * p / tr, mdi = 100 * m / tr;
    return pdi + mdi === 0 ? 0 : 100 * Math.abs(pdi - mdi) / (pdi + mdi);
  };
  if (n > periodo) {
    let a = 0, b = 0, c = 0;
    for (let i = 1; i <= periodo; i++) { const x = paso(h4[i - 1]!, h4[i]!); a += x.tr; b += x.pdm; c += x.mdm; }
    sTR[periodo] = a; sP[periodo] = b; sM[periodo] = c;
    for (let i = periodo + 1; i < n; i++) {
      const x = paso(h4[i - 1]!, h4[i]!);
      sTR[i] = sTR[i - 1]! - sTR[i - 1]! / periodo + x.tr;
      sP[i] = sP[i - 1]! - sP[i - 1]! / periodo + x.pdm;
      sM[i] = sM[i - 1]! - sM[i - 1]! / periodo + x.mdm;
    }
    const inicio = 2 * periodo - 1;
    if (n > inicio) {
      let suma = 0;
      for (let i = periodo; i < inicio; i++) suma += dxDe(sTR[i]!, sP[i]!, sM[i]!);
      adxV[inicio] = suma / periodo;
      for (let i = inicio + 1; i < n; i++) adxV[i] = (adxV[i - 1]! * (periodo - 1) + dxDe(sTR[i]!, sP[i]!, sM[i]!)) / periodo;
    }
  }
  const emaV = ema(h4.map(c => c.close), periodoEma);
  const kE = 2 / (periodoEma + 1);
  return (k: number, formando: { high: number; low: number; close: number }) => {
    const prev = h4[k];
    if (!prev || isNaN(adxV[k] ?? NaN) || isNaN(emaV[k] ?? NaN)) return { adx: NaN, ema: NaN };
    const x = paso(prev, formando);
    const tr = sTR[k]! - sTR[k]! / periodo + x.tr;
    const pp = sP[k]! - sP[k]! / periodo + x.pdm;
    const mm = sM[k]! - sM[k]! / periodo + x.mdm;
    return {
      adx: (adxV[k]! * (periodo - 1) + dxDe(tr, pp, mm)) / periodo,
      ema: kE * formando.close + (1 - kE) * emaV[k]!,
    };
  };
}

const ES_TENDENCIA = (e: EstrategiaSoportada) =>
  e === 'SCALP_5M' || e === 'SCALP_15M' || e === 'SCALP_30M' || e === 'SCALP_1H';

/**
 * SCALP_5M necesita longOk/shortOk/strength además de lo que pide PULLBACK.
 * Se derivan del mismo contexto de 4H, con el umbral de ADX 15 que usa su motor
 * (`trend4h.longOk && adx4h >= 15`, documentado en scalp5mEngine.ts).
 */
/**
 * Variantes del gate de tendencia 4h, SÓLO para el backtest. Producción no lee
 * esto: el motor en vivo recibe el trend real.
 *
 * - normal:   lo que corre en producción (precio del lado correcto de la EMA200
 *             y ADX >= 15).
 * - sinAdx:   sin mínimo de ADX. Opera con tendencia débil, pero sigue
 *             exigiendo el lado de la EMA200.
 * - sinLado:  sin exigir lado de la EMA200: puede ir LONG y SHORT en cualquier
 *             régimen. Sigue exigiendo ADX >= 15.
 * - sinGate:  las dos cosas.
 * - ema100 / ema50: el MISMO gate, pero midiendo el lado con una media más
 *             rápida. No relaja nada: sigue exigiendo el lado correcto y el ADX.
 *
 * Las tres primeras nacieron para RELAJAR el gate y la respuesta ya está (2026-09-17:
 * `sinLado` empeora el holdout de +0.081 a −0.000). Las dos últimas atacan otra
 * cosa, que apareció el 2026-10-08: la EMA200 de 4h son **200 velas de 4h, o sea 33
 * días**, y con eso se decide la dirección de estrategias de 15 o 30 minutos.
 *
 * El caso que lo motivó: entre el 5 y el 8 de octubre BTC cayó de 86.2k a 82.5k
 * (−4.3%) y el precio estuvo SIEMPRE por encima de su EMA200 de 4h, que apenas se
 * movió de 80.970 a 81.625. El motor sólo autorizó LONG en toda la caída, y SWING_1H
 * encadenó cinco stops seguidos, todos LONG. Una media de 33 días no distingue una
 * corrección de cuatro días de un cambio de tendencia.
 *
 * Existe para medir la idea de Felipe del 2026-09-17: que SCALP_15M, con stops
 * más amplios, podría sobrevivir en régimen NEUTRAL donde el 5m no. Del embudo
 * de 15m a un año, el gate 4h rechaza el 14% de las evaluaciones; el resto se
 * cae en las EMAs de 15m (59%), que esta perilla no toca.
 */
export type VarianteGate4h = 'normal' | 'sinAdx' | 'sinLado' | 'sinGate' | 'ema100' | 'ema50';

/** Qué media usa cada variante para decidir el lado. `null` = la de producción (200). */
export function periodoEmaDelGate(v: VarianteGate4h): number | null {
  return v === 'ema100' ? 100 : v === 'ema50' ? 50 : null;
}

function trendParaScalp(adx4h: number, precio4h: number, ema200: number, variante: VarianteGate4h = 'normal') {
  const sinAdx = variante === 'sinAdx' || variante === 'sinGate';
  const sinLado = variante === 'sinLado' || variante === 'sinGate';

  // El motor chequea `adx4h >= 15` por su cuenta, así que sin mínimo de ADX
  // hay que garantizarle 15 como piso. Se conserva el valor real cuando ya lo
  // supera, para no regalar el bonus de score de ADX >= 25.
  const adxEfectivo = sinAdx ? Math.max(adx4h, 15) : adx4h;
  const arriba = sinLado ? true : precio4h > ema200;
  const abajo = sinLado ? true : precio4h < ema200;

  return {
    longOk: arriba && adxEfectivo >= 15,
    shortOk: abajo && adxEfectivo >= 15,
    strength: adx4h >= 25 ? 'STRONG' : adx4h >= 20 ? 'MODERATE' : 'WEAK',
    adx4h: adxEfectivo,
    priceAboveEma200: arriba,
    priceBelowEma200: abajo,
  };
}

export async function correrBacktest(p: ParametrosDeBacktest): Promise<SalidaDeBacktest> {
  const cfgVentana = VENTANA[p.strategy];
  let requests = 0;
  const velasUsadas: Record<string, number> = {};
  const truncadas: string[] = [];
  const fuentes: Record<string, 'disco' | 'api'> = {};

  const traer = async (interval: string, desde: number, hasta: number, maxCalls?: number): Promise<Candle[]> => {
    // Disco primero cuando la serie está bajada. No es sólo velocidad: leer de
    // un archivo inmutable hace la corrida REPRODUCIBLE, y un barrido de veinte
    // variantes deja de ser veinte mil requests contra Binance por la misma
    // data. Qué fuente se usó para cada serie viaja en la respuesta: una
    // corrida que mezcla disco y API sin decirlo es una corrida que no se puede
    // volver a reproducir.
    const hayEnDisco = existeEnDisco(p.symbol, interval);
    if (p.fuente !== 'api' && hayEnDisco) {
      const { velas, truncado } = leerRango(p.symbol, interval, desde, hasta);
      if (truncado) truncadas.push(`${interval} (el archivo empieza después de la fecha pedida)`);

      // Y el caso simétrico, que es el que de verdad hace daño: el archivo TERMINA
      // antes de la fecha pedida.
      //
      // `leerRango` sólo marca `truncado` cuando empieza tarde. Cuando termina
      // temprano no avisaba nada, y las consecuencias son peores porque no se ven:
      // una serie de decisión que se corta da n=0 y parece un bug del motor (pasó
      // el 30-sep con PULLBACK), y una serie de CONTEXTO que se corta es peor
      // todavía, porque el backtest sigue andando y evalúa las últimas semanas con
      // el ADX y la EMA200 congelados en la última vela que había. Eso pasó el mismo
      // día: ADA, ETH, LINK, SOL y BNB tenían el 4h al 9-sep y el 1w al 31-ago
      // mientras se corría un holdout hasta el 30-sep. Los veredictos no cambiaron al
      // corregirlo, pero eso fue suerte, no diseño.
      //
      // El margen es de dos velas del propio intervalo: la última siempre puede estar
      // en formación y la anterior recién cerrada, así que exigir que llegue justo al
      // `hasta` daría un falso aviso en cada corrida que termina hoy.
      const ultima = velas.length > 0 ? velas[velas.length - 1]!.time : null;
      if (ultima !== null) {
        const paso = MS_POR_INTERVALO[interval];
        if (paso && hasta - ultima > 2 * paso) {
          const dias = (hasta - ultima) / 86_400_000;
          truncadas.push(
            `${interval} (el archivo TERMINA ${dias.toFixed(1)} días antes de la fecha pedida — ` +
            `bajar más con: node scripts/download-klines.mjs ${p.symbol} ${interval} <dias>)`
          );
        }
      }
      velasUsadas[interval] = velas.length;
      fuentes[interval] = 'disco';
      return velas;
    }
    if (p.fuente === 'disco') {
      throw new Error(
        `Se pidió fuente=disco pero no hay velas de ${p.symbol} ${interval}. ` +
        `Bajalas con: node scripts/download-klines.mjs ${p.symbol} ${interval} <dias>`
      );
    }

    const r = await fetchKlineRange({ symbol: p.symbol, interval, from: desde, to: hasta, maxCalls });
    requests += r.calls;
    if (r.truncated) truncadas.push(interval);
    const c = r.candles.map(aCandle);
    velasUsadas[interval] = c.length;
    fuentes[interval] = 'api';
    return c;
  };

  if (p.strategy === 'SWING_1D' || p.strategy === 'SWING_4H') {
    const MS_DIA = 86_400_000;
    // Las dos estrategias usan el MISMO motor (evaluateSwing1d), corrido una
    // temporalidad más abajo en el caso de SWING_4H: lo que el motor llama
    // 'diario' son velas de 4h y lo que llama 'semanal' son diarias. El motor
    // no sabe de temporalidades, sólo de dos series anidadas.
    const es4h = p.strategy === 'SWING_4H';
    const tfDecision = es4h ? '4h' : '1d';
    const tfContexto = es4h ? '1d' : '1w';
    const msDecision = es4h ? 4 * 3_600_000 : MS_DIA;
    const msContexto = es4h ? MS_DIA : 7 * MS_DIA;

    // Se trae la ventana pedida MÁS el calentamiento de indicadores hacia atrás.
    const diario = await traer(tfDecision, p.desde - 300 * msDecision, p.hasta, es4h ? 60 : undefined);
    const semanal = await traer(tfContexto, p.desde - 300 * msContexto, p.hasta);
    // La resolución de TP/SL sobre las velas de decisión sería grosera, así que
    // se resuelve una temporalidad más abajo: más granularidad para decidir qué
    // se tocó antes.
    const salida = es4h
      ? await traer('1h', p.desde, p.hasta + 30 * MS_DIA, 200)
      : await traer('4h', p.desde, p.hasta + 30 * MS_DIA);

    const primerIndice = Math.max(60, diario.findIndex(c => c.time >= p.desde));
    const res = replay({
      decision: diario,
      salida,
      desdeIndice: primerIndice,
      evaluar: (i) => {
        const d = velasHasta(diario, i, cfgVentana.principal);
        const velaActual = diario[i];
        if (!velaActual) return { signal: null, reason: 'vela_ausente' };
        // El semanal se corta en el mismo instante: pasarle semanas futuras
        // sería lookahead por la puerta de atrás.
        //
        // Y la semana EN CURSO entra con el cierre del día que se evalúa, no con su
        // cierre final (2026-10-20). Antes `c.time <= velaActual.time` incluía la
        // semana abierta tal como TERMINÓ: el lunes ya "sabía" el cierre del domingo.
        // El motor usa sólo los cierres semanales (EMA del régimen), así que basta
        // con el cierre; el bot en vivo ve exactamente eso, la vela semanal en
        // formación con el precio del momento.
        const w = semanal.filter(c => c.time <= velaActual.time).slice(-220);
        const enCurso = w[w.length - 1];
        if (enCurso && enCurso.time + msContexto > velaActual.time + msDecision) {
          w[w.length - 1] = { ...enCurso, close: velaActual.close };
        }
        return evaluateSwing1d(p.symbol, d, w, new Date(velaActual.time));
      },
      outcome: p.outcome,
      minScore: p.minScore ?? MIN_SCORE[p.strategy],
    bonoAlDisparo: ES_TENDENCIA(p.strategy) ? 10 : undefined,
    esperaComoElBot: p.esperaComoElBot && ES_TENDENCIA(p.strategy),
      unaPosicionALaVez: !p.permitirSolapadas,
      cooldownPorMotivo: p.cooldownPorMotivo ?? true,
    });
    return armarSalida(p, res, requests, velasUsadas, truncadas, fuentes);
  }

  // -- El motor de SWING_1H, el unico que hasta hoy no se podia rebobinar --
  //
  // Mira CINCO series a la vez y no dos, asi que no entra en el andamiaje de los
  // scalps (una serie de decision mas un contexto de 4h/1w derivado a mano). Se le
  // pasan las cinco y el motor se encarga.
  if (p.strategy === 'SWING_1H' || p.strategy === 'SWING_1H_EN_4H') {
    const esc = SERIES_SWING1H[p.strategy];
    const tfs = [esc.entrada, esc.setupGrueso, esc.setupFino, esc.tendencia, esc.regimen];
    const [sEntrada, sGrueso, sFino, sTendencia, sRegimen] = await Promise.all(
      tfs.map((tf, k) => {
        const paso = MS_POR_INTERVALO[tf] ?? 3_600_000;
        // La serie de entrada es la mas pesada (5m sobre dos anos son ~210k velas) y
        // su techo de requests va alto: si se trunca, el backtest no falla — se queda
        // sin velas de entrada y devuelve n=0 como si el motor no viera nada.
        return traer(tf, p.desde - 320 * paso, p.hasta + (k === 0 ? 7 * 86_400_000 : 0), k === 0 ? 400 : 120);
      })
    ) as [Candle[], Candle[], Candle[], Candle[], Candle[]];

    // La serie de DECISION es la del setup fino (1h en produccion, 4h en la
    // variante). No es la mas fina que mira el motor: los niveles de entrada salen
    // de los swings de `entrada`, que cambian mas seguido. Se decide en la del setup
    // porque es donde cambian los gates (ADX de la tendencia, RSI y Stoch del
    // setup), y porque un plan vive 12 h: evaluar cada vela de 5m seria doce veces
    // mas computo para re-descubrir el mismo setup.
    //
    // Lo que eso cuesta, dicho explicitamente: se ven menos oportunidades que en
    // vivo, donde el cron corre cada 90 s. La frecuencia que salga de aca es un
    // PISO, no la real. El avgR no deberia sesgarse por esto, pero el n si.
    const decision = sFino;

    /** La ventana de `serie` que estaba CERRADA en el momento `t`. */
    const ventanaEn = (serie: Candle[], t: number, largo: number): Candle[] => {
      // El corte es por `< t` y no `<= t`: una vela cuyo openTime es exactamente `t`
      // todavia no cerro. Esto es el lookahead que mas facil se cuela — pasarle la
      // vela en formacion es pasarle el futuro.
      let hi = serie.length;
      let lo = 0;
      while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if ((serie[mid]?.time ?? 0) < t) lo = mid + 1; else hi = mid;
      }
      return serie.slice(Math.max(0, lo - largo), lo);
    };

    // El rate limit del motor, con el reloj simulado. Ver OpcionesSwing: la
    // implementacion de produccion consulta la tabla `signals` con Date.now(), que
    // en un backtest no significa nada y falla abierto.
    const planesEmitidos: number[] = [];
    const rateLimit = (_sym: string, ahora: Date) => {
      const limite = SWING_GATING_FILTERS.maxPlansPerSymbolPer24h;
      const corte = ahora.getTime() - 24 * 3_600_000;
      const count = planesEmitidos.filter(t => t >= corte).length;
      return count >= limite
        ? { allowed: false, count, limit: limite, reason: `Rate limit reached (${count}/${limite} plans in 24h)` }
        : { allowed: true, count, limit: limite };
    };

    const primerIndice = Math.max(60, decision.findIndex(c => c.time >= p.desde));
    // Progreso: una corrida de dos anos tarda decenas de minutos y sin esto no hay
    // forma de distinguir "lento" de "colgado".
    let nEval = 0;
    const t0 = Date.now();
    logWithTime(`[backtest ${p.strategy}] velas listas: ${JSON.stringify(velasUsadas)} - decision n=${decision.length}`);
    const res = replay({
      decision,
      salida: sEntrada,
      desdeIndice: primerIndice,
      evaluar: (i) => {
        const vela = decision[i];
        if (!vela) return { signal: null, reason: 'vela_ausente' };
        if (++nEval % 200 === 0) {
          const ms = Date.now() - t0;
          logWithTime(`[backtest ${p.strategy}] ${nEval} evaluaciones en ${(ms / 1000).toFixed(1)}s (${(ms / nEval).toFixed(1)} ms/eval)`);
        }
        // El momento de decision es el CIERRE de la vela i, igual que en el resto del
        // backtest: el motor ve la vela i completa y nada despues.
        const t = vela.time + (MS_POR_INTERVALO[esc.setupFino] ?? 3_600_000);
        const series = {
          candles5m: ventanaEn(sEntrada, t, 300),
          candles30m: ventanaEn(sGrueso, t, 300),
          candles1h: ventanaEn(sFino, t, 300),
          candles4h: ventanaEn(sTendencia, t, 300),
          candles1w: ventanaEn(sRegimen, t, 300),
        };
        // El motor indexa sin chequear: con una serie vacia explota, y con una corta
        // devuelve indicadores NaN que pasan los gates por accidente. 220 es lo que
        // necesita la EMA200 para estar formada.
        if (Object.values(series).some(v => v.length < 220)) {
          return { signal: null, reason: 'calentamiento_insuficiente' };
        }
        const r = evaluateSwing(p.symbol, series, new Date(t), { rateLimit, silencioso: true });
        if (r.signals.length === 0) return { signal: null, reason: 'sin_setup' };
        // El motor puede devolver LONG y SHORT a la vez: son dos ramas independientes.
        // En vivo las dos se persisten y el dedupe decide; aca se toma la de mayor
        // score, que es la que el bot abriria primero.
        const mejor = r.signals.reduce((a, b) => ((b.score ?? 0) > (a.score ?? 0) ? b : a));
        planesEmitidos.push(t);
        return { signal: mejor };
      },
      outcome: p.outcome,
      minScore: p.minScore ?? MIN_SCORE[p.strategy],
    bonoAlDisparo: ES_TENDENCIA(p.strategy) ? 10 : undefined,
    esperaComoElBot: p.esperaComoElBot && ES_TENDENCIA(p.strategy),
      unaPosicionALaVez: !p.permitirSolapadas,
      cooldownPorMotivo: p.cooldownPorMotivo ?? true,
    });
    return armarSalida(p, res, requests, velasUsadas, truncadas, fuentes);
  }

  if (ES_5M(p.strategy) && p.granularidadMin) {
    return correrIntrabar(p, traer, () => requests, velasUsadas, () => truncadas, () => fuentes);
  }

  // Camino por cierres de vela (SCALP_5M y su variante de retrocesos), en la
  // temporalidad que se pida.
  const tf = p.timeframe ?? VENTANA[p.strategy].velas;
  const MINUTOS_TF: Record<string, number> = { '5m': 5, '15m': 15, '30m': 30, '1h': 60 };
  const MS_5M = (MINUTOS_TF[tf] ?? 5) * 60_000;
  // 150 y no el default de 40: un año de velas de 5m son ~105 mil velas, o sea
  // ~105 requests. Con el techo por defecto la serie se cortaba en 138 días.
  const m5 = await traer(tf, p.desde - 300 * MS_5M, p.hasta, 150);
  const h4 = await traer('4h', p.desde - 300 * 4 * 3_600_000, p.hasta);
  const w1 = await traer('1w', p.desde - 220 * 7 * 86_400_000, p.hasta);

  const cierres4h = h4.map(c => c.close);
  // La media del gate sale de la variante: producción usa 200 (33 días en velas de
  // 4h), y las variantes ema100/ema50 permiten medir si algo más reactivo rinde
  // mejor. Ver periodoEmaDelGate y el comentario de VarianteGate4h.
  const ema200_4h = ema(cierres4h, periodoEmaDelGate(p.gate4h ?? 'normal') ?? 200);
  const adx4hArr = adx(h4.map(c => c.high), h4.map(c => c.low), cierres4h, 14).adx;
  const regimenW = regimenSemanalComoElBot(w1);

  /** Índice de la última vela 4H CERRADA en el momento `t`. */
  const idx4h = (t: number): number => {
    let i = h4.length - 1;
    while (i > 0) {
      const v = h4[i];
      if (v && v.time <= t) break;
      i--;
    }
    return Math.max(0, i - 1);
  };
  const idxW = (t: number): number => {
    let i = w1.length - 1;
    while (i > 0) {
      const v = w1[i];
      if (v && v.time <= t) break;
      i--;
    }
    return Math.max(0, i - 1);
  };

  const primerIndice = Math.max(60, m5.findIndex(c => c.time >= p.desde));

  // El replay se corre una vez por cada timeout del barrido. Tiene que ser el
  // replay COMPLETO y no sólo la simulación de salida: el timeout cambia cuándo
  // se libera la posición, y eso cambia qué señales posteriores se llegan a
  // tomar. Reusar los trades de una corrida y sólo recalcular su salida daría
  // un resultado que ningún bot habría producido.
  const correrUno = (outcome: ConfigDeSalida) => replay({
    decision: m5,
    desdeIndice: primerIndice,
    evaluar: (i) => {
      const vela = m5[i];
      if (!vela) return { signal: null, reason: 'vela_ausente' };

      // BREAKOUT sale antes que las demás porque es el único motor que NO mira
      // fuera de su propia serie: ni régimen semanal ni ADX de 4H. Si su rama
      // quedara después del chequeo de contexto, un hueco en las velas de 4H le
      // descartaría setups que en vivo sí habría tomado.
      if (p.strategy === 'SCALP_5M_BREAKOUT') {
        return evaluateScalp5mBreakout(
          p.symbol, velasHasta(m5, i, cfgVentana.principal), new Date(vela.time), tf as Timeframe
        );
      }

      const j = idx4h(vela.time);
      const a = adx4hArr[j];
      const e = ema200_4h[j];
      const precio4h = h4[j]?.close;
      if (a === undefined || e === undefined || precio4h === undefined || isNaN(a) || isNaN(e)) {
        return { signal: null, reason: 'contexto_4h_no_disponible' };
      }
      const regime = regimenW(idxW(vela.time), vela.close);

      const ventana = velasHasta(m5, i, cfgVentana.principal);
      if (p.strategy === 'SCALP_5M_RANGE') {
        // El motor devuelve Signal|null: su motivo de descarte va al registro de
        // diagnósticos, no al valor de retorno, así que acá se resume.
        const senal = evaluateScalp5mRange(p.symbol, ventana, a, new Date(vela.time));
        return senal
          ? { signal: senal }
          : { signal: null, reason: a >= 20 ? 'adx4h_alto (hay tendencia, no rango)' : 'sin_setup_de_rango' };
      }
      return ES_TENDENCIA(p.strategy)
        ? evaluateScalp5m(p.symbol, ventana, regime, trendParaScalp(a, precio4h, e, p.gate4h), new Date(vela.time), tf, tp1MultRDe(p.strategy))
        : evaluateScalp5mPullback(
            p.symbol, ventana, regime,
            { adx4h: a, priceAboveEma200: precio4h > e, priceBelowEma200: precio4h < e },
            new Date(vela.time)
          );
    },
    outcome,
    minScore: p.minScore ?? MIN_SCORE[p.strategy],
    bonoAlDisparo: ES_TENDENCIA(p.strategy) ? 10 : undefined,
    esperaComoElBot: p.esperaComoElBot && ES_TENDENCIA(p.strategy),
    unaPosicionALaVez: !p.permitirSolapadas,
    cooldownPorMotivo: p.cooldownPorMotivo ?? true,
  });

  const base = armarSalida(p, correrUno(p.outcome), requests, velasUsadas, truncadas, fuentes);

  if (p.timeouts && p.timeouts.length > 0) {
    base.barridoDeTimeout = p.timeouts.map(minutos => {
      const res = correrUno({ ...p.outcome, timeoutMin: minutos });
      const informe = construirInforme(res.trades);
      return {
        timeoutMin: minutos,
        trades: informe.global.n,
        avgR: informe.global.avgR,
        avgRNeto: informe.global.avgRNeto,
        winRatePct: informe.global.winRatePct,
        totalRNeto: informe.global.totalRNeto,
        pctTimeout: informe.global.n
          ? (((informe.global.porMotivo.TIMEOUT ?? 0) +
              (informe.global.porMotivo.TP2_TIMEOUT ?? 0)) / informe.global.n) * 100
          : 0,
        tramos: informe.porTramo.map(t => t.avgRNeto),
        concluyente: informe.concluyente,
        porQueNoConcluyente: informe.porQueNoConcluyente,
      };
    });
  }

  return base;
}

function armarSalida(
  p: ParametrosDeBacktest,
  res: ResultadoDeReplay,
  requests: number,
  velasUsadas: Record<string, number>,
  truncadas: string[] = [],
  fuentes: Record<string, 'disco' | 'api'> = {}
): SalidaDeBacktest {
  const informe = construirInforme(res.trades);
  const lectura = informe.concluyente
    ? `avgR neto ${informe.global.avgRNeto.toFixed(3)} sobre ${informe.global.n} trades resueltos.`
    : `⚠️ No concluyente — ${informe.porQueNoConcluyente.join(' · ')}`;

  return {
    seriesTruncadas: truncadas,
    fuentes,
    // 20000 y no 2000: el tope corta la lista CRONOLÓGICAMENTE, así que uno
    // bajo no devuelve una muestra del período — devuelve su primera parte. Con
    // 3 años de un símbolo activo salen ~3000 trades y el tope de 2000 dejaba
    // fuera el último tercio: cualquier corte temporal sobre esa lista comparaba
    // el principio de la ventana contra el medio, creyendo que era el final.
    // El informe agregado nunca se vio afectado porque se calcula sobre TODOS
    // los trades; el sesgo entraba sólo por esta lista, que es la que se usa
    // para los análisis por hora, por día y por régimen.
    trades: res.trades.slice(0, 20000).map(t => ({
      abiertoEn: t.conservador.abiertoEn,
      direction: t.conservador.direction,
      score: t.conservador.score,
      entryPrice: t.conservador.entryPrice,
      stopPrice: t.conservador.stopPrice,
      motivo: t.conservador.motivo,
      rNeto: t.conservador.rNeto,
      ambiguo: t.ambiguo,
      cerradoEn: t.conservador.cerradoEn,
      mfeR: t.conservador.mfeR,
      maeR: t.conservador.maeR,
      tp1R: t.conservador.tp1R ?? null,
      puerta: t.conservador.puerta ?? null,
      deslizamientoR: t.conservador.deslizamientoR ?? null,
    })),
    strategy: p.strategy,
    symbol: p.symbol,
    ventana: { desde: res.desde, hasta: res.hasta },
    velasUsadas,
    requests,
    embudo: res.motivos,
    evaluaciones: res.evaluaciones,
    salteadasPorPosicionAbierta: res.salteadasPorPosicionAbierta,
    informe,
    lectura,
  };
}


/**
 * Variante intra-vela de PULLBACK. Comparte con la de cierres el contexto de
 * 4H y semanal —que cambia demasiado lento como para necesitar sub-muestreo— y
 * sólo cambia la serie de 5m por una reconstruida minuto a minuto.
 */
async function correrIntrabar(
  p: ParametrosDeBacktest,
  traer: (interval: string, desde: number, hasta: number, maxCalls?: number) => Promise<Candle[]>,
  requests: () => number,
  velasUsadas: Record<string, number>,
  truncadas: () => string[],
  fuentes: () => Record<string, 'disco' | 'api'>
): Promise<SalidaDeBacktest> {
  // La vela que se arma desde las de 1m es la de la estrategia, no siempre 5m.
  // Hasta el 2026-10-13 estaba clavada en 5m; SCALP_1H la necesita en 1h para
  // medir lo que el bot hace de verdad: evaluar la vela de 1h EN FORMACIÓN cada
  // 2 minutos. Por cierres, el backtest sólo ve rupturas cuya vela ya cerró más
  // allá del nivel y las llena en el nivel — o sea que sabe una hora antes cuáles
  // rupturas se sostienen. El bot no lo sabe.
  const tf = p.timeframe ?? VENTANA[p.strategy].velas;
  const MIN_TF: Record<string, number> = { '5m': 5, '15m': 15, '30m': 30, '1h': 60 };
  const minBucket = MIN_TF[tf] ?? 5;
  // Calentamiento: las 300 velas que el motor pide en vivo. Ni una más, por lo
  // mismo que el resto del módulo.
  const calentamientoMs = 300 * minBucket * MS_1M;
  // El techo de requests crece con la vela: 300 velas de 1h son 18 mil minutos.
  const m1 = await traer('1m', p.desde - calentamientoMs, p.hasta, minBucket > 5 ? 5000 : 200);
  const h4 = await traer('4h', p.desde - 300 * 4 * 3_600_000, p.hasta);
  const w1 = await traer('1w', p.desde - 220 * 7 * 86_400_000, p.hasta);

  const idx = construirIndice(m1, minBucket * MS_1M);

  const cierres4h = h4.map(c => c.close);
  // La media del gate sale de la variante: producción usa 200 (33 días en velas de
  // 4h), y las variantes ema100/ema50 permiten medir si algo más reactivo rinde
  // mejor. Ver periodoEmaDelGate y el comentario de VarianteGate4h.
  const ema200_4h = ema(cierres4h, periodoEmaDelGate(p.gate4h ?? 'normal') ?? 200);
  const adx4hArr = adx(h4.map(c => c.high), h4.map(c => c.low), cierres4h, 14).adx;
  const regimenW = regimenSemanalComoElBot(w1);
  const contexto4h = contexto4hComoElBot(h4, periodoEmaDelGate(p.gate4h ?? 'normal') ?? 200);

  const ultimoCerrado = (serie: Candle[], t: number): number => {
    let i = serie.length - 1;
    while (i > 0) {
      const v = serie[i];
      if (v && v.time <= t) break;
      i--;
    }
    return Math.max(0, i - 1);
  };

  const momentos = momentosDeMuestreo(p.desde, p.hasta, p.granularidadMin ?? 2);
  // `decision` sólo aporta el reloj: cada elemento es un instante de evaluación.
  // El contenido de precio no se usa, la ventana real la arma `evaluar`.
  const decision: Candle[] = momentos.map(t => ({
    time: t, open: 0, high: 0, low: 0, close: 0, volume: 0,
  }));

  const res = replay({
    decision,
    salida: m1, // resolución de TP/SL al minuto, no a la vela de 5m
    desdeIndice: 0,
    evaluar: (i) => {
      const t = momentos[i];
      if (t === undefined) return { signal: null, reason: 'momento_ausente' };
      const ventana = ventanaEnMomento(idx, t, 300);
      if (!ventana) return { signal: null, reason: 'sin_vela_en_formacion' };

      // Igual que en el camino por cierres: BREAKOUT sale antes del contexto de
      // 4H porque no lo usa. Este es además el camino que refleja lo que hace el
      // bot con esta estrategia — el cron la corre cada 2 minutos sobre la vela
      // EN FORMACIÓN, no sólo al cierre.
      if (p.strategy === 'SCALP_5M_BREAKOUT') {
        return evaluateScalp5mBreakout(p.symbol, ventana, new Date(t));
      }

      // Contexto de 4H con la vela EN FORMACIÓN, como el cron (pide 1h/4h/1w y la
      // última de cada serie es la que se está formando). Sus extremos salen de las
      // velas de la ventana desde el inicio del bloque de 4H.
      const j = ultimoCerrado(h4, t);
      const inicio4h = Math.floor(t / MS_4H) * MS_4H;
      const delBloque = ventana.filter(v => v.time >= inicio4h);
      const ultimaV = ventana[ventana.length - 1]!;
      const formando = delBloque.length > 0
        ? { high: Math.max(...delBloque.map(v => v.high)), low: Math.min(...delBloque.map(v => v.low)), close: ultimaV.close }
        : { high: ultimaV.close, low: ultimaV.close, close: ultimaV.close };
      const c4 = contexto4h(j, formando);
      const a = c4.adx;
      const e = c4.ema;
      const precio4h = formando.close;
      if (isNaN(a) || isNaN(e)) {
        return { signal: null, reason: 'contexto_4h_no_disponible' };
      }
      const regime = regimenW(ultimoCerrado(w1, t), ultimaV.close);

      if (ES_TENDENCIA(p.strategy)) {
        return evaluateScalp5m(p.symbol, ventana, regime, trendParaScalp(a, precio4h, e, p.gate4h), new Date(t), tf, tp1MultRDe(p.strategy));
      }
      // Explícito y no un `else`: hasta el 30-sep este camino terminaba llamando a
      // PULLBACK para CUALQUIER estrategia que no fuera de tendencia. Correr
      // BREAKOUT o RANGE en modo intrabar medía PULLBACK y devolvía 200 con
      // números plausibles. Un error que no se anuncia es peor que uno que
      // revienta.
      if (p.strategy !== 'SCALP_5M_PULLBACK') {
        throw new Error(
          `El modo intrabar no soporta ${p.strategy}: agregá su rama antes de correrlo. ` +
          'Sin esto se mediría otra estrategia en silencio.'
        );
      }
      return evaluateScalp5mPullback(
        p.symbol, ventana, regime,
        { adx4h: a, priceAboveEma200: precio4h > e, priceBelowEma200: precio4h < e },
        new Date(t)
      );
    },
    outcome: p.outcome,
    minScore: p.minScore ?? MIN_SCORE[p.strategy],
    bonoAlDisparo: ES_TENDENCIA(p.strategy) ? 10 : undefined,
    esperaComoElBot: p.esperaComoElBot && ES_TENDENCIA(p.strategy),
    unaPosicionALaVez: !p.permitirSolapadas,
    cooldownPorMotivo: p.cooldownPorMotivo ?? true,
  });

  velasUsadas[`${tf} (derivadas de 1m)`] = idx.cerradas5m.length;
  return armarSalida(p, res, requests(), velasUsadas, truncadas(), fuentes());
}
