/**
 * Resultado de evaluar una estrategia sobre un conjunto de velas.
 *
 * Existe para separar DECIDIR de BUSCAR DATOS. Hasta ahora cada motor pedía sus
 * propias velas por dentro (`await getCandles(...)`), y un motor que busca sus
 * datos solo no se puede rebobinar: no hay forma de preguntarle qué habría
 * hecho el 14 de marzo.
 *
 * La alternativa era reimplementar los gates dentro del backtest, que es lo que
 * ya hace `strategyViability.ts` — y su propio comentario admite la
 * consecuencia: "replica los gates... pero no la construcción final de la
 * señal. La última etapa es cota superior". Con dos implementaciones de las
 * mismas reglas, cada cambio futuro en un motor deja al backtest respondiendo
 * por un primo del bot en vez de por el bot. Acá el motor en vivo y el backtest
 * llaman LA MISMA función.
 *
 * `reason` sólo viaja cuando no hubo señal, y es el mismo string que se
 * registra en los diagnósticos: el embudo del backtest y el contador en vivo no
 * pueden discrepar porque salen de la misma fuente.
 */

import type { Signal } from '@/lib/types/trading';

export interface EvaluationResult {
  signal: Signal | null;
  /** Motivo del rechazo. Presente si y sólo si `signal` es null. */
  reason?: string;
}

/** Azúcar para los returns de rechazo, que son la mayoría en cualquier motor. */
export function sinSenal(reason: string): EvaluationResult {
  return { signal: null, reason };
}

export function conSenal(signal: Signal): EvaluationResult {
  return { signal };
}
