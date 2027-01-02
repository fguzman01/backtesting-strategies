"""Pre-registros (`specs/*.yaml`): carga y validación.

Una spec se escribe ANTES de correr nada. Fija la hipótesis, las reglas, el universo, la ventana y
el criterio de aprobación. La validación aplica también el alcance de 02-DOCS/alcance.md: señal
entre 5m y 1d y un timeout de como mucho 28 días (ampliado el 2026-11-17).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

import pandas as pd
import yaml

from bt.engine import Config

INTERVALOS = {"5m": 5, "15m": 15, "30m": 30, "1h": 60, "2h": 120, "4h": 240, "6h": 360, "8h": 480,
              "12h": 720, "1d": 1440}
TIMEOUT_MAX_DIAS = 28  # 14 hasta el 2026-11-17 (alcance.md)
DURACION_MEDIANA_MAX_DIAS = 14  # 7 hasta el 2026-11-17
# Datos extra que la spec puede pedir y el motor entrega como columnas del df (m_* y spot_*).
DATOS_AUXILIARES = ("metricas", "metricas_dia", "spot", "premio")
TIPOS = {"scalp", "swing", "diario"}
ESTADOS = {"borrador", "pre-registrada", "referencia"}
CRITERIOS = {"n_minimo", "ic95_excluye_cero", "concluyente", "tramos_positivos_minimo", "supera_nulo_p95",
             "estabilidad_minima", "ajuste_por_pruebas"}


# Familia de los módulos anteriores a que existiera `familia` en la spec (2026-11-02): sin esto, las
# variantes viejas no cuentan en n_pruebas de una spec nueva de la misma familia.
FAMILIA_POR_MODULO = {
    "tendencia_donchian": "tendencia", "tendencia_chandelier": "tendencia", "tendencia_trailing": "tendencia",
    "donchian_breakout": "tendencia", "reversion_salto": "reversion",
}


# Regla de salida declarada a propósito. `tenencia_fija`: el tope de velas ES la salida (se mide una
# tenencia fija, no una estrategia con salida propia), así que el aviso de «timeout alto» no aplica.
SALIDAS = frozenset({"tenencia_fija"})

# Modo `intrabar` (#204): velas de 1m para resolver el orden stop/objetivo y la entrada al cruce en señales
# de 5m a 1h, donde el motor por velas no sirve (decisiones.md, 2026-10-13). Sólo se acepta `1m`.
# `1h` se admite desde #230 (SCALP_1H del bot es de 1h; el alcance 5m–1d ya lo incluye).
INTRABAR = frozenset({"1m"})
INTERVALOS_INTRABAR = frozenset({"5m", "15m", "30m", "1h"})
# Campos de `config` de la entrada al cruce (bt.engine.Config, #185/#186). Con `entrada_cruce` sólo valen
# junto con `universo.intrabar`; los demás dependen de `entrada_cruce`.
CAMPOS_CRUCE = ("puertas", "max_desliz_r", "espera_velas", "cooldown_por_motivo",
                "confirmacion_ruptura_r", "deslizamiento_extra_r")


class SpecInvalida(ValueError):
    pass


@dataclass(frozen=True)
class Criterio:
    n_minimo: int = 30
    ic95_excluye_cero: bool = True
    concluyente: bool = True
    tramos_positivos_minimo: int = 0
    supera_nulo_p95: bool = True
    holdout_avg_positivo: bool = True
    # Endurecido el 2026-11-02 (Felipe), tras 2026-11-02-trend4h-tope-7d: su holdout dio +0.036 con el
    # intervalo en el cero y negativo sin sus 10 mejores, y aun así pasaba «avgR > 0». Por defecto
    # estrictos; las evaluaciones ya hechas no se re-evalúan, así que no cambian.
    holdout_aguanta_costos: bool = True  # con costos ×1.5 el avgR del holdout sigue > 0
    holdout_sin_mejores_no_negativo: bool = True  # sin las 10 mejores operaciones, avgR ≥ 0
    holdout_fraccion_desarrollo: float = 0.33  # el avgR del holdout conserva al menos 1/3 del de desarrollo
    # Estabilidad de parámetros (2026-11-03): con todos los parámetros numéricos ×0.8 y ×1.2, el avgR de
    # desarrollo conserva al menos esta fracción del original. None = se mide igual, pero sólo informa.
    estabilidad_minima: float | None = None
    # Corrección por número de pruebas (2026-11-04, B-02): el margen sobre el cero crece con las
    # variantes probadas de la familia (Bonferroni). False en specs viejas que no lo declaran.
    ajuste_por_pruebas: bool = False


REGLA_NUEVA_DESDE = "2026-12-23"  # specs con id desde esta fecha: corte del 1 % y 3 de 4 tramos (#203)


def regla_nueva(sid: str) -> bool:
    """¿Rige la regla de robustez del 2026-12-23? Sólo por la fecha del id; las anteriores no cambian."""
    return sid[:10] >= REGLA_NUEVA_DESDE


EE_AGRUPADO_DESDE = "2026-12-30"  # specs con id desde esta fecha: el ±2 EE que decide es el agrupado (#201 paso 2)


def ee_agrupado_decide(sid: str) -> bool:
    """¿Decide el EE agrupado por día/semana de apertura? Sólo por la fecha del id; las anteriores se leen
    con el EE ingenuo de siempre (no se re-evalúan)."""
    return sid[:10] >= EE_AGRUPADO_DESDE


@dataclass(frozen=True)
class Spec:
    id: str
    estado: str
    hipotesis: str
    tipo: str
    modulo: str
    params: dict
    mercado: str
    simbolos: list[str]
    intervalo: str
    funding: bool
    cfg: Config
    desde: str | None
    criterio: Criterio
    ruta: Path | None = None
    crudo: dict = field(default_factory=dict, repr=False)
    historia_spot: bool = False
    # Retroalimentación de btc-signal-web sobre la primera aprobada (2026-11-02):
    familia: str = ""  # para contar cuántas variantes se probaron (n_pruebas)
    holdout_contaminado: bool = False  # el período ya se miró con algo emparentado (p. ej. btc-signal-web)
    madre: dict | None = None  # estrategia de la que es variante: se corre al lado en el mismo período y tokens
    medicion: bool = False  # pregunta de medición, no estrategia para operar: nunca va a approved.json
    solo_desarrollo: bool = False  # medición que nunca mira el holdout (ni de la hija, ni de la madre)
    ventana_no_cripto: bool = False  # perpetuos TradFi: desarrollo hasta `bt.tradfi.CORTE_NO_CRIPTO` (#240)
    pruebas_previas: int = 0  # variantes de la familia medidas FUERA de este repo (p. ej. btc-signal-web)
    dinamico_top: int | None = None  # universo dinámico: los `top` de cada mes (bt.universo)
    listados_ventana: tuple[int, int] | None = None  # universo «listados»: días (desde, hasta) desde el listado
    listados: dict | None = field(default=None, repr=False)  # {símbolo: fecha de listado}, lo resuelve evaluar
    miembros: dict | None = field(default=None, repr=False)  # {símbolo: meses AAAA-MM}, lo resuelve evaluar
    max_por_direccion: int | None = None  # cupo de cartera como en el bot (posiciones abiertas por dirección)
    datos: tuple[str, ...] = ()  # datos auxiliares que la estrategia recibe como columnas extra (DATOS_AUXILIARES)
    intrabar: str | None = None  # `1m`: el motor resuelve stop/objetivo y la entrada al cruce con velas de 1m (#204)
    comision_en_r: dict | None = None  # {esperada, por_que_supera}: obligatoria con `intrabar` (#204)
    # Excepción de alcance decidida por Felipe para UNA spec (2027-01-01): {mediana_max_dias, decidio, fecha, motivo}
    excepcion_alcance: dict | None = None

    @property
    def mediana_max_dias(self) -> float:
        """Duración mediana máxima que se le exige: la del alcance, o la de su excepción (nunca > tope)."""
        return float((self.excepcion_alcance or {}).get("mediana_max_dias", DURACION_MEDIANA_MAX_DIAS))

    @property
    def tolerante(self) -> bool:
        """Universo con retirados (dinámico o listados): un símbolo sin velas en un tramo no es un error."""
        return self.miembros is not None or self.listados is not None

    @property
    def minutos_por_vela(self) -> int:
        return INTERVALOS[self.intervalo]


def _numero(c: dict, clave: str, minimo_excluido: bool = False) -> float:
    v = c[clave]
    if not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0 or (minimo_excluido and v == 0):
        raise SpecInvalida(f"config.{clave} tiene que ser un número {'> 0' if minimo_excluido else '≥ 0'}")
    return float(v)


def _entrada_cruce(c: dict, cfg: Config, intrabar: str | None) -> Config:
    """Lee de `config` los campos de la entrada al cruce (#230). Sin `entrada_cruce` no se admite ninguno
    (un campo suelto sería silenciosamente ignorado por el motor) y con ella hace falta `universo.intrabar`.
    Una spec que no los pide queda con el mismo `Config` de siempre."""
    ec = c.get("entrada_cruce", False)
    if not isinstance(ec, bool):
        raise SpecInvalida("config.entrada_cruce tiene que ser true o false")
    if not ec:
        sueltos = [k for k in CAMPOS_CRUCE if k in c]
        if sueltos:
            raise SpecInvalida(f"config.{sueltos[0]} sólo se usa con `config.entrada_cruce: true`")
        return cfg
    if intrabar is None:
        raise SpecInvalida(
            "config.entrada_cruce necesita `universo.intrabar: 1m` (el cruce se resuelve con velas de 1m)"
        )
    cambios: dict = {"entrada_cruce": True}
    if "puertas" in c:
        if c["puertas"] not in (1, 2) or isinstance(c["puertas"], bool):
            raise SpecInvalida("config.puertas tiene que ser 1 o 2")
        cambios["puertas"] = int(c["puertas"])
    if c.get("max_desliz_r") is not None:
        cambios["max_desliz_r"] = _numero(c, "max_desliz_r", minimo_excluido=True)
    if "espera_velas" in c:
        v = c["espera_velas"]
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            raise SpecInvalida("config.espera_velas tiene que ser un entero ≥ 0")
        cambios["espera_velas"] = v
    if "cooldown_por_motivo" in c:
        if not isinstance(c["cooldown_por_motivo"], bool):
            raise SpecInvalida("config.cooldown_por_motivo tiene que ser true o false")
        cambios["cooldown_por_motivo"] = c["cooldown_por_motivo"]
    for k in ("confirmacion_ruptura_r", "deslizamiento_extra_r"):
        if k in c:
            cambios[k] = _numero(c, k)
    return replace(cfg, **cambios)


def _exigir(d: dict, clave: str, donde: str):
    if clave not in d or d[clave] in (None, ""):
        raise SpecInvalida(f"falta `{donde}{clave}`")
    return d[clave]


def desde_dict(d: dict, ruta: Path | None = None) -> Spec:
    if not isinstance(d, dict):
        raise SpecInvalida("la spec tiene que ser un diccionario YAML")
    sid = str(_exigir(d, "id", ""))
    if ruta is not None and ruta.stem != sid:
        raise SpecInvalida(f"el id `{sid}` no coincide con el nombre del archivo `{ruta.name}`")
    estado = _exigir(d, "estado", "")
    if estado not in ESTADOS:
        raise SpecInvalida(f"estado `{estado}` inválido; usar uno de {sorted(ESTADOS)}")
    hipotesis = str(_exigir(d, "hipotesis", "")).strip()

    hz = _exigir(d, "horizonte", "")
    tipo = _exigir(hz, "tipo", "horizonte.")
    if tipo not in TIPOS:
        raise SpecInvalida(f"horizonte.tipo `{tipo}` inválido; usar uno de {sorted(TIPOS)}")

    est = _exigir(d, "estrategia", "")
    modulo = str(_exigir(est, "modulo", "estrategia."))
    if not modulo.isidentifier():
        raise SpecInvalida(f"estrategia.modulo `{modulo}` no es un nombre de módulo válido")
    params = est.get("params") or {}

    uni = _exigir(d, "universo", "")
    mercado = uni.get("mercado", "futures")
    if mercado not in ("futures", "spot", "externo"):
        raise SpecInvalida(f"universo.mercado `{mercado}` inválido")
    dinamico = uni.get("dinamico")
    top = None
    lis = uni.get("listados")
    ventana_lis = None
    if lis is not None:
        # Perpetuos recién listados (bt.universo --listados): sólo cuentan los días `desde_dia`–`hasta_dia`
        # desde la primera vela diaria de cada uno (el día 1 es esa vela). Retirados incluidos.
        d0, d1 = (lis.get("desde_dia"), lis.get("hasta_dia")) if isinstance(lis, dict) else (None, None)
        if not all(isinstance(x, int) and not isinstance(x, bool) for x in (d0, d1)) or not 1 <= d0 <= d1:
            raise SpecInvalida("universo.listados necesita desde_dia y hasta_dia enteros con 1 ≤ desde_dia ≤ hasta_dia")
        if mercado != "futures":
            raise SpecInvalida("universo.listados sólo existe para futuros USDT")
        if dinamico is not None:
            raise SpecInvalida("universo.listados no se combina con universo.dinamico")
        if uni.get("historia_spot"):
            raise SpecInvalida("universo.listados no se combina con historia_spot (cuenta desde el listado)")
        ventana_lis = (d0, d1)
        simbolos = []
    elif dinamico is not None:
        # Universo sin sesgo de supervivencia (bt.universo): los `top` más operados de cada mes.
        top = dinamico.get("top") if isinstance(dinamico, dict) else None
        if not isinstance(top, int) or not 1 <= top <= 50:
            raise SpecInvalida("universo.dinamico.top tiene que ser un entero entre 1 y 50")
        if mercado != "futures":
            raise SpecInvalida("universo.dinamico sólo existe para futuros USDT")
        if uni.get("historia_spot"):
            raise SpecInvalida("universo.dinamico no se combina con historia_spot (la tabla empieza en 2019-12)")
        simbolos = []
    else:
        simbolos = [str(s).upper() for s in _exigir(uni, "simbolos", "universo.")]
    intervalo = str(_exigir(uni, "intervalo", "universo."))
    if intervalo not in INTERVALOS:
        raise SpecInvalida(
            f"universo.intervalo `{intervalo}` fuera del alcance (02-DOCS/alcance.md): usar uno de "
            f"{list(INTERVALOS)}"
        )
    funding = bool(uni.get("funding", mercado == "futures"))
    if funding and mercado != "futures":
        raise SpecInvalida("el funding sólo existe en futuros")
    datos_aux = uni.get("datos") or []
    if not isinstance(datos_aux, list) or any(x not in DATOS_AUXILIARES for x in datos_aux):
        raise SpecInvalida(f"universo.datos tiene que ser una lista con valores de {list(DATOS_AUXILIARES)}")
    if len(set(datos_aux)) != len(datos_aux):
        raise SpecInvalida("universo.datos tiene valores repetidos")
    if "metricas" in datos_aux and mercado != "futures":
        raise SpecInvalida("universo.datos `metricas` (open interest, largos/cortos) sólo existe en futuros")
    if "metricas_dia" in datos_aux and mercado != "futures":
        raise SpecInvalida("universo.datos `metricas_dia` (métricas agregadas por vela) sólo existe en futuros")
    if "premio" in datos_aux and mercado != "futures":
        raise SpecInvalida("universo.datos `premio` (base perpetuo–spot) sólo existe en futuros")
    if "spot" in datos_aux and mercado != "futures":
        raise SpecInvalida("universo.datos `spot` agrega las velas spot al perpetuo: sólo con mercado futures")
    intrabar = uni.get("intrabar")
    if intrabar is not None and intrabar not in INTRABAR:
        raise SpecInvalida(f"universo.intrabar `{intrabar}` inválido; usar {sorted(INTRABAR)} (o no ponerlo)")
    if intrabar is not None and intervalo not in INTERVALOS_INTRABAR:
        raise SpecInvalida(
            f"universo.intrabar sólo vale con señal de {sorted(INTERVALOS_INTRABAR, key=INTERVALOS.get)}; "
            f"con `{intervalo}` "
            "el motor por velas alcanza"
        )
    if intrabar is not None and mercado != "futures":
        raise SpecInvalida("universo.intrabar sólo está pensado para futuros (el bot opera perpetuos)")
    if intrabar is not None and not (d.get("ventana_desarrollo") or {}).get("desde"):
        raise SpecInvalida("con universo.intrabar hace falta `ventana_desarrollo.desde` (acota la descarga de 1m)")
    comision = d.get("comision_en_r")
    if intrabar is not None:
        # Un scalp paga 0.2 % ida y vuelta contra un stop chico: la spec dice cuánto es en R y por qué el
        # edge bruto lo supera, ANTES de correr (alcance.md, #204).
        esperada = comision.get("esperada") if isinstance(comision, dict) else None
        motivo = comision.get("por_que_supera") if isinstance(comision, dict) else None
        if not isinstance(esperada, (int, float)) or isinstance(esperada, bool) or not 0 < esperada <= 1:
            raise SpecInvalida(
                "con universo.intrabar hace falta `comision_en_r.esperada` (R de comisión ida y vuelta frente "
                "al stop, número entre 0 y 1)"
            )
        if not isinstance(motivo, str) or not motivo.strip():
            raise SpecInvalida("con universo.intrabar hace falta `comision_en_r.por_que_supera` (por qué el edge "
                               "bruto supera esa comisión)")
        comision = {"esperada": float(esperada), "por_que_supera": motivo.strip()}
    elif comision is not None:
        raise SpecInvalida("`comision_en_r` sólo se usa junto con universo.intrabar")
    historia_spot = bool(uni.get("historia_spot", False))
    if historia_spot and mercado != "futures":
        raise SpecInvalida("historia_spot completa con spot la historia de los FUTUROS; con mercado spot no aplica")

    c = d.get("config") or {}
    timeout = c.get("timeout_velas")
    if not timeout:
        raise SpecInvalida(f"falta `config.timeout_velas` (obligatorio, como mucho {TIMEOUT_MAX_DIAS} días)")
    dias = int(timeout) * INTERVALOS[intervalo] / 1440
    if dias > TIMEOUT_MAX_DIAS:
        raise SpecInvalida(
            f"config.timeout_velas={timeout} en {intervalo} son {dias:g} días; el alcance permite "
            f"{TIMEOUT_MAX_DIAS} como máximo"
        )
    cfg = Config(
        fee_pct_por_lado=float(c.get("fee_pct_por_lado", 0.0005)),
        deslizamiento_pct=float(c.get("deslizamiento_pct", 0.0)),
        timeout_velas=int(timeout),
        objetivo_r=c.get("objetivo_r"),
        cerrar_al_final=bool(c.get("cerrar_al_final", True)),
        breakeven_r=float(c["breakeven_r"]) if c.get("breakeven_r") is not None else None,
        tp1_r=float(c["tp1_r"]) if c.get("tp1_r") is not None else None,
        tp1_cierre=float(c.get("tp1_cierre", 1.0)),
    )
    if not 0 < cfg.tp1_cierre <= 1:
        raise SpecInvalida("config.tp1_cierre tiene que estar entre 0 (excluido) y 1")
    cfg = _entrada_cruce(c, cfg, intrabar)
    if cfg.fee_pct_por_lado <= 0:
        raise SpecInvalida("config.fee_pct_por_lado tiene que ser positivo: sin comisión no hay resultado")

    vd = d.get("ventana_desarrollo") or {}
    desde = vd.get("desde")

    cr = _exigir(d, "criterio_aprobacion", "")
    desconocidos = set(cr) - CRITERIOS - {"holdout"}
    if desconocidos:
        raise SpecInvalida(f"criterios desconocidos: {sorted(desconocidos)}")
    ho = cr.get("holdout") or {}
    criterio = Criterio(
        n_minimo=int(_exigir(cr, "n_minimo", "criterio_aprobacion.")),
        ic95_excluye_cero=bool(cr.get("ic95_excluye_cero", True)),
        concluyente=bool(cr.get("concluyente", True)),
        tramos_positivos_minimo=int(cr.get("tramos_positivos_minimo", 3 if regla_nueva(sid) else 0)),
        supera_nulo_p95=bool(cr.get("supera_nulo_p95", True)),
        holdout_avg_positivo=bool(ho.get("avgRNeto_positivo", True)),
        holdout_aguanta_costos=bool(ho.get("aguanta_costos", True)),
        holdout_sin_mejores_no_negativo=bool(ho.get("sin_mejores_no_negativo", True)),
        holdout_fraccion_desarrollo=float(ho.get("fraccion_desarrollo_minima", 0.33)),
        estabilidad_minima=None if cr.get("estabilidad_minima") is None else float(cr["estabilidad_minima"]),
        ajuste_por_pruebas=bool(cr.get("ajuste_por_pruebas", False)),
    )
    if desde is not None:
        pd.Timestamp(desde)  # que sea una fecha
    familia = str(d.get("familia") or FAMILIA_POR_MODULO.get(modulo, modulo))
    madre = d.get("madre")
    if madre is not None:
        if not isinstance(madre, dict):
            raise SpecInvalida("`madre` tiene que ser un diccionario (modulo, params, config)")
        m_mod = str(madre.get("modulo", modulo))
        if not m_mod.isidentifier():
            raise SpecInvalida(f"madre.modulo `{m_mod}` no es un nombre de módulo válido")
        madre = {"modulo": m_mod, "params": madre.get("params", params) or {},
                 "config": madre.get("config") or {}, "nombre": str(madre.get("nombre") or m_mod)}
    previas = d.get("pruebas_previas", 0)
    if not isinstance(previas, int) or previas < 0:
        raise SpecInvalida("`pruebas_previas` tiene que ser un entero ≥ 0 (variantes medidas fuera de este repo)")
    solo_desarrollo = bool(d.get("solo_desarrollo", False))
    if solo_desarrollo and not bool(d.get("medicion", False)):
        raise SpecInvalida("`solo_desarrollo: true` sólo vale junto con `medicion: true` "
                           "(una estrategia para operar tiene que pasar por el holdout)")
    if mercado == "externo":
        _validar_externo(d, simbolos, intervalo)
    ventana_nc = d.get("ventana_no_cripto", False)
    if not isinstance(ventana_nc, bool):
        raise SpecInvalida("`ventana_no_cripto` tiene que ser true o false")
    if ventana_nc:
        _validar_ventana_no_cripto(d, simbolos, top, ventana_lis, historia_spot_pedida=bool(uni.get("historia_spot")))
    salida = d.get("salida")
    if salida is not None and salida not in SALIDAS:
        raise SpecInvalida(f"`salida` `{salida}` inválida; usar uno de {sorted(SALIDAS)} (o no ponerla)")
    cupo = c.get("max_por_direccion")
    if cupo is not None and (not isinstance(cupo, int) or cupo < 1):
        raise SpecInvalida("config.max_por_direccion tiene que ser un entero ≥ 1 (o no ponerlo)")
    return Spec(sid, estado, hipotesis, tipo, modulo, params, mercado, simbolos, intervalo, funding, cfg,
                str(desde) if desde else None, criterio, ruta, d, historia_spot,
                familia=familia, holdout_contaminado=bool(d.get("holdout_contaminado", False)),
                madre=madre, max_por_direccion=cupo, pruebas_previas=previas, dinamico_top=top,
                listados_ventana=ventana_lis, medicion=bool(d.get("medicion", False)), solo_desarrollo=solo_desarrollo,
                ventana_no_cripto=ventana_nc,
                datos=tuple(datos_aux), intrabar=intrabar, comision_en_r=comision,
                excepcion_alcance=_excepcion_alcance(d))


def _validar_externo(d: dict, simbolos: list[str], intervalo: str) -> None:
    """Velas de fuera de Binance (`bt.externos`): excepción a `alcance.md` sólo para medir (Felipe, 2027-01-02,
    idea 54). Nunca va a `approved.json` (`medicion: true`), sólo velas de 1d de la lista cerrada de
    `bt.externos.TICKERS` y sin datos que sólo existen en Binance (funding, spot, métricas, 1m)."""
    from bt import externos

    if not bool(d.get("medicion", False)):
        raise SpecInvalida("`universo.mercado: externo` sólo vale con `medicion: true` (excepción a alcance.md "
                           "sólo para medir; lo operable se decide aparte sobre Binance)")
    if intervalo != externos.INTERVALO:
        raise SpecInvalida(f"`universo.mercado: externo` sólo tiene velas de {externos.INTERVALO}")
    uni = d.get("universo") or {}
    if uni.get("funding"):
        raise SpecInvalida("el funding sólo existe en futuros de Binance; con `mercado: externo` va `funding: false`")
    if uni.get("historia_spot") or uni.get("datos") or uni.get("intrabar"):
        raise SpecInvalida("`universo.mercado: externo` no admite historia_spot, datos auxiliares ni intrabar")
    if not simbolos:
        raise SpecInvalida("`universo.mercado: externo` necesita una lista fija en universo.simbolos")
    fuera = [s for s in simbolos if not externos.es_externo(s)]
    if fuera:
        raise SpecInvalida(f"símbolos sin fuente externa (`bt.externos.TICKERS`): {fuera}")
    if d.get("ventana_no_cripto"):
        raise SpecInvalida("`ventana_no_cripto` es para perpetuos TradFi de Binance, no para `mercado: externo`")


def _validar_ventana_no_cripto(d: dict, simbolos: list[str], top, ventana_lis, historia_spot_pedida: bool) -> None:
    """Ventana propia de los perpetuos TradFi (#240, `reglas-de-medicion.md` § Ventana no cripto).

    Sólo para cribado (`medicion` + `solo_desarrollo`: no hay holdout propio que mirar) y sólo con una lista
    fija de símbolos no cripto: un símbolo cripto con esta ventana vería el holdout de siempre."""
    from bt import tradfi

    if not (bool(d.get("medicion", False)) and bool(d.get("solo_desarrollo", False))):
        raise SpecInvalida("`ventana_no_cripto: true` sólo vale con `medicion: true` y `solo_desarrollo: true` "
                           "(cribado; lo posterior al corte es la prueba hacia adelante)")
    if top is not None or ventana_lis is not None:
        raise SpecInvalida("`ventana_no_cripto` necesita una lista fija en universo.simbolos "
                           "(el universo dinámico y el de listados son cripto)")
    if historia_spot_pedida:
        raise SpecInvalida("`ventana_no_cripto` no admite universo.historia_spot")
    cripto = [s for s in simbolos if not tradfi.es_no_cripto(s)]
    if cripto:
        raise SpecInvalida(f"`ventana_no_cripto` sólo admite perpetuos no cripto (`bt.tradfi`); no lo son: {cripto}")
    if d.get("madre") is not None:
        raise SpecInvalida("`ventana_no_cripto` no admite `madre` por ahora (#240)")


def cargar(ruta: Path | str) -> Spec:
    ruta = Path(ruta)
    try:
        d = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise SpecInvalida(f"{ruta}: YAML inválido: {e}") from e
    try:
        return desde_dict(d, ruta)
    except SpecInvalida as e:
        raise SpecInvalida(f"{ruta}: {e}") from e


def listar(directorio: Path = Path("specs")) -> list[Path]:
    return sorted(p for p in directorio.glob("*.yaml") if p.name != "PLANTILLA.yaml")


def _excepcion_alcance(d: dict) -> dict | None:
    """`excepcion_alcance`: Felipe permite a UNA spec una duración mediana mayor que la del alcance (2027-01-01).

    Nunca pasa del tope de `TIMEOUT_MAX_DIAS`, y tiene que decir quién la decidió, cuándo y por qué."""
    e = d.get("excepcion_alcance")
    if e is None:
        return None
    if not isinstance(e, dict):
        raise SpecInvalida("`excepcion_alcance` tiene que ser un diccionario "
                           "(mediana_max_dias, decidio, fecha, motivo)")
    faltan = [k for k in ("mediana_max_dias", "decidio", "fecha", "motivo") if not e.get(k)]
    if faltan:
        raise SpecInvalida(f"`excepcion_alcance` necesita {faltan}")
    if str(e["decidio"]).strip().lower() != "felipe":
        raise SpecInvalida("`excepcion_alcance` sólo la decide Felipe (alcance.md)")
    m = float(e["mediana_max_dias"])
    if not DURACION_MEDIANA_MAX_DIAS < m <= TIMEOUT_MAX_DIAS:
        raise SpecInvalida(f"excepcion_alcance.mediana_max_dias tiene que estar entre {DURACION_MEDIANA_MAX_DIAS} "
                           f"(excluido) y {TIMEOUT_MAX_DIAS}")
    pd.Timestamp(str(e["fecha"]))
    return {"mediana_max_dias": m, "decidio": "Felipe", "fecha": str(e["fecha"]), "motivo": str(e["motivo"]).strip()}
