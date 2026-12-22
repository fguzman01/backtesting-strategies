/**
 * Calculate RSI (Relative Strength Index) using Wilder's smoothing
 */

/**
 * RSI using Wilder's smoothing method
 * Returns an array of same length as input with NaN for indices where not enough data
 */
export function rsi(values: number[], period: number = 14): number[] {
  if (!Array.isArray(values)) {
    throw new Error('rsi: values must be an array');
  }
  if (period < 1) {
    throw new Error('rsi: period must be >= 1');
  }
  if (!Number.isInteger(period)) {
    throw new Error('rsi: period must be an integer');
  }
  if (values.length < period + 1) {
    return values.map(() => NaN);
  }

  const result: number[] = [];

  // Calculate price changes
  const changes: number[] = [];
  for (let i = 1; i < values.length; i++) {
    changes.push(values[i] - values[i - 1]);
  }

  // Separate gains and losses
  const gains: number[] = changes.map(change => change > 0 ? change : 0);
  const losses: number[] = changes.map(change => change < 0 ? Math.abs(change) : 0);

  // First value is NaN (no change yet)
  result.push(NaN);

  // Calculate initial average gain and loss using SMA
  let avgGain = 0;
  let avgLoss = 0;
  for (let i = 0; i < period; i++) {
    avgGain += gains[i];
    avgLoss += losses[i];
  }
  avgGain /= period;
  avgLoss /= period;

  // Fill with NaN until we have enough data
  for (let i = 1; i < period; i++) {
    result.push(NaN);
  }

  // Calculate first RSI value
  let rsiValue: number;
  if (avgLoss === 0) {
    rsiValue = 100;
  } else if (avgGain === 0) {
    rsiValue = 0;
  } else {
    const rs = avgGain / avgLoss;
    rsiValue = 100 - (100 / (1 + rs));
  }
  result.push(rsiValue);

  // Calculate RSI for remaining values using Wilder's smoothing
  for (let i = period; i < changes.length; i++) {
    avgGain = (avgGain * (period - 1) + gains[i]) / period;
    avgLoss = (avgLoss * (period - 1) + losses[i]) / period;

    if (avgLoss === 0) {
      rsiValue = 100;
    } else if (avgGain === 0) {
      rsiValue = 0;
    } else {
      const rs = avgGain / avgLoss;
      rsiValue = 100 - (100 / (1 + rs));
    }
    result.push(rsiValue);
  }

  return result;
}
