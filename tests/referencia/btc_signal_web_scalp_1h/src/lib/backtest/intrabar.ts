/**
 * Muestreo intra-vela: reproducir el bot como realmente corre, no como sería
 * cómodo simularlo.
 *
 * ── El hueco que cierra ──────────────────────────────────────────────────────
 * El motor en vivo pide `getCandles(symbol, '5m', 300)` y lee
 * `candles5m[length - 1].close`. La última vela que devuelve Binance está SIN
 * CERRAR, así que ese "close" es el precio del momento. Y el cron corre cada
 * ~2 minutos, no cada 5. El bot evalúa la misma condición unas 2.5 veces más
 * seguido que un backtest que sólo mire cierres.
 *
 * Medido contra los 14 PULLBACK reales del 27-ago al 04-sep: muestreando sólo
 * cierres, el backtest reproducía 10. Los 4 restantes tenían precios de entrada
 * a 0.025%-0.086% del cierre de vela más cercano, mientras que los 10
 * reproducidos coincidían al 0.000%-0.001%. Dos órdenes de magnitud: el bot
 * había entrado a mitad de vela.
 *
 * ── Cómo ────────────────────────────────────────────────────────────────────
 * Todo se deriva de velas de 1 minuto, no se mezclan fuentes: las de 5m cerradas
 * se agregan desde las de 1m, y la vela en formación se arma con los minutos
 * transcurridos del bucket actual. Así la frontera entre "cerrado" y "en
 * formación" es exactamente la misma que ve Binance.
 *
 * El costo es real: 30 días de velas de 1m son ~43k velas y ~45 requests. Por
 * eso este modo es opcional y tiene su propio techo de días.
 */

import type { Candle } from '@/lib/types/trading';

export const MS_1M = 60_000;
export const MS_5M = 5 * 60_000;

/**
 * Agrega velas de 1m en velas de 5m cerradas.
 *
 * NO exige que el bucket traiga los 5 minutos. La primera versión sí lo hacía y
 * el resultado fue peor que no tener el modo: Binance omite los minutos sin
 * operaciones, así que 19 de 4888 buckets quedaban incompletos y se descartaban.
 * Como la posición se calculaba por aritmética sobre el tiempo asumiendo una
 * serie contigua, cada hueco corría la ventana, y el control de fidelidad pasó
 * de 8 entradas idénticas a 0. Un bucket con 4 minutos sigue siendo la vela
 * real de ese período: su máximo, mínimo y cierre son correctos.
 *
 * El único bucket que se descarta es el que quedó vacío.
 */
export function agregarA5m(m1: Candle[], msBucket: number = MS_5M): Candle[] {
  const salida: Candle[] = [];
  let bucket: Candle[] = [];
  let inicioActual = -1;

  const cerrar = () => {
    if (bucket.length === 0) return;
    salida.push(construir(bucket, inicioActual));
    bucket = [];
  };

  for (const v of m1) {
    const inicio = Math.floor(v.time / msBucket) * msBucket;
    if (inicio !== inicioActual) { cerrar(); inicioActual = inicio; }
    bucket.push(v);
  }
  cerrar();
  return salida;
}

function construir(velas: Candle[], time: number): Candle {
  const primera = velas[0];
  const ultima = velas[velas.length - 1];
  if (!primera || !ultima) throw new Error('construir: bucket vacío');
  let high = -Infinity;
  let low = Infinity;
  let volume = 0;
  for (const v of velas) {
    if (v.high > high) high = v.high;
    if (v.low < low) low = v.low;
    volume += v.volume;
  }
  return { time, open: primera.open, high, low, close: ultima.close, volume };
}

/**
 * Índice, por inicio de bucket de 5m, dentro del array de velas de 5m cerradas.
 * Evita recorrer el array en cada muestra: con ~20k muestras por corrida, una
 * búsqueda lineal por muestra convierte una corrida de segundos en una de
 * minutos.
 */
export interface IndiceIntrabar {
  /**
   * Velas cerradas del tamaño del bucket. Se llama `cerradas5m` porque el modo
   * nació para 5m; desde el 2026-10-13 el bucket es `msBucket` (60 min para
   * SCALP_1H).
   */
  cerradas5m: Candle[];
  /** Tamaño de la vela que se arma, en ms. */
  msBucket: number;
  porMinuto: Map<number, Candle>;
  /**
   * Posición de cada bucket dentro de `cerradas5m`, por tiempo de inicio.
   *
   * Es un Map y no una división, aunque la división parezca obvia: basta un
   * bucket faltante para que la aritmética devuelva la ventana equivocada sin
   * error visible. Ese fue exactamente el modo de falla de la primera versión.
   */
  posicionPorBucket: Map<number, number>;
}

export function construirIndice(m1: Candle[], msBucket: number = MS_5M): IndiceIntrabar {
  const cerradas5m = agregarA5m(m1, msBucket);
  const porMinuto = new Map<number, Candle>();
  for (const v of m1) porMinuto.set(v.time, v);
  const posicionPorBucket = new Map<number, number>();
  cerradas5m.forEach((v, i) => posicionPorBucket.set(v.time, i));
  return { cerradas5m, msBucket, porMinuto, posicionPorBucket };
}

/**
 * La ventana que el motor habría recibido en el instante `t`: las últimas
 * `ventana - 1` velas de 5m cerradas más la vela en formación.
 *
 * Devuelve null cuando el bucket actual todavía no tiene ningún minuto — no hay
 * vela en formación que mostrar, y fabricar una con el cierre anterior
 * inventaría un precio.
 */
export function ventanaEnMomento(
  idx: IndiceIntrabar,
  t: number,
  ventana: number
): Candle[] | null {
  const MS_B = idx.msBucket;
  const inicioBucket = Math.floor(t / MS_B) * MS_B;
  // El bucket actual está EN FORMACIÓN, así que su índice marca dónde termina
  // el tramo ya cerrado. Si todavía no existe en el índice —porque el minuto
  // muestreado es el primero del bucket— se busca el bucket anterior.
  let posicion = idx.posicionPorBucket.get(inicioBucket);
  if (posicion === undefined) {
    const previo = idx.posicionPorBucket.get(inicioBucket - MS_B);
    if (previo === undefined) return null;
    posicion = previo + 1;
  }
  if (posicion <= 0) return null;

  const minutos: Candle[] = [];
  for (let m = inicioBucket; m <= t; m += MS_1M) {
    const v = idx.porMinuto.get(m);
    if (v) minutos.push(v);
  }
  if (minutos.length === 0) return null;

  const enFormacion = construir(minutos, inicioBucket);
  const desde = Math.max(0, posicion - (ventana - 1));
  return [...idx.cerradas5m.slice(desde, posicion), enFormacion];
}

/**
 * Momentos de evaluación, cada `cadaMin` minutos. Espeja el cron: el bot no se
 * alinea con los bordes de vela, corre en su propio reloj.
 */
export function momentosDeMuestreo(desde: number, hasta: number, cadaMin: number): number[] {
  const paso = Math.max(1, Math.round(cadaMin)) * MS_1M;
  const inicio = Math.ceil(desde / paso) * paso;
  const out: number[] = [];
  for (let t = inicio; t <= hasta; t += paso) out.push(t);
  return out;
}
