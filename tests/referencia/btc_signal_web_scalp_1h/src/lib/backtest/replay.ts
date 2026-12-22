/**
 * Recorre la historia hacia adelante preguntándole al motor, en cada vela, qué
 * habría decidido viendo SÓLO el pasado.
 *
 * ── La regla que hace válido a un backtest ───────────────────────────────────
 * El evaluador recibe un índice y arma su ventana con `velasHasta(i)`, que
 * corta en `i` inclusive. Ninguna vela posterior entra en la decisión. La
 * simulación de salida arranca en `i + 1`. Si esa frontera se rompe, todo lo
 * demás da igual: el resultado sería una profecía, no una prueba.
 *
 * ── Por qué la ventana tiene tamaño fijo ─────────────────────────────────────
 * `velasHasta` devuelve como mucho `ventana` velas, y ese número debe ser el
 * MISMO que el motor pide en vivo (300 para 5m en PULLBACK, 260 diarias en
 * SWING_1D). No es una optimización: la EMA200 con semilla SMA da un valor
 * distinto según cuántas velas se le pasen — el mismo defecto que acabó
 * decidiendo la dirección de un grid. Un backtest con más historia que la que
 * el motor recibe en producción mide otra estrategia.
 */

import type { Candle, Signal } from '@/lib/types/trading';
import type { ConfigDeReplay, ParDeModelos, TradeSimulado } from './types';
import { simularSalida } from './outcome';

export interface ResultadoDeReplay {
  /** Trades resueltos, en los dos modelos de llenado. */
  trades: ParDeModelos[];
  /** Cuántas veces se evaluó de verdad (descontando las velas salteadas). */
  evaluaciones: number;
  /** Motivos de rechazo del motor, con su conteo. El embudo. */
  motivos: Record<string, number>;
  /** Señales que no traían niveles simulables. */
  senalesSinNiveles: number;
  /** Velas salteadas por tener una posición abierta o por cooldown. */
  salteadasPorPosicionAbierta: number;
  salteadasPorCooldown: number;
  desde: string | null;
  hasta: string | null;
}

/**
 * Ventana que ve el motor en la vela `i`: las últimas `ventana` velas hasta `i`
 * inclusive. Es la función que garantiza que no haya lookahead.
 */
export function velasHasta(serie: Candle[], i: number, ventana: number): Candle[] {
  const desde = Math.max(0, i - ventana + 1);
  return serie.slice(desde, i + 1);
}

/** Primer índice de `serie` cuya vela abre en o después de `tiempoMs`. */
function indiceDesdeTiempo(serie: Candle[], tiempoMs: number): number {
  let lo = 0;
  let hi = serie.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    const vela = serie[mid];
    if (vela && vela.time < tiempoMs) lo = mid + 1;
    else hi = mid;
  }
  return lo;
}

/**
 * Cooldowns del paper bot tras cerrar, en minutos y por motivo de cierre.
 *
 * Replica la validación 2.65 de paperBot.ts, que hasta hoy el backtest no
 * modelaba — era la única vía conocida por la que el resultado real podía
 * diferir del simulado, y estaba anotada como tal desde el 2026-09-09.
 *
 * No basta con esperar N minutos: el bot sólo bloquea si la señal nueva es de la
 * MISMA dirección y su entry cae dentro del ±0.5% del que acaba de cerrar. Una
 * señal en la dirección contraria, o en otra zona de precio, entra igual. Modelar
 * sólo el tiempo bloquearía operaciones que en vivo sí se toman.
 */
export const COOLDOWN_POR_MOTIVO_MIN: Record<string, number> = {
  SL: 30,
  SL_AFTER_TP1: 20,
  TIMEOUT: 30,
};

/** Tolerancia de zona del cooldown: ±0.5% del entry, igual que el bot. */
const COOLDOWN_TOLERANCIA_PCT = 0.005;

export function replay(cfg: ConfigDeReplay): ResultadoDeReplay {
  if (cfg.esperaComoElBot) return replayConEspera(cfg);
  const { decision, desdeIndice, evaluar, outcome, minScore } = cfg;
  const salida = cfg.salida ?? decision;
  const unaPosicionALaVez = cfg.unaPosicionALaVez ?? true;
  const cooldownVelas = cfg.cooldownVelas ?? 0;

  const trades: ParDeModelos[] = [];
  const motivos: Record<string, number> = {};
  let evaluaciones = 0;
  let senalesSinNiveles = 0;
  let salteadasPorPosicionAbierta = 0;
  let salteadasPorCooldown = 0;

  /** Momento hasta el que hay una posición viva; nada se evalúa antes. */
  let ocupadoHastaMs = 0;
  /** Momento hasta el que corre el cooldown posterior a un cierre. */
  let cooldownHastaMs = 0;
  /**
   * El último cierre, para el cooldown por motivo. Guarda dirección y entry
   * porque el bloqueo depende de los dos, no sólo del reloj.
   */
  let ultimoCierre: { hastaMs: number; direction: string; entry: number; motivo: string } | null = null;
  let salteadasPorCooldownMotivo = 0;

  for (let i = desdeIndice; i < decision.length - 1; i++) {
    const vela = decision[i];
    if (!vela) continue;

    if (unaPosicionALaVez && vela.time < ocupadoHastaMs) {
      salteadasPorPosicionAbierta++;
      continue;
    }
    if (vela.time < cooldownHastaMs) {
      salteadasPorCooldown++;
      continue;
    }

    evaluaciones++;
    const resultado = evaluar(i);

    if (!resultado.signal) {
      const motivo = resultado.reason ?? 'motivo_desconocido';
      motivos[motivo] = (motivos[motivo] ?? 0) + 1;
      continue;
    }

    // Compuerta de score. El motor EMITE la señal, pero el bot sólo abre
    // posición por encima de `minScoreForPaperBot` (paperBot.ts:180). Sin esto
    // el backtest opera una población que el bot nunca tocó: en BTC a un año,
    // 506 de 694 trades —el 73%— eran señales descartadas, y arrastraban el
    // promedio de +0.058R neto a -0.073R. Es la diferencia entre "la estrategia
    // pierde plata" y "la estrategia gana poco", que no es un matiz.
    const scoreAlAbrir = resultado.signal.state === 'WAITING' && cfg.bonoAlDisparo
      ? Math.min(resultado.signal.score + cfg.bonoAlDisparo, 85)
      : resultado.signal.score;
    if (minScore !== undefined && scoreAlAbrir < minScore) {
      motivos[`score_bajo (< ${minScore})`] = (motivos[`score_bajo (< ${minScore})`] ?? 0) + 1;
      continue;
    }

    // Cooldown por motivo de cierre (validación 2.65 del paper bot). Va ACÁ y no
    // antes de evaluar porque necesita la dirección y el entry de la señal: el bot
    // bloquea sólo en la misma dirección y dentro del ±0.5% del entry anterior.
    if (cfg.cooldownPorMotivo && ultimoCierre && vela.time < ultimoCierre.hastaMs) {
      const sig = resultado.signal;
      const mismaDir = sig.direction === ultimoCierre.direction;
      const entrySig = sig.entryPrice ?? 0;
      const cerca = ultimoCierre.entry > 0 && entrySig > 0
        && Math.abs(entrySig - ultimoCierre.entry) / ultimoCierre.entry <= COOLDOWN_TOLERANCIA_PCT;
      if (mismaDir && cerca) {
        salteadasPorCooldownMotivo++;
        const k = `cooldown_${ultimoCierre.motivo}`;
        motivos[k] = (motivos[k] ?? 0) + 1;
        continue;
      }
    }

    // La entrada es el cierre de ESTA vela, así que la resolución empieza en la
    // siguiente. Resolver dentro de la vela de entrada permitiría que el mismo
    // movimiento que generó la señal la cierre, que es lookahead disfrazado.
    const arranque = indiceDesdeTiempo(salida, vela.time) + 1;
    const futuras = salida.slice(arranque);
    const par = simularSalida(resultado.signal, futuras, outcome);

    if (!par) {
      senalesSinNiveles++;
      continue;
    }

    trades.push(par);

    // El bloqueo lo marca el modelo conservador: es el que cierra más tarde o
    // igual, así que usar el optimista dejaría reabrir antes de tiempo.
    const cierre = par.conservador.cerradoEn
      ? new Date(par.conservador.cerradoEn).getTime()
      : vela.time;
    ocupadoHastaMs = cierre;

    // El reloj del cooldown arranca al CERRAR, con los minutos que corresponden al
    // motivo. El modelo conservador manda, igual que para `ocupadoHastaMs`.
    if (cfg.cooldownPorMotivo) {
      const mot = par.conservador.motivo;
      const min = COOLDOWN_POR_MOTIVO_MIN[mot];
      if (min) {
        ultimoCierre = {
          hastaMs: cierre + min * 60_000,
          direction: resultado.signal.direction,
          entry: resultado.signal.entryPrice ?? 0,
          motivo: mot,
        };
      } else {
        ultimoCierre = null;
      }
    }

    if (cooldownVelas > 0) {
      const idxCierre = indiceDesdeTiempo(decision, cierre);
      const velaReapertura = decision[Math.min(idxCierre + cooldownVelas, decision.length - 1)];
      cooldownHastaMs = velaReapertura ? velaReapertura.time : cierre;
    }
  }

  const primera = decision[desdeIndice];
  const ultima = decision[decision.length - 1];

  return {
    trades,
    evaluaciones,
    motivos,
    senalesSinNiveles,
    salteadasPorPosicionAbierta,
    salteadasPorCooldown,
    desde: primera ? new Date(primera.time).toISOString() : null,
    hasta: ultima ? new Date(ultima.time).toISOString() : null,
  };
}

/** Aplana el par de modelos a la lista de un modelo. */
export function soloModelo(
  trades: ParDeModelos[],
  modelo: 'conservador' | 'optimista'
): TradeSimulado[] {
  return trades.map(t => t[modelo]);
}

/** Tolerancia del bot para "mismo setup" al refrescar una WAITING (signalPipeline.ts). */
const MISMO_SETUP_PCT = 0.005;

interface SenalEnEspera {
  signal: Signal;
  emitidaEn: number;
  entry: number;
  expiraMs: number;
  /** Próxima vela de `salida` a revisar en busca del disparo. */
  cursor: number;
}

/**
 * Replay que maneja las señales en ESPERA como el bot (2026-10-18).
 *
 * POR QUÉ: comparando la semana del 12-oct operación por operación, el paper tomó
 * 23 operaciones (+0.57R de media) que el backtest no. Varias habían esperado 6 a
 * 19 horas antes de disparar y en el backtest figuraban vencidas. El replay de
 * siempre trata una WAITING como una posición: bloquea el token hasta resolverla
 * (hasta 9 h si no dispara) y no vuelve a evaluar. El bot, en cambio:
 *
 *   - sigue corriendo el motor cada ciclo, haya o no una señal esperando;
 *   - si el motor emite el MISMO setup (entry a menos de 0.5%), refresca el
 *     vencimiento de la señal vieja y no crea otra (signalPipeline.ts);
 *   - si emite OTRO nivel, vence la vieja y guarda la nueva;
 *   - una WAITING por dirección: LONG y SHORT conviven;
 *   - al disparar, el paper valida recién AHÍ la posición abierta y el cooldown
 *     (rechazo estructural → la señal se abandona), y abre por la puerta 2.
 *
 * Lo que NO cambia: la compuerta de score se aplica al emitir (con el bono de
 * disparo), la resolución del trade es la misma `simularSalida`, y la fase de
 * confirmación sigue ocupando el token hasta confirmar o fallar.
 */
function replayConEspera(cfg: ConfigDeReplay): ResultadoDeReplay {
  const { decision, desdeIndice, evaluar, outcome, minScore } = cfg;
  const salida = cfg.salida ?? decision;

  const trades: ParDeModelos[] = [];
  const motivos: Record<string, number> = {};
  const contar = (k: string) => { motivos[k] = (motivos[k] ?? 0) + 1; };
  let evaluaciones = 0;
  let senalesSinNiveles = 0;
  let salteadasPorPosicionAbierta = 0;

  let ocupadoHastaMs = 0;
  let ultimoCierre: { hastaMs: number; direction: string; entry: number; motivo: string } | null = null;
  const enEspera: Partial<Record<string, SenalEnEspera>> = {};

  const enCooldown = (t: number, direction: string, entry: number): boolean => {
    if (!cfg.cooldownPorMotivo || !ultimoCierre || t >= ultimoCierre.hastaMs) return false;
    return direction === ultimoCierre.direction && ultimoCierre.entry > 0 && entry > 0
      && Math.abs(entry - ultimoCierre.entry) / ultimoCierre.entry <= COOLDOWN_TOLERANCIA_PCT;
  };

  const motivoCooldown = (): string => (ultimoCierre as { motivo: string } | null)?.motivo ?? '';

  /** Abre (simula) una señal emitida en `emitidaEn`; actualiza ocupación y cooldown. */
  const abrir = (signal: Signal, emitidaEn: number) => {
    const arranque = indiceDesdeTiempo(salida, emitidaEn) + 1;
    const par = simularSalida(signal, salida.slice(arranque), outcome);
    if (!par) { senalesSinNiveles++; return; }
    trades.push(par);
    const cierre = par.conservador.cerradoEn ? new Date(par.conservador.cerradoEn).getTime() : emitidaEn;
    ocupadoHastaMs = Math.max(ocupadoHastaMs, cierre);
    if (cfg.cooldownPorMotivo) {
      const min = COOLDOWN_POR_MOTIVO_MIN[par.conservador.motivo];
      ultimoCierre = min
        ? { hastaMs: cierre + min * 60_000, direction: signal.direction, entry: signal.entryPrice ?? 0, motivo: par.conservador.motivo }
        : null;
    }
  };

  /** Busca el disparo de las señales en espera hasta el instante `t`. */
  const revisarEspera = (t: number) => {
    const disparadas: Array<{ dir: string; en: number; s: SenalEnEspera }> = [];
    for (const dir of Object.keys(enEspera)) {
      const s = enEspera[dir];
      if (!s) continue;
      let disparo = -1;
      while (s.cursor < salida.length) {
        const v = salida[s.cursor]!;
        if (v.time > t || v.time > s.expiraMs) break;
        if (v.low <= s.entry && s.entry <= v.high) { disparo = v.time; break; }
        s.cursor++;
      }
      if (disparo >= 0) disparadas.push({ dir, en: disparo, s });
      else if (t > s.expiraMs) { delete enEspera[dir]; contar('espera_vencida'); }
    }
    for (const d of disparadas.sort((a, b) => a.en - b.en)) {
      delete enEspera[d.dir];
      if (d.en < ocupadoHastaMs) { contar('abandonada_posicion_abierta'); continue; }
      if (enCooldown(d.en, d.s.signal.direction, d.s.entry)) { contar(`abandonada_cooldown_${motivoCooldown()}`); continue; }
      abrir({ ...d.s.signal, expiresAt: new Date(d.s.expiraMs).toISOString() }, d.s.emitidaEn);
    }
  };

  for (let i = desdeIndice; i < decision.length - 1; i++) {
    const vela = decision[i];
    if (!vela) continue;
    revisarEspera(vela.time);

    evaluaciones++;
    const resultado = evaluar(i);
    if (!resultado.signal) { contar(resultado.reason ?? 'motivo_desconocido'); continue; }

    const sig = resultado.signal;
    const scoreAlAbrir = sig.state === 'WAITING' && cfg.bonoAlDisparo
      ? Math.min(sig.score + cfg.bonoAlDisparo, 85)
      : sig.score;
    if (minScore !== undefined && scoreAlAbrir < minScore) { contar(`score_bajo (< ${minScore})`); continue; }
    const entry = sig.entryPrice ?? 0;

    if (sig.state === 'WAITING') {
      const previa = enEspera[sig.direction];
      const expiraMs = sig.expiresAt ? new Date(sig.expiresAt).getTime() : Infinity;
      if (previa && previa.entry > 0 && Math.abs(entry - previa.entry) / previa.entry < MISMO_SETUP_PCT) {
        previa.expiraMs = Math.max(previa.expiraMs, expiraMs);
        contar('espera_refrescada');
        continue;
      }
      if (previa) contar('espera_reemplazada');
      enEspera[sig.direction] = {
        signal: sig, emitidaEn: vela.time, entry, expiraMs,
        cursor: indiceDesdeTiempo(salida, vela.time) + 1,
      };
      continue;
    }

    // Nace disparada: puerta 1, abre en el acto si el paper lo permite.
    if (vela.time < ocupadoHastaMs) { salteadasPorPosicionAbierta++; contar('abandonada_posicion_abierta'); continue; }
    if (enCooldown(vela.time, sig.direction, entry)) { contar(`cooldown_${motivoCooldown()}`); continue; }
    abrir(sig, vela.time);
  }

  const primera = decision[desdeIndice];
  const ultima = decision[decision.length - 1];
  return {
    trades, evaluaciones, motivos, senalesSinNiveles, salteadasPorPosicionAbierta,
    salteadasPorCooldown: 0,
    desde: primera ? new Date(primera.time).toISOString() : null,
    hasta: ultima ? new Date(ultima.time).toISOString() : null,
  };
}
