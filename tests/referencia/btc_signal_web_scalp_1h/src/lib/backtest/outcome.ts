/**
 * Simulación de cómo habría terminado un trade, vela por vela.
 *
 * ── El problema central: qué se tocó primero ─────────────────────────────────
 * Una vela sólo dice máximo, mínimo y cierre. Si el stop Y el objetivo caen
 * dentro del rango de la misma vela, el orden real es DESCONOCIDO. Ahí es donde
 * casi todos los backtests mienten: eligen en silencio el orden que les
 * conviene y reportan un número que no se puede reproducir.
 *
 * Acá se corren los dos órdenes posibles y se reportan por separado:
 *   • conservador — el adverso primero (el peor caso plausible)
 *   • optimista   — el favorable primero (el mejor caso plausible)
 * Cuando difieren, el trade queda marcado `ambiguo` y las métricas lo dicen en
 * vez de promediarlo. Es el mismo criterio que ya usa `timeoutSweep.ts`, que se
 * niega a nombrar un ganador cuando los dos modelos no coinciden.
 *
 * ── Fidelidad contra el bot real ─────────────────────────────────────────────
 * La prioridad SL > TP2 > TP1 es la del paper bot (`processOpenPaperPositions`),
 * incluido su comentario de que el stop tiene prioridad absoluta.
 *
 * Una diferencia que NO se puede eliminar y conviene tener presente: el watcher
 * real muestrea un precio puntual cada 60 segundos, mientras que acá se usa el
 * máximo y el mínimo de la vela. Eso significa que la simulación VE mechas que
 * el bot en vivo se puede perder. El sesgo no es simétrico: sobrecuenta tanto
 * stops como objetivos, pero como el stop tiene prioridad, el efecto neto es
 * pesimista. Un resultado bueno acá es creíble; uno apenas positivo, no.
 */

import type { Candle } from '@/lib/types/trading';
import type { Signal } from '@/lib/types/trading';
import type {
  ConfigDeSalida,
  ModeloDeLlenado,
  MotivoDeSalida,
  ParDeModelos,
  TradeSimulado,
} from './types';

const MS_POR_MINUTO = 60_000;

/** ¿El precio `nivel` quedó dentro del rango de la vela? */
function tocado(vela: Candle, nivel: number): boolean {
  return vela.low <= nivel && nivel <= vela.high;
}

/**
 * Los niveles de una señal son opcionales en el tipo `Signal` porque hay
 * señales de sólo-bias que nunca llevan entrada. Una señal sin entrada, stop y
 * dos objetivos no se puede simular, y adivinarle los faltantes sería fabricar
 * un trade que nunca existió — así que se descarta y el replay la cuenta aparte.
 */
interface NivelesDeLaSenal {
  entry: number;
  stop: number;
  tp1: number;
  tp2: number;
  riesgo: number;
}

export function leerNiveles(signal: Signal): NivelesDeLaSenal | null {
  const { entryPrice, stopPrice, takeProfits } = signal;
  if (typeof entryPrice !== 'number' || typeof stopPrice !== 'number') return null;
  if (!Array.isArray(takeProfits) || takeProfits.length < 2) return null;
  const [tp1, tp2] = takeProfits;
  if (typeof tp1 !== 'number' || typeof tp2 !== 'number') return null;
  const riesgo = Math.abs(entryPrice - stopPrice);
  if (!(riesgo > 0)) return null;
  return { entry: entryPrice, stop: stopPrice, tp1, tp2, riesgo };
}

function simularUnModelo(
  signal: Signal,
  niveles: NivelesDeLaSenal,
  futuras: Candle[],
  cfg: ConfigDeSalida,
  modelo: ModeloDeLlenado
): TradeSimulado {
  const esLong = signal.direction === 'LONG';
  const { stop: stopOriginal } = niveles;
  let tp2 = niveles.tp2;
  let tp1 = niveles.tp1;
  // `entry` y `riesgo` dejan de ser constantes: si se modela la confirmación
  // de ruptura, la entrada efectiva es el nivel de confirmación y el riesgo
  // crece en consecuencia. Es exactamente lo que pasa en producción y lo que
  // el backtest no reflejaba.
  let entry = niveles.entry;
  let riesgo = niveles.riesgo;
  const abiertoEnMs = new Date(signal.updatedAt).getTime();

  // Comisión expresada en R: se paga sobre el nocional, así que cuanto más
  // ajustado el stop, más pesa. En SCALP_5M con riesgo de 0.35% dos lados de
  // 0.05% son 0.29R — un tercio del objetivo, y por eso no se puede ignorar.
  let feeR = riesgo > 0 ? (cfg.feePctPorLado * 2 * entry) / riesgo : 0;

  let stopVigente = stopOriginal;
  let tp1Hecho = false;
  let rAcumulado = 0;
  let maeR = 0;
  let mfeR = 0;

  // El bloque de WAITING va DESPUÉS de estas variables, no antes: llama a
  // cerrarBase, que las lee. Estando arriba, una señal que expiraba sin
  // dispararse reventaba con "Cannot access maeR before initialization" —
  // cerrarBase es una declaración de función y queda izada, pero los let no.
  // ── Señales WAITING ────────────────────────────────────────────────────────
  // SCALP_5M puede emitir una señal cuyo precio de entrada todavía no se tocó.
  // Entrar ahí sería regalarle al backtest una entrada que el bot no tuvo: hay
  // que esperar a que el precio pase por el nivel, y descartar la señal si
  // expira antes. PULLBACK y SWING_1D nacen TRIGGERED, así que no pasan por acá.
  let futurasEfectivas = futuras;
  let inicioMs = abiertoEnMs;
  const nacioDisparada = !signal.state || signal.state === 'TRIGGERED';
  if (!nacioDisparada) {
    const expiraMs = signal.expiresAt ? new Date(signal.expiresAt).getTime() : Infinity;
    const idxDisparo = futuras.findIndex(v => v.time <= expiraMs && tocado(v, entry));
    if (idxDisparo < 0) {
      // Cierra al EXPIRAR, no en la última vela del dataset. Usar la última
      // disponible parecía inofensivo —una señal no disparada no tiene
      // resultado— pero `replay` marca el símbolo como ocupado hasta la fecha
      // de cierre: una sola WAITING vencida bloqueaba el resto de la corrida.
      // Se veía como que SCALP_5M generaba 1 trade en 120 días.
      const hastaExpiracion = Number.isFinite(expiraMs)
        ? futuras.filter(v => v.time <= expiraMs)
        : futuras;
      const ultimaVista = hastaExpiracion[hastaExpiracion.length - 1]
        ?? futuras[0]
        ?? null;
      const t = cerrarBase('NO_DISPARADA', entry, 0, ultimaVista);
      t.rBruto = 0;
      t.rNeto = 0;
      return t;
    }
    const velaDisparo = futuras[idxDisparo];
    inicioMs = velaDisparo ? velaDisparo.time : abiertoEnMs;
    // La resolución arranca DESPUÉS de la vela del disparo: dentro de esa misma
    // vela no se sabe si el stop se tocó antes o después de la entrada.
    futurasEfectivas = futuras.slice(idxDisparo + 1);
  }

  // ── Confirmación de ruptura (validación 3.7) ───────────────────────────────
  // El bot no abre en el nivel del plan: espera a que el precio lo supere por
  // 0.25R y abre AHÍ. Modelarlo cambia las dos puntas a la vez — el objetivo
  // queda más cerca y el stop más lejos, pero las que revierten antes de
  // confirmar no se toman. Sin esto el backtest medía una entrada que el bot
  // nunca tuvo: +0.09R en BTC contra -0.12R observado en vivo.
  // La COMPUERTA (qué es elegible) y el LLENADO (a qué precio) son dos cosas
  // distintas y se pasan por separado: ver `deslizamientoExtraR` en types.ts.
  // Con `puertas`, la que nace disparada entra por la puerta 1, que no tiene
  // compuerta ni el deslizamiento medido en la puerta 2: entra al mercado (abajo).
  const porPuerta1 = cfg.puertas === true && nacioDisparada;
  const confirmacion = porPuerta1 ? 0 : (cfg.confirmacionDeRupturaR ?? 0);
  const extra = porPuerta1 ? 0 : Math.max(0, cfg.deslizamientoExtraR ?? 0);
  // La vela donde se llena, para no llenar a un precio que el mercado no ofrecía.
  let velaDeLlenado: Candle | null = porPuerta1 ? (futurasEfectivas[0] ?? null) : null;
  const desplazarEntrada = (offsetR: number) => {
    if (offsetR <= 0) return;
    entry = esLong ? entry + offsetR * riesgo : entry - offsetR * riesgo;
    riesgo = Math.abs(entry - stopOriginal);
    feeR = riesgo > 0 ? (cfg.feePctPorLado * 2 * entry) / riesgo : 0;
  };

  if (confirmacion > 0) {
    const nivelConfirmacion = esLong
      ? entry + confirmacion * riesgo
      : entry - confirmacion * riesgo;
    let idxConf = -1;
    // Dónde se abandonó la espera. NO puede ser la última vela del dataset: el
    // `replay` marca el símbolo ocupado hasta la fecha de cierre, así que una
    // sola señal sin confirmar bloquearía toda la corrida. Es el mismo error
    // que ya costó una vez con NO_DISPARADA (se veía como 1 trade en 120 días),
    // y volvió a aparecer acá en la primera versión de este bloque.
    let velaFallo: Candle | null = futurasEfectivas[0] ?? null;
    for (let k = 0; k < futurasEfectivas.length; k++) {
      const v = futurasEfectivas[k]!;
      velaFallo = v;
      const tocaStop = esLong ? v.low <= stopOriginal : v.high >= stopOriginal;
      const tocaConf = esLong ? v.high >= nivelConfirmacion : v.low <= nivelConfirmacion;
      // Dentro de una misma vela no se sabe el orden: el modelo conservador
      // supone que el stop llegó primero y la operación no se abre.
      if (tocaConf && !(tocaStop && modelo === 'conservador')) { idxConf = k; break; }
      if (tocaStop) break;
      if (cfg.timeoutMin > 0 && (v.time - inicioMs) / MS_POR_MINUTO >= cfg.timeoutMin) break;
    }
    if (idxConf < 0) {
      const t = cerrarBase('NO_CONFIRMADA', entry, 0, velaFallo);
      t.rBruto = 0;
      t.rNeto = 0;
      return t;
    }
    const velaConf = futurasEfectivas[idxConf]!;
    // El llenado ocurre en la compuerta MÁS el deslizamiento medido, no en la
    // compuerta: entre que la guarda aprueba y la orden se registra el precio
    // sigue corriendo, y eso está medido (0.36-0.40R en los scalps contra los
    // 0.25R que exige la regla).
    entry = nivelConfirmacion;
    riesgo = Math.abs(entry - stopOriginal);
    feeR = riesgo > 0 ? (cfg.feePctPorLado * 2 * entry) / riesgo : 0;
    desplazarEntrada(extra);
    inicioMs = velaConf.time;
    velaDeLlenado = velaConf;
    futurasEfectivas = futurasEfectivas.slice(idxConf + 1);
  } else {
    // Sin compuerta (la estrategia no exige confirmación) el deslizamiento sigue
    // existiendo: el llenado no cae exacto en el nivel del plan. No se descarta
    // nada acá — justamente el error que se corrigió el 11-oct era descartar.
    desplazarEntrada(extra);
  }

  // ── Llenado al mercado y tope de deslizamiento (`puertas`, 2026-10-13) ──────
  // Sin esto, una señal que nace disparada con el precio ya 1R pasado el entry se
  // llenaba en el entry (o en la compuerta): un precio que el mercado no ofrecía.
  // El bot vivo entra al precio del momento, y desde la validación 3.9 no entra
  // si queda a más de 0.6R del plan. El 13-oct se abrieron siete posiciones así
  // a 1.13-1.38R, y el backtest no tenía ninguna.
  //
  // Se llena al PEOR de los dos: el nivel del modelo o la apertura de la vela
  // del llenado. Si la vela abre antes del nivel, el precio pasó por él y el
  // nivel vale; si abre después, lo mejor que se podía conseguir era la apertura.
  if (cfg.puertas === true) {
    if (velaDeLlenado) {
      const apertura = velaDeLlenado.open;
      const peor = esLong ? Math.max(entry, apertura) : Math.min(entry, apertura);
      if (peor !== entry) {
        entry = peor;
        riesgo = Math.abs(entry - stopOriginal);
        feeR = riesgo > 0 ? (cfg.feePctPorLado * 2 * entry) / riesgo : 0;
      }
    }
    const pasadoDelStop = esLong ? entry <= stopOriginal : entry >= stopOriginal;
    const deslizR = (esLong ? entry - niveles.entry : niveles.entry - entry) / niveles.riesgo;
    const tope = cfg.maxDeslizamientoR ?? 0;
    if (pasadoDelStop || (tope > 0 && deslizR > tope)) {
      const t = cerrarBase('NO_CONFIRMADA', entry, 0, velaDeLlenado);
      t.rBruto = 0;
      t.rNeto = 0;
      return t;
    }
  }

  // TP1 reescalado, si el barrido lo pide. Sobre el entry y el riesgo DEL PLAN, no
  // los efectivos tras la confirmación.
  //
  // El primer intento lo escaló sobre los efectivos, razonando que así 1.5R era
  // 1.5 veces el riesgo realmente corrido. Suena mejor y es inservible para un
  // barrido: con `confirmacionR=0.25` el entry se corre, así que `tp1MultR=1` daba
  // un TP1 MÁS LEJOS que el actual (n=137 y +0.179 contra los 149 y +0.153 del caso
  // base) y el 1.0 de la tabla ya no era 'lo que hace el bot hoy'. El control lo
  // agarró: si el multiplicador neutro no reproduce el caso base, la columna de
  // referencia del barrido es otra cosa y todas las comparaciones se corren.
  //
  // Escalando sobre el plan, `tp1MultR=1` es exactamente `entryPrice + 1.0 * risk`,
  // que es lo que calcula scalp5mEngine.ts.
  if (typeof cfg.tp1MultR === 'number' && cfg.tp1MultR > 0) {
    tp1 = esLong
      ? niveles.entry + cfg.tp1MultR * niveles.riesgo
      : niveles.entry - cfg.tp1MultR * niveles.riesgo;
  }

  // TP2 reescalado, por el mismo criterio y sobre el riesgo del PLAN: `2`
  // reproduce exactamente lo que calcula el motor, así que es la columna de
  // referencia honesta del barrido. Ver `tp2MultR` en types.ts.
  if (typeof cfg.tp2MultR === 'number' && cfg.tp2MultR > 0) {
    tp2 = esLong
      ? niveles.entry + cfg.tp2MultR * niveles.riesgo
      : niveles.entry - cfg.tp2MultR * niveles.riesgo;
  }

  const enR = (precio: number) => ((esLong ? precio - entry : entry - precio) / riesgo);

  const cerrar = (
    motivo: MotivoDeSalida,
    precio: number,
    rExtra: number,
    vela: Candle | null
  ): TradeSimulado => cerrarBase(motivo, precio, rAcumulado + rExtra, vela);

  function cerrarBase(
    motivo: MotivoDeSalida,
    precio: number,
    rBruto: number,
    vela: Candle | null
  ): TradeSimulado {
    // La duración se cuenta desde el DISPARO, no desde que se emitió la señal:
    // el tiempo que una WAITING pasa esperando no es tiempo en riesgo.
    const cerradoEnMs = vela ? vela.time : inicioMs;
    return {
      symbol: signal.symbol,
      strategy: signal.strategy as string,
      direction: signal.direction as 'LONG' | 'SHORT',
      score: signal.score,
      regime: String(signal.regime ?? 'DESCONOCIDO'),
      abiertoEn: new Date(inicioMs).toISOString(),
      cerradoEn: vela ? new Date(cerradoEnMs).toISOString() : null,
      duracionMin: Math.round((cerradoEnMs - inicioMs) / MS_POR_MINUTO),
      entryPrice: entry,
      stopPrice: stopOriginal,
      riesgo,
      motivo,
      precioDeSalida: precio,
      rBruto,
      // La comisión se paga una vez por lado sobre el nocional completo, aunque
      // la salida sea en dos tramos: el parcial y el resto suman el mismo total.
      rNeto: rBruto - feeR,
      maeR,
      mfeR,
      // Inline y no con enR: cerrarBase también se llama antes de que enR exista.
      tp1R: riesgo > 0 ? (esLong ? tp1 - entry : entry - tp1) / riesgo : undefined,
      // No porPuerta1: cerrarBase ya se llama (NO_DISPARADA) antes de que exista.
      puerta: cfg.puertas === true && nacioDisparada ? 1 : 2,
      deslizamientoR: niveles.riesgo > 0 ? (esLong ? entry - niveles.entry : niveles.entry - entry) / niveles.riesgo : undefined,
    };
  }

  let beActivo = false;
  for (const vela of futurasEfectivas) {
    const transcurridoMin = (vela.time - inicioMs) / MS_POR_MINUTO;

    // Stop a precio de entrada al alcanzar `beAlR` de ganancia (2026-10-17). Se
    // activa con la excursión de las velas ANTERIORES: dentro de la vela que llegó
    // al umbral no se sabe si después volvió a la entrada, y suponerlo a favor
    // sería regalarle al backtest un BE que el bot no podría poner a tiempo.
    if (cfg.beAlR && cfg.beAlR > 0 && !beActivo && !tp1Hecho && mfeR >= cfg.beAlR) {
      stopVigente = entry;
      beActivo = true;
    }

    // Excursiones: se miden con el extremo de la vela, no con el cierre.
    maeR = Math.min(maeR, enR(esLong ? vela.low : vela.high));
    mfeR = Math.max(mfeR, enR(esLong ? vela.high : vela.low));

    const pegaStop = tocado(vela, stopVigente);
    const pegaTp2 = tocado(vela, tp2);
    const pegaTp1 = !tp1Hecho && tocado(vela, tp1);

    // Los resultados se acreditan con enR(nivel) y no con constantes (1, -1, 2).
    // Eran equivalentes mientras la entrada fuera SIEMPRE el nivel del plan y
    // TP1 estuviera justo a 1R, pero al modelar la confirmación de ruptura la
    // entrada se corre y el objetivo queda más cerca: con las constantes, un TP1
    // que vale 0.14R seguía pagando 1R. Se notaba porque cuanto más exigente la
    // guarda, 'mejor' salía todo — hasta 85% de acierto y +0.69R, que es la firma
    // de un error de contabilidad, no de una estrategia.
    // El orden dentro de la vela es lo único que separa los dos modelos.
    const adversoPrimero = modelo === 'conservador';

    if (pegaStop && adversoPrimero) {
      if (tp1Hecho) return cerrar('SL_AFTER_TP1', stopVigente, 0, vela);
      return cerrar('SL', stopVigente, enR(stopVigente), vela);
    }

    // Prioridad del paper bot entre los favorables: TP2 antes que TP1.
    if (pegaTp2) {
      const restante = tp1Hecho ? 1 - cfg.tp1ClosePct : 1;
      return cerrar('TP2', tp2, enR(tp2) * restante, vela);
    }

    if (pegaTp1) {
      if (cfg.tp1ClosePct >= 1) return cerrar('TP1', tp1, enR(tp1), vela);
      tp1Hecho = true;
      rAcumulado += cfg.tp1ClosePct * enR(tp1);
      // Stop a breakeven, igual que handleTP1Hit. Con `beCubreComision` (2026-10-17)
      // se pone un poco más allá de la entrada, lo que cuesta la comisión de ida y
      // vuelta: así el remanente que vuelve a la entrada sale en cero NETO y no en
      // -0.1R. Contra: el stop queda más cerca y salta antes.
      stopVigente = cfg.beCubreComision
        ? entry + (esLong ? 1 : -1) * cfg.feePctPorLado * 2 * entry
        : entry;
    }

    if (pegaStop && !adversoPrimero) {
      if (tp1Hecho) return cerrar('SL_AFTER_TP1', stopVigente, 0, vela);
      // enR(stopVigente) y no -1: con el stop movido a la entrada el SL vale 0 bruto.
      // El -1 fijo era equivalente sólo mientras el stop fuera siempre el original.
      return cerrar('SL', stopVigente, enR(stopVigente), vela);
    }

    // Cierre por tiempo. Dos relojes distintos: el corto para la posición que
    // nunca llegó a TP1, y el largo para la que ya aseguró parte.
    if (!tp1Hecho && cfg.timeoutMin > 0 && transcurridoMin >= cfg.timeoutMin) {
      return cerrar('TIMEOUT', vela.close, enR(vela.close), vela);
    }
    if (tp1Hecho && cfg.tp2TimeoutHoras > 0 && transcurridoMin >= cfg.tp2TimeoutHoras * 60) {
      const restante = 1 - cfg.tp1ClosePct;
      return cerrar('TP2_TIMEOUT', vela.close, enR(vela.close) * restante, vela);
    }
  }

  // Se acabaron las velas con la posición abierta. NO se cierra a precio de
  // mercado inventando un resultado: se marca sin resolver y las métricas lo
  // excluyen. Contarlo como neutro sesgaría el promedio hacia cero.
  const ultima = futurasEfectivas[futurasEfectivas.length - 1] ?? null;
  const t = cerrar('SIN_RESOLVER', ultima ? ultima.close : entry, 0, ultima);
  t.rBruto = 0;
  t.rNeto = 0;
  return t;
}

export function simularSalida(
  signal: Signal,
  futuras: Candle[],
  cfg: ConfigDeSalida
): ParDeModelos | null {
  const niveles = leerNiveles(signal);
  if (!niveles) return null;
  const conservador = simularUnModelo(signal, niveles, futuras, cfg, 'conservador');
  const optimista = simularUnModelo(signal, niveles, futuras, cfg, 'optimista');
  return {
    conservador,
    optimista,
    ambiguo: conservador.motivo !== optimista.motivo,
  };
}
