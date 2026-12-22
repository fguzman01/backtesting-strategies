/**
 * SCALP_5M signal engine (v1).
 *
 * This engine must be fully independent from SWING_1H.
 *
 * Export function:
 *   generateScalp5mSignal(params)
 *
 * params:
 * {
 *   symbol: string;
 *   weeklyRegime: "BULL" | "BEAR" | "NEUTRAL";
 *   trend4h: {
 *     longOk: boolean;
 *     shortOk: boolean;
 *     strength: string;
 *     adx4h: number;
 *   };
 * }
 *
 * Rules:
 * - Only generate SHORT if:
 *     weeklyRegime === 'BEAR'
 *     trend4h.shortOk === true
 *     adx4h >= 20
 *
 * - Fetch 5m candles (limit ~300)
 * - Compute indicators using existing helpers:
 *     EMA20, EMA50, RSI14
 *
 * SHORT setup:
 * - price < EMA20 and EMA20 < EMA50
 * - RSI14 between 55 and 70
 *
 * Swings:
 * - Use existing 5m swing detection helper
 * - entry = break below lastSwingLow
 * - stop  = lastSwingHigh
 *
 * Risk management:
 * - R = stop - entry
 * - TP1 = entry +/- 1R  (cierre 50% — asegura profit)
 * - TP2 = entry +/- 2R  (cierre 50% restante — objetivo principal)
 *
 * Trigger:
 * - TRIGGERED if last price <= entry
 * - otherwise WAITING
 *
 * Return:
 * - Signal object with:
 *     timeframe: "5m"
 *     strategy: "SCALP_5M"
 *     direction: "SHORT"
 *     score: 60–85
 *     entryPrice, stopPrice, takeProfits
 *     triggerState
 *     reasons explaining each gate
 *
 * Return null if no valid setup.
 */

import { getCandles } from '@/lib/exchange';
import { buildIndicatorSnapshot, adx as calcAdx } from '@/lib/indicators';
import { getLastSwingHigh, getLastSwingLow } from './swings';
import type { Signal, Regime, Candle } from '@/lib/types/trading';
import { sinSenal, conSenal, type EvaluationResult } from './evaluation';
import { noSignal, recordSignalGenerated } from './strategyDiagnostics';

/**
 * Clave del embudo de diagnóstico.
 *
 * BTC va solo en 'SCALP_5M' y los demás símbolos llevan sufijo. No es por
 * prolijidad: SCALP_15M corre sólo sobre BTC, y la comparación 5m vs 15m se
 * hace contra el embudo de BTC. Si SOL cayera en el mismo balde, los dos
 * embudos dejarían de ser comparables y la diferencia podría venir del símbolo
 * en vez de la temporalidad — que es exactamente el error que ya cometimos
 * midiendo períodos distintos.
 *
 * Acotado por la cantidad de símbolos, que es chica y conocida.
 */
function diagIdPara(symbol: string): string {
  return symbol === 'BTC' ? 'SCALP_5M' : `SCALP_5M:${symbol}`;
}

export interface Scalp5mParams {
  symbol: string;
  weeklyRegime: Regime;
  trend4h: {
    longOk: boolean;
    shortOk: boolean;
    strength: string;
    adx4h: number;
    priceAboveEma200: boolean;
    priceBelowEma200: boolean;
  };
}

/**
 * Generate SCALP_5M signal (SHORT or LONG)
 * Returns best Signal or null if no valid setup
 * 
 * Gate simplificado — el weekly regime ya NO bloquea el scalp:
 * - LONG habilitado solo con trend4h.longOk && adx4h >= 15 (sin requerir weekly=BULL)
 * - SHORT habilitado solo con trend4h.shortOk && adx4h >= 15 (sin requerir weekly=BEAR)
 * - weekly alineado → +8 pts de bonus | weekly contrario → -8 pts de penalización
 * El SCALP es intradía: el setup de 4H y 5M es suficiente para determinar dirección.
 */
export async function generateScalp5mSignal(params: Scalp5mParams): Promise<Signal | null> {
  const { symbol, weeklyRegime, trend4h } = params;
  const candles5m = await getCandles(symbol, '5m', 300);
  const resultado = evaluateScalp5m(symbol, candles5m ?? [], weeklyRegime, trend4h);
  return registrarDiagnostico(diagIdPara(symbol), resultado);
}

/**
 * Registra el resultado en el embudo y devuelve la señal (o null).
 *
 * Exportada porque el cron de 15m llama al evaluador directo —necesita pasarle
 * otra temporalidad— y así las dos rutas registran con el mismo código en vez
 * de con dos copias que pueden divergir.
 */
export function registrarDiagnostico(diagId: string, resultado: EvaluationResult): Signal | null {
  if (!resultado.signal) return noSignal(diagId, resultado.reason ?? 'motivo_desconocido');
  recordSignalGenerated(diagId);
  return resultado.signal;
}

/**
 * La decisión, sin ir a buscar datos. Mismo contrato que los otros evaluadores.
 *
 * El evaluador devuelve el motivo del rechazo pero NO lo registra: es una
 * función pura que el backtest llama cientos de miles de veces, y escribir
 * contadores desde acá inundaría el embudo en vivo con ciclos que nunca
 * existieron. Registra el wrapper, que es el camino de producción.
 *
 * Decía antes que el embudo "aportaba poco porque el motor genera señales con
 * regularidad". Era cierto para SCALP_5M sobre BTC y dejó de serlo el 2026-09-10,
 * cuando el mismo motor empezó a correr en 15m: SCALP_15M lleva cero señales y
 * sin el embudo no hay forma de saber si es que no hubo setups o si un umbral
 * hereda el valor de la escala equivocada.
 */
/**
 * Minutos de cada vela por temporalidad. Sólo las que el motor puede recibir.
 *
 * Existe porque el motor tenía dos constantes atadas a velas de 5 minutos —el
 * vencimiento de las señales WAITING y la etiqueta del timeframe— y ninguna de
 * las dos tiene sentido si se lo alimenta con otra escala. En velas de 15m, los
 * 45 minutos de vencimiento son TRES barras: la señal moriría antes de tener
 * oportunidad de dispararse, y el backtest reportaría "no funciona" cuando lo
 * que no funciona es el parámetro.
 */
const MINUTOS_POR_VELA: Record<string, number> = {
  '5m': 5,
  '15m': 15,
  '30m': 30,
  '1h': 60,
};

/**
 * Vencimiento de una señal WAITING, en velas y no en minutos.
 *
 * Nueve velas es lo que venía usando de hecho: 45 minutos sobre velas de 5m.
 * Se conserva ese número al cambiar de escala porque es la traducción honesta
 * del parámetro existente — no porque haya evidencia de que nueve sea el valor
 * correcto. De hecho el barrido de timeout mostró que en 5m conviene sostener
 * mucho más que nueve velas, así que este número es candidato a revisarse.
 */
const VELAS_HASTA_VENCER = 9;

export function evaluateScalp5m(
  symbol: string,
  candles5m: Candle[],
  weeklyRegime: Regime,
  trend4h: Scalp5mParams['trend4h'],
  now: Date = new Date(),
  timeframe: string = '5m',
  /**
   * Dónde va TP1, en múltiplos del riesgo. Sale del registro
   * (`tp1MultRDe(estrategia)`) y no de acá: el motor es compartido por SCALP_5M,
   * SCALP_15M y SCALP_30M, y el valor correcto resultó ser distinto para la de 5m.
   * Default 1, que es lo que hacía antes de que el parámetro existiera.
   */
  tp1MultR: number = 1,
): EvaluationResult {
  const minutosPorVela = MINUTOS_POR_VELA[timeframe] ?? 5;
  const minutosHastaVencer = VELAS_HASTA_VENCER * minutosPorVela;
  if (!candles5m || candles5m.length < 60) return sinSenal('velas_insuficientes');

  const snapshot5m = buildIndicatorSnapshot(candles5m);
  const ultima = candles5m[candles5m.length - 1];
  if (!ultima) return sinSenal('velas_insuficientes');
  const lastClose5m = ultima.close;

  // Get indicators
  const { EMA20, EMA50, RSI14 } = snapshot5m;
  
  if (isNaN(EMA20) || isNaN(EMA50) || isNaN(RSI14)) {
    return sinSenal('datos_insuficientes (EMA/RSI NaN)');
  }

  // Get swing levels
  const lastSwingHigh5m = getLastSwingHigh(candles5m, 40);
  const lastSwingLow5m = getLastSwingLow(candles5m, 40);

  if (!lastSwingHigh5m || !lastSwingLow5m) {
    return sinSenal('sin_swings_5m');
  }

  /**
   * Hasta dónde llegó el setup antes de caerse, para el embudo de diagnóstico.
   *
   * No cambia ninguna decisión: sólo anota. Sin esto el motor reportaba un único
   * 'sin_setup_5m' para cuatro rechazos muy distintos, y "5000 veces sin setup"
   * no distingue "el mercado no estuvo en su régimen" de "un umbral quedó mal
   * puesto", que es justo la pregunta que el embudo existe para responder.
   *
   * Se queda con la etapa más lejana entre LONG y SHORT: alcanza para saber
   * dónde se corta el embudo, y mantiene las claves acotadas a cinco valores.
   */
  const ETAPAS = ['gate_4h', 'ema_5m', 'rsi_5m', 'riesgo_5m'] as const;
  let etapaMasLejana = -1;
  const alcanzo = (etapa: typeof ETAPAS[number]) => {
    const i = ETAPAS.indexOf(etapa);
    if (i > etapaMasLejana) etapaMasLejana = i;
  };

  const candidates: Signal[] = [];

  // ADX momentum direction — computed once, used for bonus scoring in both setups
  const adxResult5m = calcAdx(
    candles5m.map(c => c.high),
    candles5m.map(c => c.low),
    candles5m.map(c => c.close),
    14
  );
  const adxArr5m = adxResult5m.adx;
  const adxRising = adxArr5m.length >= 2 && adxArr5m[adxArr5m.length - 1] > adxArr5m[adxArr5m.length - 2];

  // === TRY LONG SETUP ===
  // Gate: precio sobre EMA200 4H + ADX >= 15 (más permisivo que SWING que requiere ADX >= 20)
  // weekly alineado → +8 pts bonus | contrario → -8 pts penalización
  if (trend4h.priceAboveEma200 && trend4h.adx4h >= 15) {
    alcanzo('gate_4h');
    const longReasons: string[] = [];
    const weeklyAlignedLong = weeklyRegime === 'BULL';
    if (weeklyAlignedLong) {
      longReasons.push('✓ Weekly regime: BULL (alineado +8 pts)');
    } else if (weeklyRegime === 'BEAR') {
      longReasons.push('⚠ Weekly regime: BEAR (contra-tendencia -8 pts)');
    } else {
      longReasons.push('➡ Weekly regime: NEUTRAL (0 pts, sin sesgo)');
    }
    longReasons.push('✓ 4H trend allows LONG');
    longReasons.push(`✓ ADX=${trend4h.adx4h.toFixed(1)} (sufficient strength)`);

    // LONG setup: price > EMA20 > EMA50
    const priceAbove20 = lastClose5m > EMA20;
    const ema20Above50 = EMA20 > EMA50;

    if (priceAbove20 && ema20Above50) {
      alcanzo('ema_5m');
      longReasons.push(`✓ 5M price > EMA20 > EMA50 (${lastClose5m.toFixed(2)} > ${EMA20.toFixed(2)} > ${EMA50.toFixed(2)})`);

      // RSI14 between 35 and 65
      if (RSI14 >= 35 && RSI14 <= 65) {
        alcanzo('rsi_5m');
        longReasons.push(`✓ RSI14=${RSI14.toFixed(1)} in LONG zone (35-65)`);
        longReasons.push(`✓ Swing high: ${lastSwingHigh5m.price.toFixed(2)}, Swing low: ${lastSwingLow5m.price.toFixed(2)}`);

        // Calculate LONG levels
        const entryPrice = lastSwingHigh5m.price; // Break above swing high
        const stopPrice = lastSwingLow5m.price; // Stop at swing low
        const risk = entryPrice - stopPrice;
        const MIN_RISK_PCT = 0.0050; // Mínimo 0.50% distancia entry→stop — swings ajustados (<0.50%) son propensos a stop-hunts
        const MAX_RISK_PCT = 0.015;  // Máximo 1.5% distancia entry→stop — evita SL demasiado amplios

        if (risk > 0 && risk / entryPrice >= MIN_RISK_PCT && risk / entryPrice <= MAX_RISK_PCT) {
          alcanzo('riesgo_5m');
          // TP1 a `tp1MultR` veces el riesgo. **TP2 NO escala**: se queda en 2R.
          //
          // El primer intento lo escaló también (a 2 x tp1MultR) razonando que con TP1
          // en 1.5R un TP2 de 2R queda pegado. Es cierto y da igual: lo que se MIDIÓ
          // fue TP1 a 1.5R con TP2 en 2R, y aplicar otra cosa sería operar una
          // configuración que nunca se evaluó. El control lo agarró — con TP2 en 3R el
          // backtest daba +0.150 donde el barrido había dado +0.179, porque cuando una
          // vela toca los dos niveles se acredita TP2, y a 3R ya no se alcanza.
          //
          // Con el cierre al 100% en TP1, TP2 no llega a ejecutarse en el bot: es un
          // nivel informativo. Si alguna vez se vuelve operativo, hay que medirlo.
          const tp1 = entryPrice + tp1MultR * risk;
          const tp2 = entryPrice + 2.0 * risk;

          longReasons.push(`Risk: ${risk.toFixed(2)} (${((risk / entryPrice) * 100).toFixed(2)}%)`);

          // Trigger (volume-confirmed)
          let triggered = lastClose5m >= entryPrice;
          if (triggered) {
            const volWindow = candles5m.slice(-21, -1).map(c => c.volume);
            const avgVol = volWindow.reduce((a, b) => a + b, 0) / volWindow.length;
            const triggerVol = candles5m[candles5m.length - 1].volume;
            if (triggerVol < avgVol * 1.2) {
              longReasons.push(`⚠ Trigger sin volumen: ${triggerVol.toFixed(0)} < ${(avgVol * 1.2).toFixed(0)} (1.2x avg) — degradando a WAITING`);
              triggered = false;
            } else {
              longReasons.push(`✓ Volume confirmation: ${triggerVol.toFixed(0)} >= ${(avgVol * 1.2).toFixed(0)} (1.2x avg)`);
            }
          }
          const state: 'WAITING' | 'TRIGGERED' = triggered ? 'TRIGGERED' : 'WAITING';
          // TRIGGERED signals don't need expiry (already active).
          // WAITING signals expire in 45m if price never reaches entry.
          const expiresAt = triggered ? undefined : new Date(now.getTime() + minutosHastaVencer * 60 * 1000).toISOString();
          
          if (triggered) {
            longReasons.push('✓ TRIGGERED: price broke above entry level');
          } else {
            longReasons.push('⏳ WAITING: price has not broken above entry yet');
            longReasons.push('⏱ Expires in 45m');
          }

          // Scoring
          let score = 60;
          // Weekly alignment: BULL = +8 bonus, NEUTRAL = 0 (no bias), BEAR = -8 penalty
          if (weeklyAlignedLong) {
            score += 8;
            longReasons.push('+8 pts: weekly BULL alineado');
          } else if (weeklyRegime === 'BEAR') {
            score -= 8;
            longReasons.push('-8 pts: weekly BEAR (contra-tendencia)');
          } else {
            longReasons.push('0 pts: weekly NEUTRAL (sin bonus ni penalización)');
          }
          if (trend4h.adx4h >= 25) {
            score += 10;
            longReasons.push('+10 pts: Strong ADX');
          }
          if (RSI14 >= 35 && RSI14 <= 40) {
            score += 5;
            longReasons.push('+5 pts: RSI in optimal range');
          }
          if (adxRising) {
            score += 5;
            longReasons.push('+5 pts: ADX 5m rising (momentum acelerando)');
          }
          if (triggered) {
            score += 10;
            longReasons.push('+10 pts: Entry triggered');
          }
          score = Math.min(Math.max(score, 40), 85);

          candidates.push({
            symbol,
            timeframe: timeframe as Signal['timeframe'],
            strategy: 'SCALP_5M',
            direction: 'LONG',
            score,
            entryText: triggered 
              ? `TRIGGERED: break above ${entryPrice.toFixed(2)}` 
              : `WAITING: break above ${entryPrice.toFixed(2)}`,
            stopText: `Stop: ${stopPrice.toFixed(2)}`,
            // La etiqueta sale del multiplicador y no es fija: con TP1 en 1.5R decia
            // "(1R)" y el mensaje de Telegram afirmaba algo falso sobre el plan.
            tpText: [`TP1: ${tp1.toFixed(2)} (${tp1MultR}R)`, `TP2: ${tp2.toFixed(2)} (2R)`],
            regime: weeklyRegime,
            adx: trend4h.adx4h,
            updatedAt: now.toISOString(),
            reasons: longReasons,
            entryPrice,
            stopPrice,
            takeProfits: [tp1, tp2],
            risk,
            state,
            expiresAt,
          });
        }
      }
    }
  }

  // === TRY SHORT SETUP ===
  // Gate: precio bajo EMA200 4H + ADX >= 15 (más permisivo que SWING que requiere ADX >= 20)
  // weekly alineado → +8 pts bonus | contrario → -8 pts penalización
  if (trend4h.priceBelowEma200 && trend4h.adx4h >= 15) {
    alcanzo('gate_4h');
    const shortReasons: string[] = [];
    const weeklyAlignedShort = weeklyRegime === 'BEAR';
    if (weeklyAlignedShort) {
      shortReasons.push('✓ Weekly regime: BEAR (alineado +8 pts)');
    } else if (weeklyRegime === 'BULL') {
      shortReasons.push('⚠ Weekly regime: BULL (contra-tendencia -8 pts)');
    } else {
      shortReasons.push('➡ Weekly regime: NEUTRAL (0 pts, sin sesgo)');
    }
    shortReasons.push('✓ 4H trend allows SHORT');
    shortReasons.push(`✓ ADX=${trend4h.adx4h.toFixed(1)} (sufficient strength)`);

    // SHORT setup: price < EMA20 < EMA50
    const priceBelow20 = lastClose5m < EMA20;
    const ema20Below50 = EMA20 < EMA50;

    if (priceBelow20 && ema20Below50) {
      alcanzo('ema_5m');
      shortReasons.push(`✓ 5M price < EMA20 < EMA50 (${lastClose5m.toFixed(2)} < ${EMA20.toFixed(2)} < ${EMA50.toFixed(2)})`);

      // Bounce filter: if price rallied >0.8% in the last 3 candles, it's a corrective
      // bounce — entering SHORT here has high adverse-excursion risk (as seen March 30).
      const last3Candles = candles5m.slice(-3);
      const bounceOpen = last3Candles[0].open;
      const bounceHigh = Math.max(...last3Candles.map(c => c.high));
      const bouncePct = ((bounceHigh - bounceOpen) / bounceOpen) * 100;
      const BOUNCE_THRESHOLD_PCT = 0.8;
      if (bouncePct > BOUNCE_THRESHOLD_PCT) {
        shortReasons.push(
          `⛔ SHORT bounce filter: last 3 candles rallied ${bouncePct.toFixed(2)}% > ${BOUNCE_THRESHOLD_PCT}% — skip to avoid shorting into corrective bounce`
        );
        // Do not add to candidates — skip this SHORT setup
      } else {

      // RSI14 between 35 and 65
      if (RSI14 >= 35 && RSI14 <= 65) {
        alcanzo('rsi_5m');
        shortReasons.push(`✓ RSI14=${RSI14.toFixed(1)} in SHORT zone (35-65)`);
        shortReasons.push(`✓ Swing high: ${lastSwingHigh5m.price.toFixed(2)}, Swing low: ${lastSwingLow5m.price.toFixed(2)}`);

        // Calculate SHORT levels
        const entryPrice = lastSwingLow5m.price; // Break below swing low
        const stopPrice = lastSwingHigh5m.price; // Stop at swing high
        const risk = stopPrice - entryPrice;
        const MIN_RISK_PCT = 0.0050; // Mínimo 0.50% distancia entry→stop — swings ajustados (<0.50%) son propensos a stop-hunts
        const MAX_RISK_PCT = 0.015;  // Máximo 1.5% distancia entry→stop — evita SL demasiado amplios

        if (risk > 0 && risk / entryPrice >= MIN_RISK_PCT && risk / entryPrice <= MAX_RISK_PCT) {
          alcanzo('riesgo_5m');
          const tp1 = entryPrice - tp1MultR * risk; // ver el comentario del lado LONG
          const tp2 = entryPrice - 2.0 * risk;

          shortReasons.push(`Risk: ${risk.toFixed(2)} (${((risk / entryPrice) * 100).toFixed(2)}%)`);

          // Trigger (volume-confirmed)
          let triggered = lastClose5m <= entryPrice;
          if (triggered) {
            const volWindow = candles5m.slice(-21, -1).map(c => c.volume);
            const avgVol = volWindow.reduce((a, b) => a + b, 0) / volWindow.length;
            const triggerVol = candles5m[candles5m.length - 1].volume;
            if (triggerVol < avgVol * 1.2) {
              shortReasons.push(`⚠ Trigger sin volumen: ${triggerVol.toFixed(0)} < ${(avgVol * 1.2).toFixed(0)} (1.2x avg) — degradando a WAITING`);
              triggered = false;
            } else {
              shortReasons.push(`✓ Volume confirmation: ${triggerVol.toFixed(0)} >= ${(avgVol * 1.2).toFixed(0)} (1.2x avg)`);
            }
          }
          const state: 'WAITING' | 'TRIGGERED' = triggered ? 'TRIGGERED' : 'WAITING';
          const expiresAt = triggered ? undefined : new Date(now.getTime() + minutosHastaVencer * 60 * 1000).toISOString();
          
          if (triggered) {
            shortReasons.push('✓ TRIGGERED: price broke below entry level');
          } else {
            shortReasons.push('⏳ WAITING: price has not broken below entry yet');
            shortReasons.push('⏱ Expires in 45m');
          }

          // Scoring
          let score = 60;
          // Weekly alignment: BEAR = +8 bonus, NEUTRAL = 0 (no bias), BULL = -8 penalty
          if (weeklyAlignedShort) {
            score += 8;
            shortReasons.push('+8 pts: weekly BEAR alineado');
          } else if (weeklyRegime === 'BULL') {
            score -= 8;
            shortReasons.push('-8 pts: weekly BULL (contra-tendencia)');
          } else {
            shortReasons.push('0 pts: weekly NEUTRAL (sin bonus ni penalización)');
          }
          if (trend4h.adx4h >= 25) {
            score += 10;
            shortReasons.push('+10 pts: Strong ADX');
          }
          if (RSI14 >= 60 && RSI14 <= 65) {
            score += 5;
            shortReasons.push('+5 pts: RSI in optimal range');
          }
          if (adxRising) {
            score += 5;
            shortReasons.push('+5 pts: ADX 5m rising (momentum acelerando)');
          }
          if (triggered) {
            score += 10;
            shortReasons.push('+10 pts: Entry triggered');
          }
          score = Math.min(Math.max(score, 40), 85);

          candidates.push({
            symbol,
            timeframe: timeframe as Signal['timeframe'],
            strategy: 'SCALP_5M',
            direction: 'SHORT',
            // (bounce filter passed)
            score,
            entryText: triggered 
              ? `TRIGGERED: break below ${entryPrice.toFixed(2)}` 
              : `WAITING: break below ${entryPrice.toFixed(2)}`,
            stopText: `Stop: ${stopPrice.toFixed(2)}`,
            // La etiqueta sale del multiplicador y no es fija: con TP1 en 1.5R decia
            // "(1R)" y el mensaje de Telegram afirmaba algo falso sobre el plan.
            tpText: [`TP1: ${tp1.toFixed(2)} (${tp1MultR}R)`, `TP2: ${tp2.toFixed(2)} (2R)`],
            regime: weeklyRegime,
            adx: trend4h.adx4h,
            updatedAt: now.toISOString(),
            reasons: shortReasons,
            entryPrice,
            stopPrice,
            takeProfits: [tp1, tp2],
            risk,
            state,
            expiresAt,
          });
        }
      }
      } // end bounce filter else
    }
  }

  if (candidates.length === 0) {
    // La etapa que sigue a la última alcanzada es la que falló. Con -1 (nada
    // alcanzado) da 'gate_4h', que es correcto: no pasó ni el filtro de 4H.
    const fallo = ETAPAS[etapaMasLejana + 1] ?? 'construccion';
    return sinSenal(`sin_setup_5m (falló en ${fallo})`);
  }

  candidates.sort((a, b) => b.score - a.score);
  return conSenal(candidates[0]);
}
