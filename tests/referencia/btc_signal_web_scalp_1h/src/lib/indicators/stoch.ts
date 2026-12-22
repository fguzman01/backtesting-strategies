/**
 * Stochastic Oscillator implementation
 */

import { sma } from './math';

export interface StochResult {
  k: number[];
  d: number[];
}

/**
 * Calculate Stochastic Oscillator
 * Returns %K and %D lines
 */
export function stoch(
  highs: number[],
  lows: number[],
  closes: number[],
  kPeriod: number = 14,
  dPeriod: number = 3,
  smoothK: number = 3
): StochResult {
  if (!Array.isArray(highs) || !Array.isArray(lows) || !Array.isArray(closes)) {
    throw new Error('stoch: highs, lows, and closes must be arrays');
  }
  if (highs.length !== lows.length || highs.length !== closes.length) {
    throw new Error('stoch: highs, lows, and closes must have the same length');
  }
  if (kPeriod < 1 || dPeriod < 1 || smoothK < 1) {
    throw new Error('stoch: periods must be >= 1');
  }

  const length = closes.length;
  const rawK: number[] = [];

  // Calculate raw %K
  for (let i = 0; i < length; i++) {
    if (i < kPeriod - 1) {
      rawK.push(NaN);
    } else {
      // Find highest high and lowest low over kPeriod
      let highestHigh = -Infinity;
      let lowestLow = Infinity;
      
      for (let j = i - kPeriod + 1; j <= i; j++) {
        if (highs[j] > highestHigh) highestHigh = highs[j];
        if (lows[j] < lowestLow) lowestLow = lows[j];
      }

      const range = highestHigh - lowestLow;
      
      // Handle divide-by-zero (when range is 0)
      if (range === 0) {
        rawK.push(50); // Neutral value
      } else {
        const k = ((closes[i] - lowestLow) / range) * 100;
        rawK.push(k);
      }
    }
  }

  // Smooth %K with SMA
  const smoothedK = sma(rawK, smoothK);

  // Calculate %D as SMA of smoothed %K
  const d = sma(smoothedK, dPeriod);

  return {
    k: smoothedK,
    d: d,
  };
}
