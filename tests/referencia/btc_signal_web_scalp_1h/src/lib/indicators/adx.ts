/**
 * ADX (Average Directional Index) using Wilder's method
 */

export interface ADXResult {
  adx: number[];
  plusDI: number[];
  minusDI: number[];
}

/**
 * Calculate ADX (Average Directional Index) using Wilder's smoothing method
 */
export function adx(
  highs: number[],
  lows: number[],
  closes: number[],
  period: number = 14
): ADXResult {
  if (!Array.isArray(highs) || !Array.isArray(lows) || !Array.isArray(closes)) {
    throw new Error('adx: highs, lows, and closes must be arrays');
  }
  if (highs.length !== lows.length || highs.length !== closes.length) {
    throw new Error('adx: highs, lows, and closes must have the same length');
  }
  if (period < 1) {
    throw new Error('adx: period must be >= 1');
  }
  if (!Number.isInteger(period)) {
    throw new Error('adx: period must be an integer');
  }

  const length = closes.length;
  const tr: number[] = [];
  const plusDM: number[] = [];
  const minusDM: number[] = [];

  // First value is NaN (need previous close for TR)
  tr.push(NaN);
  plusDM.push(NaN);
  minusDM.push(NaN);

  // Calculate TR, +DM, -DM
  for (let i = 1; i < length; i++) {
    // True Range
    const high = highs[i];
    const low = lows[i];
    const prevClose = closes[i - 1];
    const trValue = Math.max(
      high - low,
      Math.abs(high - prevClose),
      Math.abs(low - prevClose)
    );
    tr.push(trValue);

    // Directional Movement
    const upMove = high - highs[i - 1];
    const downMove = lows[i - 1] - low;

    if (upMove > downMove && upMove > 0) {
      plusDM.push(upMove);
      minusDM.push(0);
    } else if (downMove > upMove && downMove > 0) {
      plusDM.push(0);
      minusDM.push(downMove);
    } else {
      plusDM.push(0);
      minusDM.push(0);
    }
  }

  // Initialize result arrays
  const smoothedTR: number[] = new Array(length).fill(NaN);
  const smoothedPlusDM: number[] = new Array(length).fill(NaN);
  const smoothedMinusDM: number[] = new Array(length).fill(NaN);
  const plusDI: number[] = new Array(length).fill(NaN);
  const minusDI: number[] = new Array(length).fill(NaN);
  const dx: number[] = new Array(length).fill(NaN);
  const adxValues: number[] = new Array(length).fill(NaN);

  // Need at least period+1 bars to calculate initial smoothed values
  if (length <= period) {
    return { adx: adxValues, plusDI, minusDI };
  }

  // Calculate initial smoothed values using SMA
  let sumTR = 0;
  let sumPlusDM = 0;
  let sumMinusDM = 0;

  for (let i = 1; i <= period; i++) {
    sumTR += tr[i];
    sumPlusDM += plusDM[i];
    sumMinusDM += minusDM[i];
  }

  smoothedTR[period] = sumTR;
  smoothedPlusDM[period] = sumPlusDM;
  smoothedMinusDM[period] = sumMinusDM;

  // Apply Wilder smoothing for remaining values
  for (let i = period + 1; i < length; i++) {
    smoothedTR[i] = smoothedTR[i - 1] - (smoothedTR[i - 1] / period) + tr[i];
    smoothedPlusDM[i] = smoothedPlusDM[i - 1] - (smoothedPlusDM[i - 1] / period) + plusDM[i];
    smoothedMinusDM[i] = smoothedMinusDM[i - 1] - (smoothedMinusDM[i - 1] / period) + minusDM[i];
  }

  // Calculate +DI, -DI, and DX
  for (let i = period; i < length; i++) {
    if (smoothedTR[i] === 0) {
      plusDI[i] = 0;
      minusDI[i] = 0;
      dx[i] = 0;
    } else {
      plusDI[i] = 100 * (smoothedPlusDM[i] / smoothedTR[i]);
      minusDI[i] = 100 * (smoothedMinusDM[i] / smoothedTR[i]);

      const diSum = plusDI[i] + minusDI[i];
      if (diSum === 0) {
        dx[i] = 0;
      } else {
        dx[i] = 100 * (Math.abs(plusDI[i] - minusDI[i]) / diSum);
      }
    }
  }

  // Calculate ADX (Wilder smoothing of DX)
  // Need at least 2*period-1 bars for first ADX value
  const adxStartIndex = period + period - 1;
  if (length <= adxStartIndex) {
    return { adx: adxValues, plusDI, minusDI };
  }

  // Initial ADX using SMA of DX
  let sumDX = 0;
  for (let i = period; i < adxStartIndex; i++) {
    sumDX += dx[i];
  }
  adxValues[adxStartIndex] = sumDX / period;

  // Apply Wilder smoothing to ADX
  for (let i = adxStartIndex + 1; i < length; i++) {
    adxValues[i] = (adxValues[i - 1] * (period - 1) + dx[i]) / period;
  }

  return {
    adx: adxValues,
    plusDI,
    minusDI,
  };
}
