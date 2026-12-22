/**
 * Momentum and Rate of Change (ROC) indicators
 */

/**
 * Calculate Momentum indicator
 * Momentum = values[i] - values[i-period]
 * Returns an array of same length as input with NaN for indices where not enough data
 */
export function momentum(values: number[], period: number = 10): number[] {
  if (!Array.isArray(values)) {
    throw new Error('momentum: values must be an array');
  }
  if (period < 1) {
    throw new Error('momentum: period must be >= 1');
  }
  if (!Number.isInteger(period)) {
    throw new Error('momentum: period must be an integer');
  }

  const result: number[] = [];

  for (let i = 0; i < values.length; i++) {
    if (i < period) {
      result.push(NaN);
    } else {
      result.push(values[i] - values[i - period]);
    }
  }

  return result;
}

/**
 * Calculate Rate of Change (ROC) indicator
 * ROC = ((values[i] / values[i-period]) - 1) * 100
 * Returns an array of same length as input with NaN for indices where not enough data
 */
export function roc(values: number[], period: number = 10): number[] {
  if (!Array.isArray(values)) {
    throw new Error('roc: values must be an array');
  }
  if (period < 1) {
    throw new Error('roc: period must be >= 1');
  }
  if (!Number.isInteger(period)) {
    throw new Error('roc: period must be an integer');
  }

  const result: number[] = [];

  for (let i = 0; i < values.length; i++) {
    if (i < period) {
      result.push(NaN);
    } else {
      const prevValue = values[i - period];
      if (prevValue === 0) {
        result.push(NaN); // Avoid division by zero
      } else {
        result.push(((values[i] / prevValue) - 1) * 100);
      }
    }
  }

  return result;
}
