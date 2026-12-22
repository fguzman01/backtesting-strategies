import type { StrategyId } from '@/config/strategies';
// 15m se agrega el 2026-09-10 para SCALP_15M. Faltaba en el tipo Y en la
// fachada de velas, asi que produccion no podia siquiera PEDIR esas velas — el
// backtest si podia porque lee de disco sin pasar por ahi. Ese desnivel entre
// lo que se puede medir y lo que se puede operar es facil de no ver.
export type Timeframe = "1m" | "5m" | "15m" | "30m" | "1h" | "4h" | "12h" | "1d" | "1w";

export type Direction = "LONG" | "SHORT" | "NONE";

export type Regime = "BULL" | "BEAR" | "NEUTRAL";

export interface Candle {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface IndicatorSnapshot {
  EMA20: number;
  EMA50: number;
  EMA200: number;
  RSI14: number;
  ADX14: number;
  STOCH_K: number;
  STOCH_D: number;
  MOMENTUM: number;
}

export interface Signal {
  id?: number; // Database ID for tracking signal lifecycle
  symbol: string;
  timeframe: Timeframe;
  /**
   * Del registro, no una lista escrita a mano. Era la TERCERA copia de la
   * misma union —tipo, contexto del pipeline y aca— y cada una tenia que
   * acordarse de crecer. config/strategies.ts no importa nada, asi que no hay
   * ciclo.
   */
  strategy?: StrategyId;
  direction: Direction;
  score: number; // 0-100
  entryText: string;
  stopText: string;
  tpText: string[];
  regime: Regime;
  adx: number;
  updatedAt: string; // ISO string
  reasons: string[];
  // Optional numeric fields for bot/programmatic use
  entryPrice?: number;
  stopPrice?: number;
  takeProfits?: number[];
  risk?: number;
  // Signal lifecycle state
  state?: 'WAITING' | 'TRIGGERED' | 'EXPIRED' | 'INVALIDATED' | 'APPROACHING' | 'REPLACED'; // REPLACED: when a newer plan supersedes this one
  expiresAt?: string; // ISO string - when signal expires (especially for WAITING scalps)
  // APPROACHING tracking
  approachingAt?: string; // ISO string - when signal first approached entry
  approachingNotifiedAt?: string; // ISO string - when APPROACHING alert was sent
  approachingDistancePct?: number; // Distance % to entry when approaching
  // TRIGGERED tracking
  triggeredAt?: string; // ISO string - when signal state became TRIGGERED
  finalOutcome?: 'HIT_SL' | 'HIT_TP1' | 'HIT_TP2' | 'HIT_TIMEOUT' | 'EXPIRED'; // Final result after TRIGGERED
  finalOutcomeAt?: string; // ISO string - when final outcome was reached
  // State history tracking
  stateHistory?: string | Array<{ state: string; timestamp: string }>; // Complete state transition log
}
