/**
 * Swing detection helpers (simple fractal-like approach)
 */

import type { Candle } from '@/lib/types/trading';

export interface SwingPoint {
  index: number;
  time: number;
  price: number;
}

/**
 * Find all swing highs in the candle array
 * A swing high at index i exists if high[i] > all highs in [i-left..i-1] and [i+1..i+right]
 */
export function findSwingHighs(
  candles: Candle[],
  left: number = 1,
  right: number = 1
): SwingPoint[] {
  if (!Array.isArray(candles)) {
    throw new Error('findSwingHighs: candles must be an array');
  }
  if (left < 1 || right < 1) {
    throw new Error('findSwingHighs: left and right must be >= 1');
  }
  if (candles.length < left + right + 1) {
    return []; // Not enough candles to detect swings
  }

  const swingHighs: SwingPoint[] = [];

  for (let i = left; i < candles.length - right; i++) {
    const currentHigh = candles[i].high;
    let isSwingHigh = true;

    // Check left window [i-left..i-1]
    for (let j = i - left; j < i; j++) {
      if (candles[j].high >= currentHigh) {
        isSwingHigh = false;
        break;
      }
    }

    if (!isSwingHigh) continue;

    // Check right window [i+1..i+right]
    for (let j = i + 1; j <= i + right; j++) {
      if (candles[j].high >= currentHigh) {
        isSwingHigh = false;
        break;
      }
    }

    if (isSwingHigh) {
      swingHighs.push({
        index: i,
        time: candles[i].time,
        price: currentHigh,
      });
    }
  }

  return swingHighs;
}

/**
 * Find all swing lows in the candle array
 * A swing low at index i exists if low[i] < all lows in [i-left..i-1] and [i+1..i+right]
 */
export function findSwingLows(
  candles: Candle[],
  left: number = 1,
  right: number = 1
): SwingPoint[] {
  if (!Array.isArray(candles)) {
    throw new Error('findSwingLows: candles must be an array');
  }
  if (left < 1 || right < 1) {
    throw new Error('findSwingLows: left and right must be >= 1');
  }
  if (candles.length < left + right + 1) {
    return []; // Not enough candles to detect swings
  }

  const swingLows: SwingPoint[] = [];

  for (let i = left; i < candles.length - right; i++) {
    const currentLow = candles[i].low;
    let isSwingLow = true;

    // Check left window [i-left..i-1]
    for (let j = i - left; j < i; j++) {
      if (candles[j].low <= currentLow) {
        isSwingLow = false;
        break;
      }
    }

    if (!isSwingLow) continue;

    // Check right window [i+1..i+right]
    for (let j = i + 1; j <= i + right; j++) {
      if (candles[j].low <= currentLow) {
        isSwingLow = false;
        break;
      }
    }

    if (isSwingLow) {
      swingLows.push({
        index: i,
        time: candles[i].time,
        price: currentLow,
      });
    }
  }

  return swingLows;
}

/**
 * Get the most recent swing high within the lookback window
 */
export function getLastSwingHigh(
  candles: Candle[],
  lookback: number = 80
): SwingPoint | null {
  if (!Array.isArray(candles)) {
    throw new Error('getLastSwingHigh: candles must be an array');
  }
  if (lookback < 3) {
    throw new Error('getLastSwingHigh: lookback must be >= 3');
  }

  // Create a slice of the last lookback candles
  const startIdx = Math.max(0, candles.length - lookback);
  const recentCandles = candles.slice(startIdx);

  // Find all swing highs in this window
  const swingHighs = findSwingHighs(recentCandles, 1, 1);

  if (swingHighs.length === 0) {
    return null;
  }

  // Get the most recent swing high
  const lastSwing = swingHighs[swingHighs.length - 1];

  // Adjust index to match original array
  return {
    index: startIdx + lastSwing.index,
    time: lastSwing.time,
    price: lastSwing.price,
  };
}

/**
 * Get the most recent swing low within the lookback window
 */
export function getLastSwingLow(
  candles: Candle[],
  lookback: number = 80
): SwingPoint | null {
  if (!Array.isArray(candles)) {
    throw new Error('getLastSwingLow: candles must be an array');
  }
  if (lookback < 3) {
    throw new Error('getLastSwingLow: lookback must be >= 3');
  }

  // Create a slice of the last lookback candles
  const startIdx = Math.max(0, candles.length - lookback);
  const recentCandles = candles.slice(startIdx);

  // Find all swing lows in this window
  const swingLows = findSwingLows(recentCandles, 1, 1);

  if (swingLows.length === 0) {
    return null;
  }

  // Get the most recent swing low
  const lastSwing = swingLows[swingLows.length - 1];

  // Adjust index to match original array
  return {
    index: startIdx + lastSwing.index,
    time: lastSwing.time,
    price: lastSwing.price,
  };
}
