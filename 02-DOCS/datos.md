# Datos

## Fuente
**data.binance.vision** — zips mensuales oficiales de Binance (más los diarios del mes en curso).
Bajar dos años de velas de 1m por la API REST tarda horas; por zips, minutos. Es la misma fuente
que usa btc-signal-web (`scripts/bajar-klines-vision.py`).

| Mercado | Ruta base | Uso |
|---|---|---|
| Futuros USDⓈ-M | `data/futures/um` | default; lo que opera el bot |
| Spot | `data/spot` | activos sin historia en futuros (p. ej. PAXGUSDT, 6 años) |

**Fuera de Binance, sólo para medir (`bt.externos`, Felipe 2027-01-02, idea 54).** Velas de 1d de la API
pública de gráficos de Yahoo Finance para una lista cerrada (`bt.externos.TICKERS`): GLD, SLV, USO, CPER, SPY,
QQQ, IEF y EURUSD, USDJPY, GBPUSD, AUDUSD, USDBRL. Los ETF vienen ajustados por dividendos y splits (retorno
total); las divisas son precios medios, sin spread. Se guardan en `data/klines/externo-<SIMBOLO>-1d.csv` con el
formato de siempre y `results/externos/<SIMBOLO>.json` deja la fuente, el rango y las velas imposibles
corregidas (en las divisas viejas de Yahoo, 2–4,5 % de las velas). No responde desde las sesiones: se baja en
Actions (`evaluar.yml`; `externos-confirmar.yml` sólo confirma la fuente). Confirmado en Actions el 2027-01-02:
todas con velas hasta 2026-12-31; SPY, QQQ y USDJPY desde 2000, IEF desde 2002-07, GLD 2004-11, USO y SLV
2006-04, CPER 2011-11, EURUSD/GBPUSD/USDBRL 2003-12, AUDUSD 2006-05; todas las velas caen de lunes a viernes (el día se lee en la zona
horaria de cada bolsa, con su cambio de hora).

## Formato local
`data/klines/<MERCADO>-<SIMBOLO>-<INTERVALO>.csv` con columnas `time,open,high,low,close,volume`
(`time` = apertura de la vela en ms UTC). No va a git; se reconstruye con:

```bash
python -m bt.data BTCUSDT 1d 2020-01
python -m bt.data PAXGUSDT 1d 2020-01 --mercado spot
```

## Cuidados
- Los zips de spot desde 2025 traen timestamps en microsegundos; `bt.data` los normaliza a ms.
- Un símbolo que empieza a listar después de la fecha pedida trunca la ventana: el reporte debe
  decir la ventana **efectiva**, no la pedida.
- Funding (futuros): `python -m bt.data <SIM> 1d 2020-01 --funding` lo baja a
  `data/funding/<SIM>.csv` y `bt.run --funding` lo cobra. En estrategias de varios días importa:
  en TREND_1D pesó −0.076R por operación en desarrollo.

## Universo sin sesgo de supervivencia (desde 2026-11-03)

`bt.universo` lista en el bucket de data.binance.vision todos los perpetuos USDT que existieron
(~920, incluidos los retirados: LUNA, FTT, SRM...) y baja su volumen mensual (suma de las velas `1d` del mes, columna de
volumen en USDT; las `1mo` dejaron de publicarse en 2024) a `data/universo/volumen/`. Con eso arma `results/universo/futures-usdt.json`: los 50
más operados de cada mes según el mes anterior. Usa la dirección S3 del bucket
(`s3-ap-northeast-1.amazonaws.com/data.binance.vision`), que sirve lo mismo y responde también desde
redes que no llegan a `data.binance.vision`.
`python -m bt.universo --listados` escribe aparte `results/universo/listados.json` `{símbolo: fecha}` con la primera
vela diaria de cada perpetuo (vivos y retirados, sin exigir historia mínima); no altera `futures-usdt.json`. Los perpetuos listados en el mes en curso entran el mes siguiente (aún no tienen zip mensual).

## Historia extendida con spot (desde 2026-11-01)
Con `universo.historia_spot: true` en la spec, cada símbolo usa velas de **spot antes del primer día
con futuros** y de futuros desde ahí (`bt.data.cargar_extendida`). Agrega 2017-2019 (bajista de 2018,
lateral de 2019) donde el spot existe: BTC, ETH, BNB, LTC, XRP, TRX, ADA, LINK, DOGE. Los tokens
listados en 2020 (SOL, AVAX, NEAR, UNI, DOT) no ganan historia. Cuidados:
- En el tramo de spot no hay funding (los perpetuos no existían): es correcto, no un faltante.
- En la unión spot→futuro puede haber un salto chico por la base entre ambos mercados.
- Las specs evaluadas antes de esta opción no cambian (no se re-evalúan), y la validación contra
  btc-signal-web sigue usando sólo futuros.

## Métricas de futuros: open interest, largos/cortos, volumen comprador (desde 2026-12-02)

- `python -m bt.data <SIM> metrics 2021-12` baja los zips **diarios** de
  `data/futures/um/daily/metrics/<SIM>/` (cada 5 min) a `data/metrics/<SIM>.csv` (fuera de git, incremental).
  Columnas: `sum_open_interest`, `sum_open_interest_value`, `count_toptrader_long_short_ratio`,
  `sum_toptrader_long_short_ratio`, `count_long_short_ratio`, `sum_taker_long_short_vol_ratio`.
- **Confirmado en Actions** (`metricas-confirmar.yml`, corrida del 2026-12-03): la URL de data.binance.vision responde y
  el encabezado real es exactamente `create_time,symbol,sum_open_interest,sum_open_interest_value,
  count_toptrader_long_short_ratio,sum_toptrader_long_short_ratio,count_long_short_ratio,
  sum_taker_long_short_vol_ratio` (coincide con `COLUMNAS_METRICAS`). Historia: BTCUSDT no tiene el 15-ene-2020 y sí
  el 15-ene-2021 (el inicio es 2020-09-01, no 2017: ver la medición de abajo).
- **Medido en Actions** (`metricas-confirmar.yml`, corrida del 2026-12-16, #140):
  - **Cadencia:** el zip de un día (2026-12-13) trae **288 filas** (compatible con una cada 5 min; el espaciado ya ordenado
    y los duplicados no se midieron), **desordenadas dentro del archivo** (saltos negativos del espaciado). La
    «separación de 20 min» entre las dos primeras filas del 2026-11-30 probablemente fue sólo el orden del archivo
    (ese día no se examinó). `cargar_metricas` y `metricas_alineadas` ya ordenan por
    `create_time`, así que no cambia nada; quien lea un zip a mano tiene que ordenar antes.
  - **Primer día con datos de BTCUSDT: 2020-09-01** (bisección entre 2020-01-15 y 2021-01-15; supone historia continua,
    el 2020-08-31 no existe). Antes se anotaba «~2021».
  - **Limitación aceptada (Felipe, 2026-12-21, #140):** no está confirmado que `create_time` sea el momento de la
    foto. `metricas_alineadas` asume que sí y usa sólo filas con `create_time <=` cierre de la vela. El contraste con
    la API en vivo (`openInterestHist`) no se puede hacer: el runner de Actions recibe **HTTP 451** (bloqueo
    geográfico), y según su documentación esa API sólo guarda ~30 días. Se acepta así porque las estrategias diarias
    usan la última foto del día, y un desfase de una foto (5 min) casi no cambia nada. Una idea que dependa del
    instante exacto de la foto (señal intradía sobre métricas) lo declara como riesgo en su spec.
- En una estrategia: `bt.data.metricas_alineadas(df_velas, cargar_metricas(sim), intervalo)`. La vela `t` recibe la
  última fila con `create_time <= cierre de t` (sin look-ahead); `bt.checks.chequear_metricas_sin_futuro` lo verifica.
- **Agregado por vela (`universo.datos: [metricas_dia]`, #152):** además de la última fila, la vela trae
  `md_log_taker_media` (media de `log(sum_taker_long_short_vol_ratio)` de TODAS las filas con `create_time` en
  (cierre − duración de la vela, cierre]) y `md_n_filas` (cuántas entraron; las razones ≤ 0 o NaN no cuentan; sin filas
  → NaN y 0). El mínimo de filas por día lo fija la spec, no el motor. Sin look-ahead:
  `bt.checks.chequear_metricas_dia_sin_futuro`. Se puede pedir junto con `metricas`.

## Flujo de tomadores por vela y base perpetuo–spot (#142, desde 2026-12-10)

- **Velas:** `python -m bt.data <SIM> <intervalo> <desde>` guarda ahora, además de `COLUMNAS` (`time…volume`), las
  columnas `quote_volume` (volumen en dólares), `trades`, `taker_buy_base` y `taker_buy_quote` (volumen comprado por
  tomadores; el vendido es `volume − taker_buy_base`). Son agregadas: no entran en `COLUMNAS` ni en el motor, así que
  ninguna evaluación hecha cambia (test de determinismo en `tests/test_descarga.py`). Una caché vieja (6 columnas) se
  lee igual y se rebaja entera la próxima vez que se baje; las 6 primeras columnas no cambian.
- **Premio perpetuo–spot:** `python -m bt.data <SIM> premium <intervalo> <desde>` baja `premiumIndexKlines` de
  `data/futures/um/{monthly,daily}/premiumIndexKlines/<SIM>/<intervalo>/` a `data/premium/<SIM>-<intervalo>.csv`
  (`time,open,high,low,close`; fuera de git, incremental). Una spec lo pide con `universo.datos: [premio]` y la
  estrategia recibe `premio_open/high/low/close` de la vela con la misma apertura (cierra a la vez que ella: sin
  look-ahead; `data.premio_alineado`). Sólo futuros.
- **Sin confirmar desde la sesión:** la URL de `premiumIndexKlines` y que las columnas 7–10 de las velas sean las de
  arriba (sin red a data.binance.vision). Los confirma el paso nuevo de `metricas-confirmar.yml`
  (`workflow_dispatch`); **dueño: Felipe**, corriéndolo con «Run workflow». Si la URL o las columnas difieren, se corrige
  `data.py` antes de usar los datos en una spec.
