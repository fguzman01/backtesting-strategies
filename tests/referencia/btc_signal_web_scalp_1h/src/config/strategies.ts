/**
 * Registro central de estrategias SCALP (5m).
 *
 * Única fuente de verdad para: label de Telegram/UI, key de bot_settings,
 * y si la estrategia puede llegar al Real Bot. Agregar una estrategia nueva
 * solo requiere una entrada acá — los consumidores (botSettingsRepo,
 * scalpBot.shouldBotProcessSignal, signalPipeline Step 5.7, paperBot,
 * rutas /api/bot/toggle y /api/bot/settings) leen de este registro en vez
 * de tener un if/else por estrategia cada uno.
 *
 * SWING_1H estuvo deliberadamente afuera por compartir el flag de SCALP_5M y
 * tener otro ciclo de vida (Trading Plan Único). Se registró el 2026-09-09
 * porque quedar afuera del registro NO era neutral: hacía que sus posiciones
 * cayeran al default 'SCALP_5M' y heredaran su timeout. Ver su entrada abajo.
 */

export type StrategyId =
  | 'SCALP_5M'
  | 'SCALP_5M_RANGE'
  | 'SCALP_5M_BREAKOUT'
  | 'SCALP_5M_PULLBACK'
  | 'SWING_1D'
  | 'SWING_1H'
  | 'SCALP_15M'
  | 'SCALP_30M'
  | 'SCALP_1H'
  | 'TREND_1D'
  | 'TREND_4H'
  | 'TREND_4H_T7';

export interface StrategyDef {
  id: StrategyId;
  label: string;
  botSettingKey: string;
  paperOnly: boolean;
  /** Retirada: no genera señales. Se conserva en el registro para que los
   *  datos históricos sigan etiquetándose y para no borrar el motivo. */
  retired?: boolean;
  /**
   * Minutos sin TP1 antes del cierre por tiempo, cuando el horizonte de la
   * estrategia no es el de un scalp. Sin esto, el default de 45 minutos cerraría
   * un plan diario antes de que termine su primera vela.
   */
  positionTimeoutMin?: number;
  /**
   * Si el paper bot debe exigir que el precio supere el entry por un 25% de la
   * distancia al stop antes de abrir (validación 3.7, anti stop-hunt).
   *
   * Default true. En false sólo para estrategias cuyo TRIGGERED lo declara el
   * watcher EN EL CRUCE del entry: ahí el precio, por construcción, nunca puede
   * estar 0.26% más allá en ese mismo instante, así que la validación rechaza
   * el 100% de las aperturas. Medido el 2026-09-11 con la señal #2247: el
   * watcher la pasó a TRIGGERED con el precio en 77136.00 y la 3.7 exigía
   * 77299.28; quedó TRIGGERED sin posición y nada la reintenta.
   *
   * El intercambio es explícito: se aceptan más SL rápidos por stop-hunt a
   * cambio de que la estrategia pueda operar, y de que el `entryPrice` anotado
   * sea el precio real del cruce. Las alternativas eran reintentar la apertura
   * más tarde o confirmar antes de disparar, y las dos anotan una entrada mejor
   * que la que se tuvo.
   */
  requiereConfirmacionDeRuptura?: boolean;
  /**
   * Sobre qué símbolos opera. Vacío = la estrategia no está operando ninguno.
   *
   * Vive acá y no en cada cron porque la lista se consulta desde al menos cuatro
   * lugares (el cron que genera, el tablero, el `info` de Telegram, las revisiones)
   * y una copia que nadie actualiza es el modo de falla más repetido de este
   * proyecto: paso con PAPER_COMPARISON_STRATEGIES, con la dedupe de WAITING y con
   * el pipeline, las tres veces quedandose corta al agregar una estrategia.
   *
   * El tablero necesita además los símbolos que todavía NO tienen un solo trade:
   * sin esto, una estrategia recién activada es invisible hasta que opera, que es
   * justo cuando uno quiere verla para saber que está esperando.
   */
  simbolos?: readonly string[];
  /**
   * Dónde pone TP1, en múltiplos del riesgo. Default 1 (`entryPrice + 1.0 * risk`).
   *
   * Vive en el registro y no en el motor porque el valor correcto NO es el mismo
   * para las tres estrategias que comparten `evaluateScalp5m`, y eso se midió:
   *
   * - SCALP_15M y SCALP_30M: **1.5**. El barrido sobre BTC/SOL/UNI/ADA dio 12 de 12
   *   series a favor, y la validación en cinco símbolos que NO participaron de esa
   *   elección (XRP, DOGE, AVAX, NEAR, LINK) dio 9 de 10 con un delta medio de
   *   +0.040R contra el +0.038R del barrido original: replicó. En las 22 series
   *   medidas, 21 mejoran. Y 2R se cae en 10 de 10, así que hay un máximo y no una
   *   pendiente que invita a seguir estirando.
   *
   * - SCALP_5M: **se queda en 1**. En BTC —su único símbolo con dinero real— las
   *   dos ventanas se contradicen: desarrollo empeora (+0.001 → −0.030) y holdout
   *   mejora (+0.083 → +0.149). Sin acuerdo entre ventanas no se toca un parámetro
   *   que está operando.
   *
   * Qué esperar al leer los resultados: con el objetivo más lejos el acierto baja
   * de ~65% a ~55% y se toman 7-12% menos trades. El avgR sube igual. Van a verse
   * más stops en Telegram sin que nada se haya roto.
   */
  tp1MultR?: number;
  /**
   * Apalancamiento del paper bot para esta estrategia. Sin declarar, usa el
   * global de bot_settings (10x), que está pensado para los scalps.
   *
   * Existe porque el 2026-09-15 el paper abrió la primera posición de SWING_1D
   * con el 10x global sobre un stop de 6.5%: un solo SL costó -19.93 USD, el
   * 65% del margen, y pesó en dólares más que todos los demás trades juntos.
   * La estrategia está diseñada para 3x. El R no cambia con esto —un stop
   * sigue siendo -1R—, sólo los dólares, que es lo que muestra el tablero.
   */
  paperLeverage?: number;
  /**
   * La estrategia gestiona sus propias posiciones (entradas, stops y salidas) desde
   * su job, y los watchers genéricos del paper y del real NO deben tocarlas.
   *
   * Existe por TREND_1D (2026-10-20): no tiene TP y sale por canal de 10 días, así
   * que el watcher de TP1/TP2/SL/timeout la cerraría con reglas que no son las
   * suyas — un TP en 0 o un timeout de 45 min habrían liquidado cada posición el
   * primer minuto.
   */
  gestionPropia?: boolean;
  /**
   * Fase en el ciclo de revisión (2026-11-18). Sin declarar = en prueba: llega el
   * aviso "Revisión de estrategia disponible" cuando junta muestra.
   *
   * INFORMATIVA = ya se decidió que no se ajusta; sigue en paper para validar que el
   * backtest predice lo vivo. No recibe el aviso de revisión (preguntaba por ajustes
   * que nadie iba a hacer: SCALP_1H juntó 6 decisiones abiertas así). En su lugar, un
   * resumen cada 30 días: ¿el paper muestra ventaja?
   *
   * FOCO (2026-11-18) = donde va el esfuerzo: las que aprobó el backtesting. Va primero
   * en el índice de Telegram y su ficha lo muestra; el aviso de revisión es el normal.
   */
  revision?:
    | {
        fase: 'INFORMATIVA';
        /** Fecha de la decisión (AAAA-MM-DD). */
        desde: string;
        motivo: string;
        /** avgR esperado y de dónde sale, de referencia para el resumen mensual. */
        esperadoR: number;
        esperadoFuente: string;
      }
    | { fase: 'FOCO'; desde: string; motivo: string };
}

export const STRATEGIES: Record<StrategyId, StrategyDef> = {
  SCALP_5M: {
    /**
     * ── RETIRADA el 2026-10-11 ────────────────────────────────────────────────
     * Parte del corte con que arranca la "version beta": sólo opera lo que tiene
     * backtest positivo, y se decide por celda estrategia x token, no por
     * estrategia. Ver la matriz de 42 celdas en DECISIONES.md.
     */
    /**
     * Su UNICO simbolo es BTC, y BTC en 5m es la celda con peor evidencia del
     * sistema: **-0.133** [-0.188, -0.079] sobre n=594 con 0 de 4 tramos
     * positivos, y -0.279 en vivo. Retirarla es retirar esa celda.
     */
    retired: true,
    id: 'SCALP_5M',
    // BTC va por el cron principal; las alts por scalp-alts, con su lista vacía
    // desde que SOL se movió a 15m (ver SCALP_5M_PAPER_SYMBOLS).
    simbolos: ['BTC'],
    label: '📈 Tendencia (SCALP_5M)',
    botSettingKey: 'scalpBotEnabled',
    paperOnly: false,
    /**
     * 480 minutos (8h), subido desde los 45 por defecto el 2026-09-09.
     *
     * Backtest de 1 año con la compuerta de score del bot aplicada, avgR NETO:
     *
     *              BTC      ETH      SOL
     *   45 min   +0.064   +0.036   +0.014
     *  180 min   +0.113   +0.058   +0.032
     *  480 min   +0.170   +0.045   +0.047
     *  sin lím   +0.180   +0.043   +0.044
     *
     * Los tres símbolos mejoran al alargar, que es evidencia cruzada y no
     * optimización sobre la misma serie. Se elige 480 y no "sin límite" aunque
     * BTC dé un poco más ahí, por tres razones: en ETH 480 es mejor que sin
     * límite, un tope acota la exposición máxima de una posición en vivo, y
     * sin tope una posición que no resuelve bloquea todas las siguientes
     * (una-posición-a-la-vez). Que eso no haya pasado en un año de datos no es
     * lo mismo que no pueda pasar.
     *
     * Descartado como objeción: el funding de los perpetuos. Sólo el 5.2% de
     * las posiciones sigue viva a las 8h, y le cuesta 0.015R a ese subconjunto
     * — 0.0008R promediado sobre todos los trades.
     *
     * Robusto al modo de cierre en TP1: con cierre parcial al 50% + stop a BE
     * la mejora es la misma (45min +0.035 → 480min +0.132).
     *
     * ⚠️ Lo que este número NO es: una promesa. Ninguna configuración pasa la
     * compuerta de concluyente (los tramos difieren en signo), y la magnitud no
     * replica entre símbolos — BTC gana +0.116R al alargar y ETH sólo +0.007.
     * Lo defendible es "45 minutos es demasiado corto", no el +0.116 de BTC.
     *
     * ⚠️ Ojo con la precedencia de getPositionTimeoutMin: al declarar un valor
     * propio, la variable global PAPER_BOT_TIMEOUT_MIN deja de aplicar a esta
     * estrategia. Y el Real Bot ignora esto si REAL_BOT_TIMEOUT_MIN está seteada
     * en Railway — hay que revisarlo ahí o el cambio queda a medias.
     */
    positionTimeoutMin: 480,
  },
  // RETIRADA el 2026-08-31. Nunca generó una sola señal en 3.652 ciclos, y no
  // por falta de oportunidades: su stop se colocaba 0.05% fuera del canal
  // mientras el filtro exigía un riesgo mínimo de 0.50%, de modo que el riesgo
  // máximo alcanzable (0.20%) era el 40% del mínimo exigido. La condición era
  // aritméticamente imposible.
  //
  // Al corregir eso y backtestearla, tampoco tenía edge: cinco diseños de
  // reversión (toque de banda, falso rompimiento, Bollinger, estiramiento de
  // EMA, RSI extremo) × dos temporalidades dieron avgR negativo INCLUSO ANTES
  // de comisiones, con aciertos de 17-48% contra un equilibrio de ~55%.
  //
  // El hallazgo de fondo, que conviene no re-litigar: la reversión a la media SÍ
  // ocurre en BTC, pero tras excursiones adversas de mediana 1.3 ATR y p90 6.3
  // ATR. Un stop de 1.5 ATR corta el 47% de los casos antes de que llegue. No es
  // que el rango no se pueda operar: es que un trade CON STOP es la herramienta
  // equivocada para hacerlo. Para eso está el grid, que aguanta la excursión
  // porque no tiene stop.
  SCALP_5M_RANGE: {
    id: 'SCALP_5M_RANGE',
    label: '↔️ Rango (SCALP_5M_RANGE) — retirada',
    botSettingKey: 'scalpRangeBotEnabled',
    paperOnly: true,
    retired: true,
  },
  SCALP_5M_BREAKOUT: {
    id: 'SCALP_5M_BREAKOUT',
    label: '🚀 Ruptura (SCALP_5M_BREAKOUT)',
    botSettingKey: 'scalpBreakoutBotEnabled',
    paperOnly: true,
    /**
     * 480 min, igual que SCALP_5M y SCALP_15M. Hasta el 2026-09-11 caia al
     * default de 45 y era la unica de las cinco de paper con otra regla de
     * salida, lo que hacia que la tarjeta de comparacion —donde se decide—
     * mostrara manzanas contra naranjas.
     *
     * El barrido de PULLBACK sobre BTC (un ano, 794 trades, concluyente en los
     * cuatro tramos) dice que el timeout no cambia el veredicto: -0.207R a 45
     * min, -0.170R a 480. Se alarga por comparabilidad, no porque rescate nada.
     *
     * Felipe decidio el 2026-09-11 mantener las dos operativas pese al backtest,
     * para ver como se comportan ahora que paper y backtest por fin miden lo
     * mismo (sin el sesgo de comisiones ni el de entrada fantasma).
     *
     * OJO al leer sus numeros: los trades anteriores a esta fecha cerraban a los
     * 45 min. Un escalon en las metricas alrededor del 11-sep es este cambio.
     */
    positionTimeoutMin: 480,
    /**
     * RETIRADA el 2026-09-30, el mismo dia que PULLBACK y por una razon
     * distinta: a PULLBACK se la pudo declarar mala, a esta no se la pudo
     * declarar nada. Sus trades NO se borran; sale de
     * PAPER_COMPARISON_STRATEGIES para no arrastrar una muestra congelada.
     *
     * 12 configuraciones pre-registradas (BTC/ETH/SOL x 5m/15m x desarrollo y
     * holdout): NINGUNA con el intervalo de +-2 errores estandar fuera del
     * cero. 8 de 12 con avgR neto negativo. Holdout con los tres simbolos
     * juntos, n=199: -0.131 +-0.137. Desarrollo: -0.007, o sea nada.
     *
     * Lo decisivo no es el signo, es la FRECUENCIA. El filtro de squeeze
     * descarta el 89% de las velas, asi que son ~0.3 trades al dia en un
     * simbolo. Para un intervalo de +-0.10R hacen falta 374 trades: 3.3 anos.
     * Una estrategia que no se puede evaluar antes de 2029 no se deja
     * corriendo a la espera de datos que no van a llegar.
     *
     * Su comision pesa 0.09-0.15R, bastante mejor que los 0.19-0.22R de
     * PULLBACK. No alcanzo porque el edge BRUTO del holdout tambien es
     * negativo (-0.06 BTC, -0.13 ETH, +0.22 SOL con n=47).
     *
     * Detalle que conviene recordar: parecia viva solo porque la compuerta de
     * revision pide 10 trades cerrados y llevaba 9. Nunca llego a ser revisada
     * por el propio sistema en los ~4 meses que estuvo corriendo.
     */
    retired: true,
  },
  // Recomendación sobre gráfico diario, para operar a mano. paper-only no por
  // ser experimental sino por diseño: el bot nunca la ejecuta.
  SWING_1D: {
    id: 'SWING_1D',
    // La fuente real es SWING_1D_SYMBOLS en strategyThresholds.ts, que es lo que
    // itera su cron. Se repite acá porque importarlo crearía un ciclo entre los dos
    // archivos de config; `simbolosDe()` lo advierte.
    simbolos: ['BTC', 'ETH', 'BNB', 'PAXG'],
    label: '📆 Diario (SWING_1D)',
    botSettingKey: 'swing1dBotEnabled',
    paperOnly: true,
    // 9 velas diarias. Con el default de 45 minutos, el paper bot cerraría el
    // plan antes de que cierre su primera vela diaria y la estrategia nunca
    // podría medirse.
    positionTimeoutMin: 9 * 24 * 60,
    /**
     * El "apalancamiento sugerido" de la propia recomendación. Con stops de
     * 1.5-8%, a 3x el riesgo por trade queda en 5-24% del margen. Felipe,
     * 2026-09-15.
     */
    paperLeverage: 3,
  },
  SCALP_5M_PULLBACK: {
    id: 'SCALP_5M_PULLBACK',
    label: '🎯 Retroceso (SCALP_5M_PULLBACK)',
    botSettingKey: 'scalpPullbackBotEnabled',
    paperOnly: true,
    /**
     * 480 min, igual que SCALP_5M y SCALP_15M. Hasta el 2026-09-11 caia al
     * default de 45 y era la unica de las cinco de paper con otra regla de
     * salida, lo que hacia que la tarjeta de comparacion —donde se decide—
     * mostrara manzanas contra naranjas.
     *
     * El barrido de PULLBACK sobre BTC (un ano, 794 trades, concluyente en los
     * cuatro tramos) dice que el timeout no cambia el veredicto: -0.207R a 45
     * min, -0.170R a 480. Se alarga por comparabilidad, no porque rescate nada.
     *
     * Felipe decidio el 2026-09-11 mantener las dos operativas pese al backtest,
     * para ver como se comportan ahora que paper y backtest por fin miden lo
     * mismo (sin el sesgo de comisiones ni el de entrada fantasma).
     *
     * OJO al leer sus numeros: los trades anteriores a esta fecha cerraban a los
     * 45 min. Un escalon en las metricas alrededor del 11-sep es este cambio.
     */
    positionTimeoutMin: 480,
    /**
     * RETIRADA el 2026-09-30. Sus trades NO se borran de la base: sale de
     * PAPER_COMPARISON_STRATEGIES para que no arrastre una muestra congelada por
     * los tableros, y ahi se queda disponible para consultarla.
     *
     * Negativa en 5m Y en 15m, en BTC, ETH y SOL, en desarrollo y en holdout:
     * 4 de 24 tramos positivos sobre ~10.000 trades simulados. BTC holdout con
     * datos frescos: 5m -0.233 +-0.056 (intervalo -0.345 a -0.121, excluye el
     * cero), 15m -0.244.
     *
     * El 15m no la rescata porque solo mejora UNA de las dos cosas: el costo
     * baja de 0.215R a 0.189R pero el edge bruto no se mueve (+0.05 a +0.06).
     * En SCALP_5M el paso a 15m mejoro las dos y por eso ahi si funciono.
     *
     * La raiz es su stop: el mas ajustado del proyecto, ~0.47% del precio, asi
     * que la comision pesa 0.19-0.22R contra 0.034R de SWING_1D. Con un edge
     * bruto de +0.05R no hay nada que alcance.
     *
     * Sobre la muestra en vivo, que venia POSITIVA (+0.075R en 24 trades) y por
     * eso costo decidir: el backtest corrido sobre ESAS MISMAS dos semanas da
     * -0.022. No habia contradiccion entre el backtest y la realidad, habia una
     * diferencia entre dos periodos.
     */
    retired: true,
  },
  /**
   * SWING_1H — registrada el 2026-09-09 para arreglar dos daños concretos.
   *
   * Estaba deliberadamente FUERA del registro (ver el comentario de arriba), y
   * la intención era buena: comparte el flag de SCALP_5M y tiene otro ciclo de
   * vida. Pero openPaperPositionFromSignal resuelve así la estrategia:
   *
   *   const strategy = STRATEGIES[signal.strategy] ? signal.strategy : 'SCALP_5M';
   *
   * Al no estar registrada, TODA señal SWING_1H caía al default. Consecuencias
   * medidas en producción el 2026-09-09:
   *
   * 1. Doce posiciones de SWING_1H quedaron guardadas como SCALP_5M, o sea el
   *    10% de las 118 de SCALP_5M. Sus estadísticas están contaminadas con
   *    trades de otra estrategia y de otra temporalidad.
   *
   * 2. Peor: heredaban el timeout de SCALP_5M. Un plan con maxLifeHours=12 se
   *    cerraba a los 45 MINUTOS. Cinco de trece murieron así, a los 45-46 min
   *    exactos. Nunca llegó a operar la estrategia que dice ser.
   *
   * Se registra con la clave de settings de SCALP_5M para preservar el quirk
   * documentado —getScalpBotEnabled() es literalmente getBotSetting con esa
   * clave, así que el camino genérico da lo mismo— y con su horizonte propio.
   *
   * Se agrega a PAPER_COMPARISON_STRATEGIES el mismo día: no verla fue lo que
   * permitió que operara mal durante meses sin que nadie lo notara. La salvedad
   * sobre sus primeros 13 trades está anotada junto a esa lista.
   */
  SWING_1H: {
    /**
     * ── RETIRADA el 2026-10-11 ────────────────────────────────────────────────
     * Parte del corte con que arranca la "version beta": sólo opera lo que tiene
     * backtest positivo, y se decide por celda estrategia x token, no por
     * estrategia. Ver la matriz de 42 celdas en DECISIONES.md.
     */
    /**
     * Tambien BTC-only. **-0.252** [-0.342, -0.162] sobre n=312, 0 de 4 tramos,
     * y -0.337 en vivo. Es la peor de las estrategias de tendencia medidas.
     *
     * Ironia util: fue la ultima en volverse medible (el 2026-10-11 se extrajo su
     * motor a `evaluateSwing` para poder simularla) y lo primero que la medicion
     * mostro fue que habia que apagarla. Operaba a ciegas desde el principio.
     *
     * El motor NO se borra: `evaluateSwing` queda, y el backtest la soporta. Si
     * alguna vez hay motivo para volver a mirarla, se mide antes de prenderla.
     */
    retired: true,
    id: 'SWING_1H',
    simbolos: ['BTC'],
    label: '📐 Plan 1H (SWING_1H)',
    botSettingKey: 'scalpBotEnabled',
    paperOnly: true,
    /** 12 horas, igual que SWING_1H_THRESHOLDS.maxLifeHours. */
    positionTimeoutMin: 12 * 60,
    /** Stop típico ~1% (1×ATR 4h): a 5x son ~5% del margen por trade. Felipe, 2026-09-15. */
    paperLeverage: 5,
    /**
     * Única estrategia cuyo TRIGGERED lo declara swingTriggerWatcher.ts en el
     * cruce del entry. Con la confirmación activada no podía abrir ni una
     * posición; ver el comentario del campo en StrategyDef.
     */
    requiereConfirmacionDeRuptura: false,
  },
  /**
   * SCALP_15M — la misma lógica de SCALP_5M sobre velas de 15 minutos.
   *
   * Entra PAPER-ONLY el 2026-09-10. El motivo de no cambiarle la temporalidad a
   * SCALP_5M directamente: es la que alimenta al Real Bot con dinero real, y
   * cambiársela de golpe sería reemplazar la estrategia entera apoyándose en un
   * backtest. Corriendo las dos en paralelo, en unas semanas hay comparación
   * medida en vez de argumentada.
   *
   * La evidencia está en SCALP_15M_THRESHOLDS. Resumen: +0.072 contra +0.001 en
   * BTC, +0.184 contra +0.057 en ETH, +0.167 contra +0.115 en SOL; concluyente
   * en los tres y validado fuera de muestra.
   *
   * Timeout 480 min, EL MISMO que SCALP_5M, aunque el barrido diga que en 15m
   * el óptimo está entre 240 y 720. Es deliberado: con el mismo timeout, la
   * diferencia entre las dos estrategias en paper aísla la temporalidad. Si
   * además cambiara el timeout, no habría forma de saber a qué atribuir la
   * diferencia. El óptimo se ajusta después, con datos propios.
   *
   * Su propio flag de settings, a diferencia de SWING_1H: quiero poder apagarla
   * sin apagar la que opera en real.
   */
  SCALP_15M: {
    /**
     * ── RETIRADA el 2026-10-11 ────────────────────────────────────────────────
     * Parte del corte con que arranca la "version beta": sólo opera lo que tiene
     * backtest positivo, y se decide por celda estrategia x token, no por
     * estrategia. Ver la matriz de 42 celdas en DECISIONES.md.
     */
    /**
     * No se retira por ser mala —LINK +0.104** y AVAX +0.094** son celdas con
     * evidencia fuerte— sino porque **sus tokens buenos estan mejor cubiertos en
     * 1h**, y mantener las dos duplicaria la operacion sobre el mismo movimiento:
     * esta medido que el 39% de los trades de 30m tiene uno de 15m abierto a menos
     * de 30 minutos y en la misma direccion.
     *
     * Su BTC si era malo de verdad: -0.087 [-0.168, -0.006], 0/4 tramos, -0.348 en
     * vivo.
     */
    retired: true,
    id: 'SCALP_15M',
    tp1MultR: 1.5,
    // BTC y SOL desde el principio; UNI y ADA desde el 2026-09-30 (ver el cron,
    // que documenta el barrido de 14 símbolos del que salieron).
    simbolos: ['BTC', 'SOL', 'UNI', 'ADA'],
    label: '⏱️ Tendencia 15m (SCALP_15M)',
    botSettingKey: 'scalp15mBotEnabled',
    paperOnly: true,
    positionTimeoutMin: 480,
  },
  /**
   * El MISMO motor que SCALP_5M y SCALP_15M (evaluateScalp5m), sobre velas de 30
   * minutos. Se AGREGA, no reemplaza: 15m sigue corriendo, así que las dos quedan
   * en paralelo sobre los mismos símbolos y la única variable es la temporalidad.
   *
   * El 2026-09-30 un barrido de 30 corridas (6 símbolos x 15m/30m/1h x desarrollo
   * y holdout) mostró que la mejora con la temporalidad es MONÓTONA. Holdout, avgR
   * neto ponderado de los 6 símbolos: 15m +0.097 (n=1765), 30m +0.151 (n=1095),
   * 1h +0.301 (n=565). En desarrollo sube en 6 de 6 símbolos.
   *
   * El mecanismo son las dos cosas a la vez, igual que en el paso 5m→15m: el edge
   * bruto sube (+0.198→+0.246) y el costo de comisión baja (0.101→0.094R), porque
   * el stop mediano pasa de 1.02% a 1.12% del precio. En la composición de cierres
   * se ve directo: el SL cae de 28.4% a 26.7% y el TP2 sube de 10.2% a 13.0%.
   * Menos stops y más corridas largas, con más TIMEOUT como precio (5.2%→8.6%).
   *
   * Por qué 30m y no 1h, que en el backtest sale mejor: a 1h este motor empieza a
   * pisar el terreno de SWING_1H, que ya corre con otro motor y otro contexto, y su
   * n por símbolo baja a 76-110. 30m es el paso que se puede atribuir.
   *
   * OJO al leer sus números: **no hay un solo trade en vivo en 30m**. Todo lo de
   * arriba es backtest. Lo que decide es la muestra en vivo, y recién empieza.
   */
  /**
   * El MISMO motor de tendencia (evaluateScalp5m) sobre velas de 1 hora. Se
   * AGREGA, no reemplaza: 15m y 30m siguen corriendo.
   *
   * ⚠️ NO es SWING_1H. Son dos estrategias distintas sobre la misma vela de 1
   * hora: SWING_1H mira cinco series y busca swings; esta es el motor de
   * tendencia de los scalps, un escalón más arriba. Comparten la temporalidad y
   * nada más, y conviene tenerlo presente al leer un tablero donde las dos
   * aparecen con "1H" en el nombre.
   *
   * ── Qué la sostiene (2026-10-11) ──────────────────────────────────────────
   * La escala de temporalidad medida con el modelo corregido —compuerta y
   * llenado separados, ver deslizamientoExtraR en backtest/types.ts— sobre 9
   * símbolos y la ventana de desarrollo:
   *
   *   15m +0.051 (n=6615) → 30m +0.121 (n=3381) → 1h +0.188 (n=1323)
   *
   * Monótona en 8 de 9 símbolos y positiva en 9 de 9 a 1h.
   *
   * Y el holdout, con la configuración PRE-REGISTRADA antes de mirarlo (ver el
   * commit 5fa1284, que precede al resultado a propósito):
   *
   *   ADA  +0.235 [+0.051, +0.418]  n=100   3/4 tramos
   *   UNI  +0.211 [+0.021, +0.402]  n= 90   4/4
   *   NEAR +0.236 [-0.035, +0.506]  n= 43   3/4
   *   DOGE +0.133 [-0.070, +0.336]  n=100   3/4
   *   AVAX -0.007 [-0.205, +0.192]  n= 84   2/4
   *   ponderado +0.157 (n=417), 4 de 5 positivos
   *
   * Que el holdout (+0.157) no colapse contra desarrollo (+0.188) es la señal
   * que importa: un sobreajuste se derrumba al salir de muestra.
   *
   * El mecanismo estaba entendido ANTES de medir, lo que lo hace más creíble que
   * un hallazgo ciego: el stop más ancho hace que la comisión pese menos Y el
   * edge bruto sube. Es la misma razón por la que el diario funciona donde el
   * intradía no.
   *
   * ── Lo que NO está validado, y conviene leer antes de ampliarla ───────────
   * · El holdout valida la TEMPORALIDAD fuera de muestra en el tiempo. NO valida
   *   la elección de símbolos: estos 5 salieron de un conjunto elegido por
   *   rendimiento en desarrollo, así que el NIVEL está sesgado hacia arriba y no
   *   se puede extrapolar a símbolos nuevos. La PENDIENTE de la escala sí está
   *   limpia, porque compara cada símbolo contra sí mismo.
   * · **El holdout de esta configuración ya se usó.** Una variante futura
   *   necesita su propia ventana reservada.
   * · BTC queda AFUERA a propósito: es el peor símbolo en las tres
   *   temporalidades (-0.095 / -0.014 / +0.046).
   * · El deslizamiento de 1h no está medido. Se hereda el de 30m, que es
   *   conservador para esta punta (ver DESLIZAMIENTO_REAL_R).
   * · **No hay un solo trade en vivo.** Todo lo de arriba es backtest.
   */
  SCALP_1H: {
    id: 'SCALP_1H',
    /**
     * Los 14 tokens de los que hay velas. Decidido con Felipe el 2026-10-11.
     *
     * Arranca con TODOS y no sólo con los 6 de evidencia fuerte, a pedido suyo:
     * ya no queda holdout limpio para esta familia, así que la única evidencia
     * independiente que podemos generar es HACIA ADELANTE, y con 14 tokens la
     * muestra se junta más rápido. El costo aceptado es que 8 entran con
     * evidencia débil.
     *
     * ── avgR ESPERADO por token, escrito ANTES de tener un solo trade ─────────
     * Desarrollo 2023-09-10 → 2025-09-09, modelo corregido, `**` = el intervalo
     * de ±2 EE no toca el cero. Esto existe para que en dos meses la lectura sea
     * "esperábamos +0.244 en ADA y dio X" en vez de "parece que anda":
     *
     *   NEAR +0.414**   AVAX +0.287**   UNI  +0.278**   DOGE +0.264**
     *   ADA  +0.244**   ETH  +0.243**   LTC  +0.170     SOL  +0.157
     *   DOT  +0.151     LINK +0.140     XRP  +0.124     BTC  +0.046
     *   TRX  +0.046     BNB  +0.033
     *
     * ⚠️ Esos numeros son la cota CONSERVADORA. Se midieron con la compuerta de
     * 0.25R puesta, y la primera posicion real (#282, LTC, 12-oct) abrio por el
     * camino PIPELINE_NACIDA_TRIGGERED_SIN_GUARDAS, que NO la aplica: deslizo
     * 0.05R en vez de >=0.25R. Medido en desarrollo, la otra cota es:
     *
     *   con guarda (0.25+0.12)  ponderado +0.160  n=2280  14/14 positivos
     *   sin guarda (0+0.05)     ponderado +0.226  n=3058  14/14 positivos
     *
     * Con la mezcla observada en SCALP_30M (~75% con guarda / 25% sin) el esperado
     * seria ~+0.177. O sea que la discrepancia corre A FAVOR, al reves de lo que
     * paso con SWING_1H — ahi la compuerta escondia perdedoras de -0.97R, y aca
     * domina el efecto contrario: entrar 0.32R mas cerca deja el objetivo mucho
     * mas alcanzable.
     *
     * El 75/25 sale de 12 trades de otra estrategia, asi que es un indicio y no un
     * dato. Cada posicion guarda su `openedFrom`, asi que la mezcla REAL de esta
     * estrategia se puede medir cuando la beta junte muestra, y recien ahi vale
     * elegir cual de las dos cotas usar como referencia.
     *
     * BTC y BNB entran a pedido de Felipe para seguir el movimiento, sabiendo
     * que son los dos más flojos y que sus intervalos cruzan el cero.
     */
    simbolos: ['ADA', 'AVAX', 'BNB', 'BTC', 'DOGE', 'DOT', 'ETH', 'LINK', 'LTC', 'NEAR', 'SOL', 'TRX', 'UNI', 'XRP'],
    label: '🕐 Tendencia 1h (SCALP_1H)',
    botSettingKey: 'scalp1hBotEnabled',
    /**
     * Sólo paper desde el 2026-11-18 (decisión de Felipe del 12-nov, ver DECISIONES.md):
     * sin edge con el backtest fiel. Operó en real del 18-oct al 12-nov (DOGE/LTC) como
     * prueba de producción. Hasta este cambio el candado era sólo REAL_BOT_ENABLED=false
     * en prod: al volver a encender el real (para TREND_1D) habría vuelto a operar.
     * En la demo SÍ sigue, como prueba (Felipe, 19-nov): REAL_BOT_ESTRATEGIAS_DEMO de dev
     * la nombra a propósito y elegibleParaReal la deja pasar sólo con TESTNET=true.
     */
    paperOnly: true,
    positionTimeoutMin: 480,
    /** El mismo que 15m y 30m: lo que se midió es esta configuración. */
    tp1MultR: 1.5,
    revision: {
      fase: 'INFORMATIVA',
      desde: '2026-11-12',
      motivo: 'Sin edge: el corte de noviembre mostró que el backtest fiel predice lo vivo, y sus 2 años mandan. Fuera del real; el paper sigue para validar el backtest. No se ajusta (DECISIONES.md, 12-nov).',
      esperadoR: -0.128,
      esperadoFuente: 'backtest fiel de 2 años, 14 tokens',
    },
  },
  SCALP_30M: {
    id: 'SCALP_30M',
    /**
     * Sólo SOL desde el 2026-10-11. BTC sale porque no tiene evidencia a favor
     * en 30m (-0.031, el intervalo cruza el cero) y en vivo dio -0.743 en las 8
     * posiciones posteriores al cambio de TP1.
     *
     * SOL se queda porque es la celda de 30m con mejor evidencia: **+0.157**
     * [+0.048, +0.265] sobre n=427 y 4/4 tramos. Es también la única razón por la
     * que esta estrategia sigue viva: su 1h da +0.157 pero con el intervalo
     * cruzando el cero, así que para SOL la temporalidad no está resuelta y
     * conviene tener las dos corriendo para poder compararlas.
     *
     * ⚠️ SOL queda operado por SCALP_30M **y** por SCALP_1H. Es solapamiento
     * deliberado por lo de arriba, pero las dos muestras de SOL NO son
     * independientes y no se pueden sumar.
     */
    tp1MultR: 1.5,
    // Los mismos que 15m a propósito: así la única variable entre las dos es la
    // temporalidad.
    simbolos: ['SOL'],
    label: '🕕 Tendencia 30m (SCALP_30M)',
    botSettingKey: 'scalp30mBotEnabled',
    /**
     * Habilitada para el Real Bot el 2026-10-02, con $25 a 10x y el cupo global en
     * 2 (comparte exposición con SCALP_5M, no se suma a ella).
     *
     * Es la primera estrategia que llega a real decidida por el backtest y no por
     * la muestra en vivo, así que conviene ser explícito sobre qué la sostiene y
     * qué no.
     *
     * LO QUE LA SOSTIENE: holdout de un año, BTC +0.153 ±0.146 y SOL +0.170 ±0.159,
     * los dos con el intervalo por encima del cero y 4 de 4 tramos positivos. En el
     * barrido de temporalidades fue mejor que 15m y que 5m en los dos símbolos y en
     * las DOS ventanas, que es la única de las comparaciones que no se da vuelta.
     *
     * LO QUE NO: su muestra en vivo son 4 posiciones. No decide nada todavía. Si en
     * las próximas semanas contradice al backtest, gana la muestra en vivo.
     *
     * Por qué no fue SCALP_15M en BTC, que era la candidata intuitiva: es la PEOR
     * de las siete medidas (holdout -0.020, 1 de 4 tramos) y su muestra en vivo
     * concuerda (-0.152R en 8 trades). Las dos fuentes apuntan al mismo lado.
     */
    // Sólo paper desde el 2026-11-18 (Felipe): sin edge con el backtest fiel (−0.123,
    // DECISIONES.md 2026-10-13). Lo de arriba es la historia de por qué se eligió SOL.
    paperOnly: true,
    positionTimeoutMin: 480,
  },
  TREND_1D: {
    id: 'TREND_1D',
    /**
     * Tendencia diaria sin techo: canal de Donchian 20/10, stop inicial 2×ATR(20),
     * a favor de la EMA200 diaria, los dos sentidos, máx 5 por dirección. Lo
     * primero del proyecto que pasa desarrollo + control nulo + holdout
     * (DECISIONES.md, 2026-10-20: n=567 +0.545R; holdout n=107 +0.256R). Lógica
     * pura en lib/strategy/tendencia1d.ts, con test de paridad contra el backtest.
     *
     * Vive de pocas tendencias enormes (las 10 mejores = 96% de la ganancia):
     * perderse una arruina el año. No apagarla por una mala racha de meses — es
     * lo esperable (26 de 63 meses positivos en desarrollo).
     */
    simbolos: ['ADA', 'AVAX', 'BNB', 'BTC', 'DOGE', 'DOT', 'ETH', 'LINK', 'LTC', 'NEAR', 'SOL', 'TRX', 'UNI', 'XRP'],
    label: '🌊 Tendencia diaria (TREND_1D)',
    botSettingKey: 'trend1dBotEnabled',
    /**
     * Apta para real desde el 2026-11-18 (Felipe): la única que pasó su pre-registro
     * completo con el backtest fiel (desarrollo, nulo y holdout). Primero en la demo
     * (REAL_BOT_ESTRATEGIAS_DEMO); contra la cuenta real sólo opera si además
     * REAL_BOT_ENABLED=true y el token está en REAL_BOT_SIMBOLOS.
     */
    paperOnly: false,
    gestionPropia: true,
    revision: {
      fase: 'FOCO',
      desde: '2026-11-18',
      motivo: 'La única que pasó su pre-registro completo con el backtest fiel. Camino a real: primero la demo.',
    },
    // Stops de 2×ATR diario (5-12% del precio): a 3x el stop cuesta 15-36% del
    // margen y la liquidación queda lejos. El R no cambia con esto, sólo los dólares.
    paperLeverage: 3,
  },
  TREND_4H: {
    id: 'TREND_4H',
    /**
     * Las MISMAS reglas que TREND_1D contadas en velas de 4h (canal 20/10 velas,
     * EMA200 y ATR(20) de 4h). Pasó su pre-registro el 2026-10-20 (DECISIONES.md,
     * ec899c9): desarrollo n=3568 +0.231R; holdout n=808 +0.087R, positivo pero NO
     * distinguible de cero. Correlación mensual con TREND_1D −0.16.
     *
     * SÓLO PAPER, como observación (767e4da): sumarla mejora el desarrollo pero no el
     * holdout, donde tuvo una racha que el límite no arregla. Cupo PROPIO de 3 por
     * dirección (el compartido con 1D es el peor). Sin planes de real hasta que la
     * muestra en vivo diga algo. Espera rachas largas: en el backtest hubo 58
     * operaciones perdedoras seguidas sumando los 14 tokens.
     */
    simbolos: ['ADA', 'AVAX', 'BNB', 'BTC', 'DOGE', 'DOT', 'ETH', 'LINK', 'LTC', 'NEAR', 'SOL', 'TRX', 'UNI', 'XRP'],
    label: '🌊 Tendencia 4h (TREND_4H)',
    botSettingKey: 'trend4hBotEnabled',
    paperOnly: true,
    gestionPropia: true,
    paperLeverage: 3,
  },
  TREND_4H_T7: {
    id: 'TREND_4H_T7',
    /**
     * TREND_4H con tope de 7 días (42 velas de 4h). La aprobó la factory de backtesting
     * (fguzman01/backtesting-strategies, spec 2026-11-02-trend4h-tope-7d, data/factory/approved.json):
     * desarrollo 2017-08→2025-09 n=4631 +0.245R [+0.178, +0.312], holdout n=916 +0.036R [−0.094, +0.166].
     * El holdout es débil (sin las 10 mejores −0.095) y ya se había mirado con TREND_4H, así que
     * SÓLO PAPER, al lado de TREND_4H (mismas entradas, cupo propio de 3 por dirección) para
     * comparar en vivo con y sin tope. Mediana de duración en el backtest: 3 días.
     *
     * Apta para real desde el 2026-12-09 (Felipe): con poca plata y margen propio
     * (REAL_BOT_MARGEN_PCT_POR_ESTRATEGIA, 5% contra el 10% de TREND_1D), sin esperar
     * meses de muestra. Decisión de negocio, no evidencia: el holdout sigue débil.
     */
    simbolos: ['ADA', 'AVAX', 'BNB', 'BTC', 'DOGE', 'DOT', 'ETH', 'LINK', 'LTC', 'NEAR', 'SOL', 'TRX', 'UNI', 'XRP'],
    label: '🌊 Tendencia 4h tope 7d (TREND_4H_T7)',
    botSettingKey: 'trend4hT7BotEnabled',
    paperOnly: false,
    gestionPropia: true,
    revision: {
      fase: 'FOCO',
      desde: '2026-11-18',
      motivo: 'Aprobada por la factory con holdout débil. Pregunta abierta: ¿el tope de 7 días mejora a TREND_4H?',
    },
    paperLeverage: 3,
  },
};

// Sin RANGE, PULLBACK ni BREAKOUT: las tres están retiradas y aparecer en las
// comparaciones con n congelado para siempre sólo agrega ruido a los tableros y
// a las compuertas de revisión. Sus trades siguen en la base — quedan fuera de
// la comparación, no borrados.
//
// Con esto quedan cuatro estrategias vivas. Las tres retiradas eran de scalp en
// 5m y las tres murieron por lo mismo: un stop ajustado hace que la comisión
// pese 0.1-0.2R, y ninguna tenía un edge bruto que lo cubriera.
//
// SWING_1H entra el 2026-09-09, con una salvedad que conviene tener presente al
// mirar sus números: sus primeros 13 trades se produjeron con el timeout de
// SCALP_5M (45 min) sobre un plan cuyo horizonte son 12 horas, porque la
// estrategia no estaba registrada. Cinco de esos trece murieron por tiempo a
// los 45-46 minutos. Esos trades no representan a la estrategia.
//
// Se agrega igual porque no verla era peor: durante meses opero mal y nadie lo
// noto justamente porque no aparecia en ningun tablero. Las compuertas de
// revisión (30 trades, 5 días distintos) protegen de actuar sobre esa muestra.
export const PAPER_COMPARISON_STRATEGIES: StrategyId[] = [
  'SCALP_5M',
  'SWING_1D',
  'SWING_1H',
  'SCALP_15M',
  'SCALP_30M',
  'SCALP_1H',
  'TREND_1D',
  'TREND_4H',
  'TREND_4H_T7',
];

/**
 * ¿Un WAITING del mismo setup refresca la fila que ya existe, en vez de insertar
 * una nueva?
 *
 * Sin esto, un setup que sigue vigente crea una fila por ciclo del cron. El
 * 2026-09-30 se midió en producción: de las 100 filas más recientes de
 * SCALP_15M, **84 eran duplicados**. Un solo setup de BTC LONG en 84883.6 tenía
 * 44 filas, una cada dos minutos exactos. Las 1022 'señales generadas' que
 * reportaba su diagnóstico eran en realidad ~165 setups.
 *
 * No cuesta dinero —las posiciones se abren una sola vez— pero arruina todo lo
 * que se cuenta: la tasa de señal del diagnóstico, el historial del dashboard y
 * el ranking de estrategias. Felipe lo notó desde el otro lado: dijo que no veía
 * las señales de 15m, y el problema era el contrario, que había demasiadas.
 *
 * Es un Record exhaustivo y no una lista de `if`s a propósito. La condición vivía
 * escrita a mano en signalPipeline.ts (`strategy === 'SCALP_5M' || ...`) y quedó
 * corta cuando se agregó SCALP_15M. Dos líneas más arriba, ese mismo archivo ya
 * documenta esa lección para OTRA lista que se había quedado corta igual. Con un
 * Record<StrategyId, boolean>, agregar una estrategia al registro sin decidir
 * esto rompe la compilación en vez de fallar callado.
 *
 * `false` por dos razones distintas: las que nacen TRIGGERED no tienen WAITING
 * que deduplicar, y las SWING tienen su propio control (Plan Único en 1H).
 */
const DEDUPE_WAITING_POR_SETUP: Record<StrategyId, boolean> = {
  SCALP_5M: true,
  SCALP_15M: true,
  SCALP_30M: true,
  SCALP_1H: true,
  SCALP_5M_RANGE: true,
  // Nacen TRIGGERED: no pasan por WAITING. Retiradas, además.
  SCALP_5M_BREAKOUT: false,
  SCALP_5M_PULLBACK: false,
  // Tienen su propio ciclo de vida, con aviso de expiración y Plan Único.
  SWING_1H: false,
  SWING_1D: false,
  // Gestiona sus propias señales y posiciones (ver `gestionPropia`).
  TREND_1D: false,
  TREND_4H: false,
  TREND_4H_T7: false,
};

export function deduplicaWaitingPorSetup(strategy: string): boolean {
  return DEDUPE_WAITING_POR_SETUP[strategy as StrategyId] ?? false;
}

/**
 * Símbolos que opera una estrategia. Vacío si no está registrada o no opera.
 *
 * OJO con SWING_1D: su cron itera `SWING_1D_SYMBOLS` de strategyThresholds.ts, y
 * esta lista es una copia. No se importa de allá porque strategyThresholds ya
 * importa de acá y sería un ciclo. Si alguna vez se tocan los símbolos del diario,
 * hay que tocar los dos lugares.
 */
/**
 * Multiplicador de TP1 sobre el riesgo. 1 para lo no declarado, que es lo que el
 * motor hacía antes de que esto existiera: una estrategia nueva no cambia de
 * comportamiento por omisión.
 */
export function tp1MultRDe(strategy: string): number {
  return STRATEGIES[strategy as StrategyId]?.tp1MultR ?? 1;
}

export function simbolosDe(strategy: string): readonly string[] {
  return STRATEGIES[strategy as StrategyId]?.simbolos ?? [];
}

export function getStrategyDef(strategy: string): StrategyDef | undefined {
  return STRATEGIES[strategy as StrategyId];
}

/** Estrategias retiradas no generan señales. Desconocida = no retirada. */
export function isRetired(strategy: string): boolean {
  return STRATEGIES[strategy as StrategyId]?.retired === true;
}

/**
 * Los ids de las estrategias que NO están retiradas.
 *
 * Derivado del registro y no escrito a mano: cualquier consulta o tablero que
 * necesite "todas las que operan hoy" pide esto, y agregar o retirar una no
 * obliga a acordarse de los módulos que la listaban. Las listas paralelas que se
 * desactualizan son el modo de falla más repetido de este proyecto —
 * PAPER_COMPARISON_STRATEGIES, el dedupe de WAITING y los símbolos por
 * estrategia cayeron los tres en lo mismo.
 */
/** ¿Sus posiciones las maneja su propio job? Ver `gestionPropia` en StrategyDef. */
export function gestionaSusPosiciones(strategy: string | null | undefined): boolean {
  return !!(strategy && STRATEGIES[strategy as StrategyId]?.gestionPropia);
}

export function estrategiasVivas(): StrategyId[] {
  return (Object.keys(STRATEGIES) as StrategyId[]).filter(id => !STRATEGIES[id].retired);
}

/**
 * Si el paper bot debe exigir confirmación de ruptura antes de abrir.
 * Default true, también para estrategias no registradas: quitar la guarda es
 * una decisión por estrategia, no algo que se hereda por accidente.
 */
export function requiereConfirmacionDeRuptura(strategy: string): boolean {
  return STRATEGIES[strategy as StrategyId]?.requiereConfirmacionDeRuptura ?? true;
}

/** Safe-by-default: cualquier estrategia no registrada se trata como paper-only. */
export function isPaperOnly(strategy: string): boolean {
  return STRATEGIES[strategy as StrategyId]?.paperOnly ?? true;
}

/**
 * ¿Puede el bot real operar esta estrategia? La ÚNICA pregunta que deben hacer
 * los tres lugares que llaman al bot real (pipeline, puerta 2 del cron y el
 * propio realBot): si cada uno decide por su cuenta, divergen.
 *
 * Sí si el registro la declara apta (`paperOnly: false`), o si se la nombra en
 * `REAL_BOT_ESTRATEGIAS_DEMO` (lista separada por comas) **y** las órdenes van a
 * la cuenta demo (`BINANCE_FUTURES_TESTNET=true`). Esa segunda vía existe para
 * probar en dev, contra la demo, estrategias que en producción siguen en paper
 * (2026-10-15). Atada al flag de testnet a propósito: la misma variable puesta
 * por error en producción no habilita nada contra la cuenta real.
 */
/**
 * ¿Esta estrategia está habilitada para órdenes SÓLO porque se la nombró para la
 * demo? Los crons la usan para levantar su `soloPaper` por símbolo, que si no
 * frenaría la puerta 1 para todos los tokens que no están en SIMBOLOS_REALES.
 */
export function operaRealEnDemo(strategy: string): boolean {
  return isPaperOnly(strategy) && elegibleParaReal(strategy);
}

/**
 * Tope de deslizamiento de entrada, en R del plan (validación 3.9). Por encima no
 * se abre: con 1R+ de deslizamiento el TP1 queda pegado y el stop lejos.
 *
 * UNA sola definición para los tres lugares que la aplican —paper, real y el
 * pipeline (que no guarda señales que de entrada no pasarían)—. Estuvo copiada en
 * el paper y el real, y el 13-oct entró al paper tres días antes que al real: en
 * ese hueco la demo abrió DOT a 1.28R (TP1 +$2.66 arriesgando $53).
 *
 * 0.6R es el p75-p80 del deslizamiento medido en la puerta 2 antes del tope
 * (DESLIZAMIENTO_REAL_R en reviewConfig.ts), con holgura sobre los 0.37R del modelo.
 */
export const MAX_DESLIZAMIENTO_R = 0.6;

/** Deslizamiento de entrar a `precio` sobre el plan, en R del plan. + es peor. */
export function deslizamientoEnR(
  direction: string,
  entryPlan: number,
  stopPlan: number,
  precio: number,
): number {
  const riesgo = Math.abs(entryPlan - stopPlan);
  if (!(riesgo > 0)) return 0;
  return ((precio - entryPlan) / riesgo) * (direction === 'LONG' ? 1 : -1);
}

/**
 * ¿Este token puede ir a órdenes del Real Bot? UNA sola fuente de verdad
 * (2026-10-19): la variable REAL_BOT_SIMBOLOS (por omisión 'BTC'). En la demo,
 * todos. Antes había además listas fijas en los crons de 1h y 30m que frenaban
 * sólo la puerta 1, y la puerta 2 no las miraba: un token podía abrir por una
 * puerta y no por la otra, cosa que el paper no hace.
 */
export function simbolosParaReal(): string[] {
  return (process.env.REAL_BOT_SIMBOLOS ?? 'BTC')
    .split(',').map(x => x.trim().toUpperCase().replace(/USDT$/, '')).filter(Boolean);
}

export function simboloVaAReal(symbol: string): boolean {
  if (process.env.BINANCE_FUTURES_TESTNET === 'true') return true;
  return simbolosParaReal().includes(symbol.toUpperCase().replace(/USDT$/, ''));
}

/**
 * Margen (fracción del saldo) para una estrategia en el real. REAL_BOT_MARGEN_PCT_POR_ESTRATEGIA
 * = "TREND_1D=0.10,TREND_4H_T7=0.05" (2026-12-09, Felipe: la diaria con más margen que la de
 * 4h, que se mueve más). Sin entrada para la estrategia, `porOmision` (REAL_BOT_MARGEN_PCT).
 * Sigue siendo un TECHO: con el stop a más del 1% la posición se achica a 1R = margen x
 * apalancamiento x 1% (cantidadPorMargenConTope). realBot.ts lo calcula una vez por señal y lo
 * usan también el tope diario en USD, el aviso de desvío y la ejecución anotada (A11).
 */
export function margenPctPara(strategy: string, porOmision: number): number {
  for (const par of (process.env.REAL_BOT_MARGEN_PCT_POR_ESTRATEGIA ?? '').split(',')) {
    const [id, valor] = par.split('=').map(x => x?.trim());
    if (id && id.toUpperCase() === strategy.toUpperCase()) {
      const v = parseFloat(valor ?? '');
      if (Number.isFinite(v) && v > 0) return Math.min(1, v);
    }
  }
  return porOmision;
}

/**
 * ¿Está encendido el Real Bot? UNA sola lectura (A6, 2026-11-24): el puente de las
 * tendencias leía la variable por su cuenta, aparte de realBot.ts.
 */
export function isRealBotEnabled(): boolean {
  return process.env.REAL_BOT_ENABLED === 'true';
}

export function elegibleParaReal(strategy: string): boolean {
  // Dos condiciones previas, desde el 2026-10-16 (las cazaron los tests):
  //  · no registrada → nunca. Una estrategia desconocida cuenta como paper-only,
  //    así que nombrarla en REAL_BOT_ESTRATEGIAS_DEMO la habilitaba en la demo.
  //  · retirada → nunca. SCALP_5M sigue con paperOnly: false; que hoy no genere
  //    señales no puede ser lo único que la separa del dinero real.
  if (!STRATEGIES[strategy as StrategyId]) return false;
  if (isRetired(strategy)) return false;
  if (!isPaperOnly(strategy)) return true;
  if (process.env.BINANCE_FUTURES_TESTNET !== 'true') return false;
  const lista = (process.env.REAL_BOT_ESTRATEGIAS_DEMO ?? '')
    .split(',').map(s => s.trim().toUpperCase()).filter(Boolean);
  return lista.includes(strategy.toUpperCase());
}

/** Minutos sin TP1 antes de cerrar por tiempo, cuando no hay override. */
export const DEFAULT_POSITION_TIMEOUT_MIN = 45;

/**
 * Timeout de posición para una estrategia, en minutos. `0` desactiva.
 *
 * Hoy las cuatro usan el mismo valor **a propósito**: los 45 minutos salieron de
 * la tesis de SCALP_5M (9 velas de 5m; si el momentum no apareció, murió), y hay
 * razones a priori para pensar que RANGE o PULLBACK tienen horizontes más largos
 * — pero fijar cuatro valores con tres trades cada una es inventarlos, no
 * calibrarlos. Además, la regla compartida es lo que hace comparables a las
 * estrategias entre sí: con salidas distintas, una diferencia de avgR no se
 * puede atribuir a la lógica de entrada.
 *
 * El mecanismo queda montado para que diferenciar después sea cambiar una
 * variable de entorno, no un refactor. La evidencia para hacerlo sale de
 * `/api/analysis/timeout-sweep?strategy=<ID>` con ≥30 trades cerrados.
 *
 * Override por estrategia: `PAPER_BOT_TIMEOUT_MIN_SCALP_5M_PULLBACK=90`
 * Override global:         `PAPER_BOT_TIMEOUT_MIN=60`
 */
/**
 * Apalancamiento del paper bot para una estrategia. Misma precedencia que el
 * timeout: variable por estrategia → registro → global de bot_settings.
 *
 * El global viaja por parámetro porque vive en la base (bot_settings) y este
 * módulo es síncrono: quien llama ya lo tiene leído en su config.
 */
export function getPaperLeverageFor(strategy: string, globalLeverage: number): number {
  const perStrategy = process.env[`PAPER_BOT_LEVERAGE_${strategy}`];
  const propio = STRATEGIES[strategy as StrategyId]?.paperLeverage;
  const base = propio ?? globalLeverage;
  const raw = perStrategy !== undefined ? parseFloat(perStrategy) : base;
  return Number.isFinite(raw) && raw >= 1 && raw <= 125 ? raw : base;
}

export function getPositionTimeoutMin(strategy: string): number {
  const perStrategy = process.env[`PAPER_BOT_TIMEOUT_MIN_${strategy}`];
  const global = process.env.PAPER_BOT_TIMEOUT_MIN;

  // El default sale del registro cuando la estrategia declara su propio
  // horizonte. El override global se aplica sólo a las que NO lo declaran: un
  // PAPER_BOT_TIMEOUT_MIN=60 pensado para los scalps no debe cerrar un plan
  // diario a la hora.
  const propio = STRATEGIES[strategy as StrategyId]?.positionTimeoutMin;
  const base = propio ?? DEFAULT_POSITION_TIMEOUT_MIN;
  const elegido = perStrategy ?? (propio === undefined ? global : undefined) ?? String(base);

  const raw = parseFloat(elegido);
  return Number.isFinite(raw) && raw >= 0 ? raw : base;
}
