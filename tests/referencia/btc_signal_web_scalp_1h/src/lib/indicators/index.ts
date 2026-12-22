/**
 * Indicator snapshot builder
 */

import type { Candle, IndicatorSnapshot } from '@/lib/types/trading';
import { ema } from './math';
import { rsi } from './rsi';
import { adx } from './adx';
import { stoch } from './stoch';
import { momentum } from './momentum';

/**
 * Build indicator snapshot for the last candle
 * Computes all technical indicators and returns values for the most recent candle
 */
export function buildIndicatorSnapshot(candles: Candle[]): IndicatorSnapshot {
  if (!Array.isArray(candles) || candles.length === 0) {
    throw new Error('buildIndicatorSnapshot: candles must be a non-empty array');
  }

  // Extract price arrays
  const closes = candles.map(c => c.close);
  const highs = candles.map(c => c.high);
  const lows = candles.map(c => c.low);

  // Compute EMAs
  const ema20 = ema(closes, 20);
  const ema50 = ema(closes, 50);
  const ema200 = ema(closes, 200);

  // Compute RSI
  const rsi14 = rsi(closes, 14);

  // Compute ADX and directional indicators
  const adxResult = adx(highs, lows, closes, 14);

  // Compute Stochastic
  const stochResult = stoch(highs, lows, closes, 14, 3, 3);

  // Compute Momentum
  const momentumValues = momentum(closes, 10);

  // Get last index
  const lastIdx = candles.length - 1;

  // Return snapshot for the last candle
  return {
    EMA20: ema20[lastIdx],
    EMA50: ema50[lastIdx],
    EMA200: ema200[lastIdx],
    RSI14: rsi14[lastIdx],
    ADX14: adxResult.adx[lastIdx],
    STOCH_K: stochResult.k[lastIdx],
    STOCH_D: stochResult.d[lastIdx],
    MOMENTUM: momentumValues[lastIdx],
  };
}

// Re-export individual indicators
export { ema, sma } from './math';
export { rsi } from './rsi';
export { adx } from './adx';
export { stoch } from './stoch';
export { momentum, roc } from './momentum';
