/**
 * Tipos del backtest.
 *
 * Una convención que atraviesa todo el módulo: los resultados se expresan en
 * **R**, no en dólares. El PnL en USD no es comparable a través del tiempo
 * porque `sizeUsd` y `leverage` son configurables en runtime — la misma regla
 * que ya rige las revisiones de estrategia. R = ganancia dividida por el riesgo
 * asumido al entrar, y no se mueve cuando cambia el tamaño de la orden.
 */

import type { Candle } from '@/lib/types/trading';

export type ModeloDeLlenado = 'conservador' | 'optimista';

export type MotivoDeSalida =
  | 'SL'
  | 'TP1'
  | 'TP2'
  | 'SL_AFTER_TP1'
  | 'TIMEOUT'
  | 'TP2_TIMEOUT'
  | 'SIN_RESOLVER'
  /**
   * La señal nació WAITING y el precio nunca alcanzó su nivel de entrada antes
   * de expirar. No es una pérdida ni una ganancia: es una operación que no
   * existió, y se excluye de las métricas igual que SIN_RESOLVER.
   */
  | 'NO_DISPARADA'
  /**
   * Se disparó pero el precio nunca confirmó la ruptura (no superó el entry
   * por `confirmacionDeRupturaR`) antes de morir en el stop o de vencer el
   * plazo. El bot real tampoco la habría abierto: se excluye de las métricas
   * igual que NO_DISPARADA, y su cuenta es justamente el efecto protector de
   * la guarda.
   */
  | 'NO_CONFIRMADA';

export interface ConfigDeSalida {
  /**
   * Fracción que se cierra en TP1. 1.0 = cierre total (lo que corre hoy en
   * producción mientras PAPER_BOT_TP1_CLOSE_PCT no esté seteada). Por debajo de
   * 1, el resto sigue abierto con el stop movido a breakeven.
   */
  tp1ClosePct: number;
  /**
   * Dónde poner TP1, en múltiplos del riesgo. `1` es lo que hace el motor hoy
   * (`entryPrice + 1.0 * risk`, hardcodeado en scalp5mEngine.ts).
   *
   * Existe sólo para barrer la pregunta "¿conviene un objetivo más ambicioso?"
   * sin tocar el motor de producción. Escala sobre el entry y el riesgo DEL PLAN,
   * para que `1` reproduzca exactamente lo que hace el bot y la columna de
   * referencia del barrido sea el caso base de verdad.
   */
  tp1MultR?: number;

  /**
   * Dónde va TP2, en múltiplos del riesgo del PLAN. Default: 2, que es lo que
   * calcula scalp5mEngine.ts.
   *
   * ── Por qué existe (2026-10-11) ───────────────────────────────────────────
   * Es la única dimensión que ninguna de las ocho variantes del proyecto movió:
   * TODAS tienen la ganancia tapada en 1R, 1.5R o 2R. Con techo fijo y 46% de
   * acierto el edge está limitado por construcción, y lo único que funciona acá
   * —el grid— no tiene techo ni stop.
   *
   * Lo que lo motiva: en SCALP_1H sobre desarrollo (n=1323), el 26.7% de los
   * trades llega a TP2 y la simulación CIERRA ahí. Nunca se midió cuánto siguen
   * corriendo después. Si el edge sube al abrir el techo, el cap está costando
   * plata y justifica construir una salida por trailing; si baja, la pregunta se
   * cierra barata.
   *
   * Escala sobre el entry y el riesgo DEL PLAN por el mismo motivo que
   * `tp1MultR`: así `2` reproduce exactamente el caso base y la columna de
   * referencia del barrido es comparable. Escalarlo sobre el riesgo EFECTIVO ya
   * rompió un barrido antes (ver el comentario de tp1MultR en outcome.ts).
   */
  tp2MultR?: number;
  /** Minutos hasta el cierre por tiempo si la posición no alcanzó TP1. */
  timeoutMin: number;
  /** Horas hasta el cierre por tiempo DESPUÉS de TP1. */
  tp2TimeoutHoras: number;
  /**
   * Comisión por lado, como fracción del nocional (0.0005 = 0.05% taker).
   * Se aplica dos veces —entrada y salida— y se reporta aparte del bruto: una
   * estrategia con edge bruto y sin edge neto es un resultado, no un error.
   */
  feePctPorLado: number;
  /**
   * Modela la validación 3.7 del paper/real bot: no abrir hasta que el precio
   * supere el entry por esta fracción del riesgo, y entrar AHÍ y no en el
   * nivel del plan. 0 = no modelarla (lo que hacía el backtest hasta el
   * 2026-09-24, y por eso medía una entrada que el bot nunca tuvo).
   *
   * Producción usa 0.25 en las estrategias con requiereConfirmacionDeRuptura.
   * Tiene dos efectos opuestos y por eso hay que medirla, no razonarla:
   * empeora el pago de cada ganadora (el objetivo queda más cerca y el stop
   * más lejos) y evita las que revierten antes de confirmar.
   */
  confirmacionDeRupturaR?: number;
  /**
   * Cuánto MÁS ALLÁ de la compuerta se llena la orden, en múltiplos del riesgo.
   *
   * ── Por qué está separado de `confirmacionDeRupturaR` ───────────────────────
   * Hasta el 2026-10-11 había una sola perilla haciendo dos trabajos distintos:
   * decidir QUÉ operaciones son elegibles (la compuerta de la validación 3.7) y
   * decidir A QUÉ PRECIO se llenan. Mientras los dos números coincidieran daba
   * igual, pero no coinciden: la regla del bot exige 0.25R y el llenado real,
   * medido en producción, cae en 0.36-0.40R en los scalps.
   *
   * Usar el número medido para las dos cosas era pedirle al simulador una
   * compuerta más exigente que la del bot, y eso DESCARTA operaciones que el bot
   * sí toma. Usar el de la regla para las dos modela bien la compuerta y regala
   * el deslizamiento. Ninguno de los dos valores sueltos es correcto.
   *
   * Que esto no era un detalle se vio con SWING_1H: la perilla única le estaba
   * aplicando una compuerta de 0.03R a una estrategia que declara
   * `requiereConfirmacionDeRuptura: false`, y los 31 trades que descartaba sobre
   * dos años promediaban -0.974R. La simulación se quedaba con lo bueno y
   * reportaba -0.147 donde el número honesto es -0.229.
   *
   * Así que ahora: la compuerta es `confirmacionDeRupturaR` (lo que la REGLA
   * exige) y el llenado ocurre en `confirmacionDeRupturaR + deslizamientoExtraR`
   * (lo que se MIDIÓ). Para un LONG, llenar más arriba es peor, así que suponer
   * que el llenado siempre ocurre con el deslizamiento completo es el supuesto
   * conservador.
   */
  deslizamientoExtraR?: number;
  /**
   * Modelar las DOS puertas de apertura del bot, no sólo la 2 (2026-10-13).
   *
   * Sin esto, toda señal pasa por la compuerta + deslizamiento y se llena en ese
   * nivel aunque el mercado estuviera más allá. Con esto: la que nace disparada
   * entra por la puerta 1 (sin compuerta, al precio de apertura de la vela
   * siguiente), y cualquier llenado es el peor entre el nivel del modelo y la
   * apertura de su vela. Ver el bloque `puertas` en outcome.ts.
   */
  puertas?: boolean;
  /**
   * Con `puertas`: no abrir si el llenado queda a más de esto del entry del plan,
   * en R del plan. Es la validación 3.9 del paper bot (0.6). 0 = sin tope.
   */
  maxDeslizamientoR?: number;
  /**
   * Mover el stop a precio de entrada cuando la posición alcanzó esta ganancia, en
   * R del riesgo EFECTIVO (2026-10-17, pregunta de Felipe). Distinto del parcial +
   * BE + TP2 que se midió el 1-oct (ese movía el stop DESPUÉS de cobrar TP1): acá
   * se mueve ANTES de TP1 y se sigue cerrando todo en TP1. Corta las que van a
   * favor y se dan vuelta, pero convierte en 0 las que retroceden a la entrada y
   * después siguen al TP. Cuál pesa más, lo dice la medición. undefined = no.
   */
  beAlR?: number;
  /**
   * Con cierre parcial en TP1: el stop del remanente va a la entrada MÁS la comisión
   * de ida y vuelta, para que volver a la entrada salga en cero neto (2026-10-17).
   */
  beCubreComision?: boolean;
}

export interface TradeSimulado {
  symbol: string;
  strategy: string;
  direction: 'LONG' | 'SHORT';
  score: number;
  regime: string;
  abiertoEn: string;
  cerradoEn: string | null;
  duracionMin: number;
  entryPrice: number;
  stopPrice: number;
  /** Riesgo en precio: |entrada − stop|. Denominador de todos los R. */
  riesgo: number;
  motivo: MotivoDeSalida;
  precioDeSalida: number;
  /** Resultado en R, SIN comisiones. */
  rBruto: number;
  /** Resultado en R descontando comisión de entrada y de salida. */
  rNeto: number;
  /** Excursión adversa máxima en R antes de cerrar. Cuánto dolió sostenerlo. */
  maeR: number;
  /** Excursión favorable máxima en R. Cuánto se dejó sobre la mesa. */
  mfeR: number;
  /**
   * A cuántos R del llenado quedaba el TP1 (2026-10-17). Con mfeR permite contar
   * las operaciones que estuvieron cerca del TP1 sin tocarlo.
   */
  tp1R?: number;
  /** Por qué puerta entró (2026-10-28): 1 = nació disparada, 2 = promovida. */
  puerta?: 1 | 2;
  /** Llenado menos entry del plan, en R del plan: lo que el paper anota como deslizamientoR. */
  deslizamientoR?: number;
}

export interface ParDeModelos {
  conservador: TradeSimulado;
  optimista: TradeSimulado;
  /**
   * True cuando los dos modelos difieren en el motivo de salida, es decir
   * cuando SL y TP cayeron dentro de la MISMA vela y el orden real es
   * desconocido. Estos trades no se pueden usar para concluir nada.
   */
  ambiguo: boolean;
}

export interface ConfigDeReplay {
  /** Serie sobre la que se decide: cada índice es una oportunidad de evaluar. */
  decision: Candle[];
  /**
   * Serie sobre la que se resuelven TP y SL. Puede ser más fina que la de
   * decisión — un plan diario evaluado sobre velas de 1D pero resuelto sobre
   * velas de 1H da una respuesta bastante más honesta sobre qué se tocó antes.
   * Por defecto se usa la misma serie de decisión.
   */
  salida?: Candle[];
  /** Primer índice con indicadores ya calientes. */
  desdeIndice: number;
  /** Devuelve lo que el motor habría decidido mirando SÓLO hasta `i`. */
  evaluar: (i: number) => import('@/lib/strategy/evaluation').EvaluationResult;
  outcome: ConfigDeSalida;
  /**
   * Espeja la validación 2.7 del paper bot: no abre una posición nueva mientras
   * haya otra sin TP1. Sin esto el backtest acumula posiciones simultáneas que
   * el bot real nunca habría tomado, y el resultado deja de ser comparable.
   */
  unaPosicionALaVez?: boolean;
  /** Velas de espera tras un cierre antes de volver a evaluar. */
  cooldownVelas?: number;
  /**
   * Modelar los cooldowns del paper bot por motivo de cierre (validación 2.65):
   * 30 min tras un SL, 20 tras SL_AFTER_TP1, 30 tras TIMEOUT — y sólo si la señal
   * nueva es de la misma dirección y su entry cae dentro del ±0.5% del anterior.
   *
   * Era la única vía conocida por la que el resultado real podía diferir del
   * simulado sin que supiéramos cuánto, anotada como pendiente desde el 9-sep.
   */
  cooldownPorMotivo?: boolean;
  /**
   * Score mínimo para abrir, igual que `minScoreForPaperBot` en el bot. Las
   * señales por debajo se cuentan en el embudo y no generan trade.
   */
  minScore?: number;
  /**
   * Puntos que el bot le suma a una señal WAITING cuando se dispara
   * (checkAndUpdateWaitingScalp en signalsRepo.ts, tope 85). El paper abre con ese
   * puntaje, así que la compuerta de `minScore` se aplica después del bono. Sin
   * esto el backtest exigía 70 al NACER y el bot, de hecho, 60 (2026-10-18).
   */
  bonoAlDisparo?: number;
  /**
   * Maneja las señales en ESPERA como el bot (2026-10-18), ver replayConEspera en
   * replay.ts. Sin esto una WAITING bloquea el token hasta resolverse (hasta 9 h
   * si nunca dispara) y el motor deja de mirar; en vivo se sigue evaluando, el
   * mismo setup refresca el vencimiento y uno nuevo la reemplaza.
   */
  esperaComoElBot?: boolean;
}
