/**
 * Mathematical utilities for technical indicators
 */

/**
 * Calculate Simple Moving Average (SMA)
 * Returns an array of same length as input with NaN for indices where not enough data
 */
export function sma(values: number[], period: number): number[] {
  if (!Array.isArray(values)) {
    throw new Error('sma: values must be an array');
  }
  if (period < 1) {
    throw new Error('sma: period must be >= 1');
  }
  if (!Number.isInteger(period)) {
    throw new Error('sma: period must be an integer');
  }

  const result: number[] = [];

  for (let i = 0; i < values.length; i++) {
    if (i < period - 1) {
      result.push(NaN);
    } else {
      const slice = values.slice(i - period + 1, i + 1);
      const sum = slice.reduce((acc, val) => acc + val, 0);
      result.push(sum / period);
    }
  }

  return result;
}

/**
 * Calculate Exponential Moving Average (EMA)
 * Returns an array of same length as input with NaN for indices where not enough data
 * Uses standard smoothing k=2/(period+1)
 * Seeds at index period-1 using SMA of first period values
 */
export function ema(values: number[], period: number): number[] {
  if (!Array.isArray(values)) {
    throw new Error('ema: values must be an array');
  }
  if (period < 1) {
    throw new Error('ema: period must be >= 1');
  }
  if (!Number.isInteger(period)) {
    throw new Error('ema: period must be an integer');
  }
  if (values.length < period) {
    return values.map(() => NaN);
  }

  const k = 2 / (period + 1);
  const result: number[] = [];

  // Fill with NaN until we have enough data
  for (let i = 0; i < period - 1; i++) {
    result.push(NaN);
  }

  // Seed with SMA at index period-1
  const firstSlice = values.slice(0, period);
  const seed = firstSlice.reduce((acc, val) => acc + val, 0) / period;
  result.push(seed);

  // Calculate EMA for remaining values
  let prevEma = seed;
  for (let i = period; i < values.length; i++) {
    const currentEma = values[i] * k + prevEma * (1 - k);
    result.push(currentEma);
    prevEma = currentEma;
  }

  return result;
}

/**
 * Calculate standard deviation
 */
export function standardDeviation(values: number[]): number {
  const mean = values.reduce((acc, val) => acc + val, 0) / values.length;
  const squaredDiffs = values.map(val => Math.pow(val - mean, 2));
  const variance = squaredDiffs.reduce((acc, val) => acc + val, 0) / values.length;
  return Math.sqrt(variance);
}

/**
 * Find maximum value in array
 */
export function max(values: number[]): number {
  return Math.max(...values);
}

/**
 * Find minimum value in array
 */
export function min(values: number[]): number {
  return Math.min(...values);
}
