"""Auditor determinista del proceso: ¿se está cumpliendo la metodología?

    python -m bt.auditoria                 # imprime el informe; sale con 1 si hay violaciones
    python -m bt.auditoria --md results/auditoria.md --json results/auditoria.json

Cada chequeo da ✅ (cumple), ⚠️ (advertencia: no rompe una regla pero conviene mirarlo) o ❌ (viola
una regla de CLAUDE.md). El auditor con criterio (`.claude/agents/auditor.md`) parte de este
informe para lo que el código no puede juzgar.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

from bt.spec import SpecInvalida, cargar, ee_agrupado_decide, listar

OK, AVISO, FALLA = "ok", "aviso", "falla"
ICONO = {OK: "✅", AVISO: "⚠️", FALLA: "❌"}
# Con criterio "±2 EE fuera del cero" (≈ una cola al 2.3%), cuántas aprobaciones en desarrollo se
# esperan por puro azar sobre estrategias sin edge.
FALSOS_POSITIVOS_POR_PRUEBA = 0.023
MAX_VARIANTES_MISMO_MODULO = 5
# Metodología de la ventana. La comisión ida y vuelta pesa ~0.05-0.2R: un intervalo más ancho que eso no
# distingue un edge real de uno que se come la comisión.
MDE_MAX_R = 0.10
ANIOS_MIN_DESARROLLO = 3
N_MIN_POR_TRAMO = 30
BAJISTA = ("2022-01-01", "2022-12-31")  # el único año bajista completo de la historia disponible
HUECOS_MAX_PCT = 0.5
EVALUACIONES_CON_HOLDOUT_MAX = 10
MIRADAS_HOLDOUT_FAMILIA_MAX = 3
MARGEN_AL_BORDE_R = 0.03
MAX_TIMEOUT_PCT = 0.5
REPORTE_CUPO_DIAS_MAX = 14  # el workflow paridad-cupo.yml corre semanal: más viejo que esto, no corrió
PRUEBAS_FAMILIA_SIN_POSITIVAS = 5  # familia con tantas pruebas y ninguna positiva: aviso de rotación


@dataclass
class Chequeo:
    nombre: str
    regla: str
    estado: str
    detalle: list[str] = field(default_factory=list)


def _git(raiz: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(raiz), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def _hay_git(raiz: Path) -> bool:
    return _git(raiz, "rev-parse", "--is-inside-work-tree") == "true"


def _evaluaciones(raiz: Path) -> dict[str, dict]:
    out = {}
    for p in sorted((raiz / "results" / "evaluaciones").glob("*.json")):
        try:
            out[p.stem] = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            out[p.stem] = {}
    return out


def chequear_specs(raiz: Path) -> Chequeo:
    malas = []
    for ruta in listar(raiz / "specs"):
        try:
            cargar(ruta)
        except SpecInvalida as e:
            malas.append(str(e))
    return Chequeo("Specs válidas y dentro del alcance", "Regla 1 + alcance.md",
                   FALLA if malas else OK, malas)


def chequear_preregistro(raiz: Path, evs: dict[str, dict]) -> Chequeo:
    """La spec existía antes de la evaluación y no se tocó después."""
    regla = "Regla 1: pre-registro primero; cambiar el criterio después de ver el número invalida"
    if not _hay_git(raiz):
        return Chequeo("Pre-registro antes de evaluar", regla, AVISO, ["sin historia de git: no se pudo verificar"])
    if _git(raiz, "rev-parse", "--is-shallow-repository") == "true" and evs:
        # Un clon superficial (p. ej. actions/checkout por defecto) no tiene los commits que agregaron las
        # specs: concluir que "no estaban antes" sería una violación falsa.
        return Chequeo("Pre-registro antes de evaluar", regla, AVISO,
                       ["clon sin historia completa (fetch-depth: 0 para verificarlo): no se pudo verificar"])
    problemas = []
    for sid in evs:
        spec = f"specs/{sid}.yaml"
        ev = f"results/evaluaciones/{sid}.json"
        if not (raiz / spec).exists():
            problemas.append(f"{sid}: hay evaluación pero no existe {spec}")
            continue
        alta_ev = _git(raiz, "log", "--diff-filter=A", "--format=%H", "--", ev).splitlines()
        alta_spec = _git(raiz, "log", "--diff-filter=A", "--format=%H", "--", spec).splitlines()
        if not alta_ev:
            continue  # evaluación todavía sin commit
        c_ev, c_spec = alta_ev[-1], alta_spec[-1] if alta_spec else ""
        if not c_spec or not _es_ancestro(raiz, c_spec, c_ev) or c_spec == c_ev:
            problemas.append(f"{sid}: la spec no estaba commiteada antes de la evaluación")
        despues = _git(raiz, "log", "--format=%h %s", f"{c_ev}..HEAD", "--", spec).splitlines()
        if despues:
            problemas.append(f"{sid}: la spec se modificó después de evaluarse ({'; '.join(despues)})")
    return Chequeo("Pre-registro antes de evaluar", regla, FALLA if problemas else OK, problemas)


def _es_ancestro(raiz: Path, a: str, b: str) -> bool:
    r = subprocess.run(["git", "-C", str(raiz), "merge-base", "--is-ancestor", a, b], capture_output=True)
    return r.returncode == 0


def chequear_holdout(raiz: Path, evs: dict[str, dict], bitacora: list[dict]) -> Chequeo:
    """El holdout se mira sólo si pasó desarrollo, y una sola vez."""
    problemas, avisos = [], []
    for sid, ev in evs.items():
        if not ev:
            problemas.append(f"{sid}: evaluación ilegible")
            continue
        ho = ev.get("holdout")
        dev_ok = all(c["ok"] for c in ev.get("criterios", []) if not c["criterio"].startswith("holdout"))
        if ho is not None and not dev_ok:
            problemas.append(f"{sid}: se miró el holdout sin pasar desarrollo")
        if any("--forzar" in m for m in ev.get("motivos", [])):
            avisos.append(f"{sid}: re-evaluada con --forzar (el holdout ya se había mirado antes)")
        simbolos = len(ev.get("spec", {}).get("universo", {}).get("simbolos")
                       or (ev.get("universoDinamico") or {}).get("simbolos", []))
        miradas = sum(1 for f in bitacora if f.get("nota") == f"evaluacion {sid} (holdout)")
        if simbolos and miradas > simbolos:
            problemas.append(f"{sid}: el holdout aparece {miradas // simbolos} veces en la bitácora")
    estado = FALLA if problemas else AVISO if avisos else OK
    return Chequeo("Holdout: sólo si pasa desarrollo, una vez", "Regla 2", estado, problemas + avisos)


def _es_aprobada(ev: dict) -> bool:
    """Aprobada u observación que va a approved.json: las de «sólo medición» no cuentan."""
    return ev.get("veredicto") in ("APROBADA", "OBSERVACION") and not ev.get("soloMedicion")


def es_observacion_adelante(ev: dict) -> bool:
    """Spec `solo_desarrollo` sin madre que pasó TODO el criterio de desarrollo (#202, Felipe 2027-01-01).

    No tiene holdout: puede ir a approved.json como `observacion` con `confirmacion: adelante`, y se
    confirma con la prueba hacia adelante. Sólo si el único motivo es el holdout no mirado."""
    criterios = ev.get("criterios") or []
    return (ev.get("veredicto") == "NO_CONCLUYENTE" and bool(ev.get("soloDesarrollo"))
            and not (ev.get("spec") or {}).get("madre")
            and bool(criterios) and all(c.get("ok") for c in criterios)
            and all("solo_desarrollo" in m for m in ev.get("motivos") or []))


def chequear_aprobadas(raiz: Path, evs: dict[str, dict]) -> Chequeo:
    ruta = raiz / "results" / "approved.json"
    entradas = json.loads(ruta.read_text())["estrategias"] if ruta.exists() else []
    en_archivo = {e["id"] for e in entradas}
    aprobadas = {sid for sid, ev in evs.items() if _es_aprobada(ev)}
    adelante = {e["id"] for e in entradas if e.get("confirmacion") == "adelante"}
    problemas = [f"{s}: está en approved.json sin evaluación APROBADA u OBSERVACION"
                 for s in sorted(en_archivo - aprobadas - adelante)]
    problemas += [f"{s}: confirmacion adelante sin una evaluación solo_desarrollo que pase todo el criterio"
                  for s in sorted(adelante) if not es_observacion_adelante(evs.get(s) or {})]
    avisos = [f"{s}: aprobada/observación pero no está en approved.json (¿PR pendiente?)"
              for s in sorted(aprobadas - en_archivo)]
    estado = FALLA if problemas else AVISO if avisos else OK
    return Chequeo("approved.json coincide con las evaluaciones", "Regla 7", estado, problemas + avisos)


def chequear_lookahead_tests(raiz: Path) -> Chequeo:
    tests = "\n".join(p.read_text(encoding="utf-8") for p in (raiz / "tests").glob("test_*.py"))
    faltan = []
    for mod in sorted((raiz / "src" / "bt" / "strategies").glob("*.py")):
        if mod.stem == "__init__":
            continue
        patron = re.compile(rf"chequear_lookahead(?:_corte)?\(\s*{mod.stem}\.senales(?:_corte)?\b")
        if not patron.search(tests):
            faltan.append(f"{mod.stem}: ningún test le corre chequear_lookahead")
    return Chequeo("Toda estrategia tiene test de look-ahead", "Regla 5", FALLA if faltan else OK, faltan)


def chequear_brain(raiz: Path, evs: dict[str, dict]) -> Chequeo:
    ruta = raiz / "02-DOCS" / "decisiones.md"
    texto = ruta.read_text(encoding="utf-8") if ruta.exists() else ""
    faltan = [f"{sid}: evaluada pero sin línea en 02-DOCS/decisiones.md" for sid in evs if sid not in texto]
    return Chequeo("Brain actualizado con cada evaluación", "Regla 0", AVISO if faltan else OK, faltan)


def chequear_bitacora(bitacora: list[dict]) -> Chequeo:
    """Misma ventana, misma config y mismo commit con números distintos = no determinista."""
    grupos: dict[str, set] = defaultdict(set)
    for f in bitacora:
        if str(f.get("commit", "")).endswith("+cambios"):
            continue  # código sin commitear: no comparable
        clave = json.dumps([f.get("commit"), f.get("strategy"), f.get("symbol"), f.get("interval"),
                            f.get("desde"), f.get("hasta"), f.get("config")], sort_keys=True)
        grupos[clave].add((f.get("n"), round(float(f.get("avgRNeto") or 0), 9)))
    malos = [f"{json.loads(k)[1]} {json.loads(k)[2]} ({json.loads(k)[0]}): resultados {sorted(v)}"
             for k, v in grupos.items() if len(v) > 1]
    return Chequeo("Bitácora: misma config, mismo número", "Regla 6 (determinismo)", FALLA if malos else OK, malos)


def chequear_snooping(evs: dict[str, dict]) -> Chequeo:
    n = len(evs)
    por_modulo: dict[str, list[str]] = defaultdict(list)
    for sid, ev in evs.items():
        por_modulo[ev.get("spec", {}).get("estrategia", {}).get("modulo", "?")].append(sid)
    aprobadas = sum(1 for ev in evs.values() if _es_aprobada(ev))
    detalle = [f"{n} evaluaciones en total; por azar se esperan ~{n * FALSOS_POSITIVOS_POR_PRUEBA:.1f} que pasen "
               f"desarrollo sin tener edge (hay {aprobadas} aprobadas, que además pasaron holdout)"]
    estado = OK
    for mod, ids in sorted(por_modulo.items()):
        if len(ids) >= MAX_VARIANTES_MISMO_MODULO:
            estado = AVISO
            detalle.append(f"{mod}: {len(ids)} variantes evaluadas — elegir la mejor entre muchas sobreajusta; "
                           "el holdout de las últimas vale menos")
    return Chequeo("Cuántas pruebas se hicieron (data snooping)", "reglas-de-medicion.md", estado, detalle)


def chequear_ventana(evs: dict[str, dict]) -> Chequeo:
    """¿Alcanzan los datos para la pregunta? Años, régimen bajista, muestra por tramo y potencia."""
    avisos = []
    for sid, ev in evs.items():
        dev = ev.get("desarrollo") or {}
        g, ventana = dev.get("global") or {}, dev.get("ventana")
        if not ventana:
            continue
        desde, hasta = ventana[0][:10], ventana[1][:10]
        anios = (int(hasta[:4]) - int(desde[:4])) + (int(hasta[5:7]) - int(desde[5:7])) / 12
        if anios < ANIOS_MIN_DESARROLLO:
            avisos.append(f"{sid}: desarrollo de {anios:.1f} años (< {ANIOS_MIN_DESARROLLO}): pocos regímenes")
        if not (desde <= BAJISTA[0] and hasta >= BAJISTA[1]):
            avisos.append(f"{sid}: el desarrollo no cubre 2022 completo, el único año bajista: "
                          "no se sabe cómo se comporta en caída")
        ic = g.get("ic95")
        if ic and (ic[1] - ic[0]) / 2 > MDE_MAX_R:
            avisos.append(f"{sid}: ±2 EE = ±{(ic[1] - ic[0]) / 2:.3f}R (> {MDE_MAX_R}R): con esta muestra no se "
                          "distingue un edge del tamaño de la comisión; hace falta más historia o más símbolos")
        chicos = [t for t in dev.get("porTramo", []) if t.get("n", 0) < N_MIN_POR_TRAMO]
        if chicos:
            avisos.append(f"{sid}: {len(chicos)} tramo(s) con menos de {N_MIN_POR_TRAMO} operaciones")
    return Chequeo("Ventana y potencia estadística", "reglas-de-medicion.md", AVISO if avisos else OK, avisos)


def chequear_calidad_datos(evs: dict[str, dict]) -> Chequeo:
    problemas, avisos = [], []
    for sid, ev in evs.items():
        for s, c in ((ev.get("desarrollo") or {}).get("calidadDatos") or {}).items():
            if c.get("duplicadas") or c.get("inconsistentes"):
                problemas.append(f"{sid} {s}: {c.get('duplicadas', 0)} velas duplicadas, "
                                 f"{c.get('inconsistentes', 0)} velas imposibles (máximo/mínimo incoherentes)")
            elif c.get("huecosPct", 0) > HUECOS_MAX_PCT:
                avisos.append(f"{sid} {s}: {c['huecosPct']}% de velas faltantes ({c['huecos']})")
            # Los saltos > 50% en una vela no son errores en cripto (rallies reales); no cambian el estado.
    sin_dato = [sid for sid, ev in evs.items() if "calidadDatos" not in (ev.get("desarrollo") or {})]
    if sin_dato:
        avisos.append(f"sin registro de calidad de datos (evaluadas antes de que existiera): {', '.join(sin_dato)}")
    estado = FALLA if problemas else AVISO if avisos else OK
    return Chequeo("Calidad de los datos usados", "02-DOCS/datos.md", estado, problemas + avisos)


def chequear_rechazos_al_borde(evs: dict[str, dict]) -> Chequeo:
    """Rechazadas por un solo criterio y por poco: candidatas a que el auditor con criterio las revise.

    No es una invitación a re-evaluarlas: una mejora sólo entra como spec NUEVA, con un mecanismo
    escrito antes de correr, y cuenta como una prueba más (data snooping).
    """
    borde = []
    for sid, ev in evs.items():
        if ev.get("veredicto") != "RECHAZADA":
            continue
        fallidos = [c for c in ev.get("criterios", []) if not c["ok"]]
        if len(fallidos) != 1:
            continue
        g = (ev.get("desarrollo") or {}).get("global") or {}
        nulo = ((ev.get("desarrollo") or {}).get("nulo") or {}).get("p95")
        criterio = fallidos[0]["criterio"]
        margen = None
        ic = g.get("ic95Agrupado") if ee_agrupado_decide(sid) else g.get("ic95")  # el que decidió el criterio
        if "fuera del cero" in criterio and ic:
            margen = -ic[0]
        elif "nulo" in criterio and nulo is not None:
            margen = nulo - g.get("avgRNeto", 0)
        if margen is not None and margen <= MARGEN_AL_BORDE_R:
            borde.append(f"{sid}: falló sólo «{criterio}» por {margen:.3f}R")
    return Chequeo("Rechazos al borde (para revisión con criterio)", "auditor.md: revisión de rechazadas",
                   AVISO if borde else OK, borde)


DIAGNOSTICOS_TIMEOUT = Path("02-DOCS") / "timeouts-diagnosticados.yaml"


def _timeouts_diagnosticados(raiz: Path) -> set[str]:
    """Ids de specs con el timeout ya diagnosticado: no vuelven a avisar.

    Tres fuentes: `salida: tenencia_fija` en la spec (el tope de velas es la salida a propósito), el campo
    opcional `timeout_diagnosticado` (una frase) en la spec —para las nuevas— y
    `02-DOCS/timeouts-diagnosticados.yaml` (id: frase) para las ya evaluadas. Las evaluadas no se editan:
    `chequear_preregistro` marca como violación cualquier cambio de la spec después de evaluarse.
    """
    ids: set[str] = set()
    ruta = raiz / DIAGNOSTICOS_TIMEOUT
    if ruta.exists():
        d = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
        if isinstance(d, dict):
            ids |= {str(k) for k, v in d.items() if str(v or "").strip()}
    for ruta in listar(raiz / "specs"):
        try:
            d = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError:
            continue  # la spec rota la reporta chequear_specs
        if isinstance(d, dict) and (str(d.get("timeout_diagnosticado") or "").strip()
                                    or d.get("salida") == "tenencia_fija"):
            ids.add(ruta.stem)
    return ids


def chequear_salidas(evs: dict[str, dict], diagnosticados: frozenset[str] | set[str] = frozenset()) -> Chequeo:
    """Si la mayoría de las operaciones sale por timeout, la regla de salida no está actuando.

    Las specs en `diagnosticados` (timeout ya explicado) no avisan, para que un caso nuevo no quede tapado.

    Propuesto por la auditoría del 2026-11-01: el chandelier de 2026-11-01-trend1d-chandelier-14d tuvo
    mediana de duración igual al tope (14 días), o sea que lo medido fue el timeout, no el trailing.
    """
    avisos = []
    for sid, ev in evs.items():
        if sid in diagnosticados:
            continue
        g = (ev.get("desarrollo") or {}).get("global") or {}
        n, motivos = g.get("n") or 0, g.get("porMotivo") or {}
        por_timeout = sum(v for m, v in motivos.items() if m.split("+")[-1] == "TIMEOUT")
        if n and por_timeout / n > MAX_TIMEOUT_PCT:
            avisos.append(f"{sid}: {100 * por_timeout / n:.0f}% de las operaciones sale por timeout: la "
                          "regla de salida casi no actúa y lo medido es el tope de tiempo")
    return Chequeo("La regla de salida actúa (no todo es timeout)", "auditor.md: robustez", AVISO if avisos else OK,
                   avisos)


def chequear_robustez(evs: dict[str, dict]) -> Chequeo:
    """Para lo que parecía distinguible de cero: ¿aguanta costos más altos y sin sus mejores operaciones?"""
    avisos = []
    for sid, ev in evs.items():
        dev = ev.get("desarrollo") or {}
        rob, g = dev.get("robustez"), dev.get("global") or {}
        if not rob or not (g.get("ic95") and g["ic95"][0] > 0):
            continue
        if rob["costos"]["avgRNeto"] <= 0:
            avisos.append(f"{sid}: con costos ×{rob['costosX']} el avgR pasa a {rob['costos']['avgRNeto']:+.3f}: "
                          "el edge no aguanta un costo un poco peor")
        ic = rob["sinTop"]["ic95"]
        if ic and ic[0] <= 0:
            avisos.append(f"{sid}: sin las {rob['sinMejores']} mejores operaciones el intervalo toca el cero "
                          f"({rob['sinTop']['avgRNeto']:+.3f} [{ic[0]:+.3f}, {ic[1]:+.3f}]): depende de pocas colas")
    return Chequeo("Robustez: costos más altos y sin las mejores operaciones", "auditor.md: robustez",
                   AVISO if avisos else OK, avisos)


FICHA = ("nivel", "n_pruebas", "holdout_contaminado", "preregistro", "max_drawdown_r")


def chequear_ficha(raiz: Path) -> Chequeo:
    """Lo que btc-signal-web necesita para saber cuánto confiar en una aprobada (pedido del 2026-11-02)."""
    ruta = raiz / "results" / "approved.json"
    entradas = json.loads(ruta.read_text())["estrategias"] if ruta.exists() else []
    avisos = [f"{e.get('id')}: a la ficha le falta {', '.join(c for c in FICHA if e.get(c) is None)}"
              for e in entradas if any(e.get(c) is None for c in FICHA)]
    avisos += [f"{e.get('id')}: es variante (n_pruebas={e['n_pruebas']}) y no trae comparación con la madre"
               for e in entradas if (e.get("n_pruebas") or 1) > 1 and not e.get("comparacion_madre")]
    avisos += [f"{e.get('id')}: medida sólo en tokens vivos y sin `sin_sesgo` (universo dinámico, bt.universo)"
               for e in entradas
               if not e.get("universo_dinamico_top") and not e.get("universo_listados") and not e.get("sin_sesgo")]
    return Chequeo("Ficha de cada aprobada completa", "btc-signal-web (2026-11-02)", AVISO if avisos else OK, avisos)


def chequear_madre(raiz: Path) -> Chequeo:
    """Una variante aprobada debería ganarle a su madre; si el intervalo contiene el cero, no está demostrado."""
    ruta = raiz / "results" / "approved.json"
    entradas = json.loads(ruta.read_text())["estrategias"] if ruta.exists() else []
    avisos = []
    for e in entradas:
        for tramo, c in (e.get("comparacion_madre") or {}).items():
            ic = c.get("ic95") if isinstance(c, dict) else None
            if ic and ic[0] <= 0 <= ic[1]:
                avisos.append(f"{e.get('id')}: su ventaja sobre la madre no está demostrada en {tramo} "
                              f"({c.get('diferencia', 0):+.3f} [{ic[0]:+.3f}, {ic[1]:+.3f}] contiene el cero)")
    return Chequeo("Las variantes le ganan a su madre", "auditoría 2026-11-15", AVISO if avisos else OK,
                   avisos or ["ninguna variante con el cero dentro del intervalo"])


def chequear_cribado_madre(raiz: Path, evs: dict[str, dict]) -> Chequeo:
    """Una spec con madre se cribó por la diferencia contra la madre (diferencia − 2.5 EE > 0). Si no la supera,
    ideas.md y decisiones.md no pueden decir «pasa el cribado» sobre ella (#217: las 4 variantes de T7)."""
    from bt.evaluar import supera_a_la_madre

    textos = {n: (raiz / "02-DOCS" / n).read_text(encoding="utf-8").split("\n") for n in ("ideas.md", "decisiones.md")
              if (raiz / "02-DOCS" / n).exists()}
    avisos = []
    for sid, e in sorted(evs.items()):
        if not (e.get("spec") or {}).get("madre") or supera_a_la_madre(e):
            continue
        for n, lineas in textos.items():
            if any(sid in x and re.search(r"(?<!no )pasa el cribado", x) for x in lineas):
                avisos.append(f"{sid}: {n} dice «pasa el cribado» pero no supera a su madre (diferencia − 2.5 EE ≤ 0)")
    return Chequeo("Cribado contra la madre", "reglas-de-medicion.md (#217)", AVISO if avisos else OK,
                   avisos or ["ningún texto dice «pasa» para una variante que no supera a su madre"])


def chequear_paper(raiz: Path) -> Chequeo:
    """Lo que vuelve del bot: ¿alguna aprobada rinde en paper peor de lo que predijo el backtest?"""
    from bt.puente import alertas_vigentes

    ruta = raiz / "02-DOCS" / "retroalimentacion.md"
    if not ruta.exists():
        return Chequeo("Paper del bot vs backtest", "retroalimentacion.md", OK, ["todavía no hay informes del bot"])
    alertas = alertas_vigentes(ruta)
    detalle = [f"{a}: en paper rinde por debajo del intervalo que predijo el holdout (ver retroalimentacion.md)"
               for a in alertas] or ["el último informe no trae alertas"]
    return Chequeo("Paper del bot vs backtest", "retroalimentacion.md", AVISO if alertas else OK, detalle)


def _excepcion_registrada(raiz: Path, *nombres: str) -> bool:
    """¿decisiones.md tiene una fila que llame «excepción de Felipe» al nivel de esta estrategia en el bot?"""
    ruta = raiz / "02-DOCS" / "decisiones.md"
    if not ruta.exists():
        return False
    return any("excepción de felipe" in f.lower() and any(n in f for n in nombres)
               for f in ruta.read_text(encoding="utf-8").splitlines())


def chequear_nivel_bot(raiz: Path) -> Chequeo:
    """El `nivel` de approved.json (observación = sólo paper) contra lo que el bot dice de sí mismo."""
    from bt.puente import niveles_bot_vigentes

    nombre, regla = "Nivel de la factory vs nivel del bot", "auditoría 2026-12-13, mejora 3"
    ruta = raiz / "results" / "approved.json"
    entradas = json.loads(ruta.read_text())["estrategias"] if ruta.exists() else []
    bot = niveles_bot_vigentes(raiz / "02-DOCS" / "retroalimentacion.md")
    if not entradas:
        return Chequeo(nombre, regla, OK, ["no hay aprobadas"])
    if not bot:
        return Chequeo(nombre, regla, OK,
                       ["sin dato: el último informe del bot no trae `paperOnly`/`aptaReal` (informePaper.ts)"])
    avisos, ok = [], []
    for e in entradas:
        if e["id"] not in bot:
            ok.append(f"{e['id']}: sin dato en el informe del bot")
            continue
        nombre_bot, nivel_bot = bot[e["id"]]
        esperado = "paper" if e.get("nivel") == "observacion" else "real"
        if nivel_bot == esperado:
            ok.append(f"{e['id']}: factory `{e.get('nivel')}` y bot {nivel_bot} coinciden")
        elif _excepcion_registrada(raiz, e["id"], nombre_bot):
            ok.append(f"{e['id']}: factory `{e.get('nivel')}` y bot {nivel_bot} difieren, "
                      "con excepción en decisiones.md")
        else:
            avisos.append(f"{e['id']}: factory `{e.get('nivel')}` (esperaría {esperado}) pero el bot la tiene en "
                          f"{nivel_bot}, sin excepción registrada en decisiones.md")
    return Chequeo(nombre, regla, AVISO if avisos else OK, avisos or ok)


def chequear_adelante(raiz: Path) -> Chequeo:
    """Cada aprobada tiene su prueba hacia adelante al día, y se avisa si ahí rinde mal."""
    import datetime as dt

    ruta = raiz / "results" / "approved.json"
    entradas = json.loads(ruta.read_text())["estrategias"] if ruta.exists() else []
    avisos = []
    for e in entradas:
        f = raiz / "results" / "adelante" / f"{e['id']}.json"
        if not f.exists():
            avisos.append(f"{e['id']}: sin prueba hacia adelante todavía (la corre `adelante.yml` cada mes)")
            continue
        h = json.loads(f.read_text())["historial"][-1]
        if (dt.date.today() - dt.date.fromisoformat(h["fecha"])).days > 40:
            avisos.append(f"{e['id']}: la última prueba hacia adelante es del {h['fecha']} (más de 40 días)")
        if h.get("sugerencia"):
            avisos.append(f"{e['id']}: {h['sugerencia']} (n={h['n']}, avgR {h.get('avgRNeto'):+.3f}); decide Felipe")
    return Chequeo("Prueba hacia adelante de lo aprobado", "results/reports/adelante.md",
                   AVISO if avisos else OK, avisos or [f"{len(entradas)} al día, sin sugerencias"])


def chequear_estabilidad(evs: dict[str, dict]) -> Chequeo:
    """¿Lo que pasó desarrollo sigue funcionando con los parámetros vecinos (×0.8 y ×1.2)?"""
    avisos, medidas = [], 0
    for sid, ev in sorted(evs.items()):
        est = ev.get("estabilidad")
        if not est:
            continue
        medidas += 1
        if est["peorFraccion"] < 0.5:
            vec = ", ".join(f"×{v['factor']} {v['avgRNeto']:+.3f}" for v in est["vecinos"])
            avisos.append(f"{sid} ({ev.get('veredicto')}): con parámetros vecinos conserva menos de la mitad del "
                          f"avgR ({est['base']:+.3f} → {vec}): posible sobreajuste")
    detalle = avisos or [f"{medidas} evaluación(es) con estabilidad medida, ninguna frágil" if medidas
                         else "todavía ninguna evaluación con estabilidad medida (existe desde 2026-11-03)"]
    return Chequeo("Estabilidad de parámetros", "reglas-de-medicion.md", AVISO if avisos else OK, detalle)


REVISION_DESDE = "2026-11-05"  # specs con fecha desde acá traen la revisión de sesgos


def chequear_revisiones(raiz: Path, evs: dict[str, dict]) -> Chequeo:
    """Cada spec nueva tiene su revisión de sesgos; una evaluada con «bloquea» es una alarma."""
    avisos = []
    for ruta in sorted((raiz / "specs").glob("20*.yaml")):
        sid = ruta.stem
        rev = raiz / "specs" / "revisiones" / f"{sid}.md"
        if sid[:10] >= REVISION_DESDE and not rev.exists():
            avisos.append(f"{sid}: sin revisión de sesgos (specs/revisiones/{sid}.md)")
        elif rev.exists() and "bloquea" in rev.read_text(encoding="utf-8").splitlines()[0].lower() and sid in evs:
            avisos.append(f"{sid}: se evaluó con la revisión de sesgos en «bloquea»: revisar por qué")
    return Chequeo("Revisión de sesgos de cada spec", "revisor.md", AVISO if avisos else OK,
                   avisos or ["todas las specs nuevas tienen su revisión"])


def _familia(ev: dict) -> str:
    """Estrategia base: el módulo de la madre si la spec declara una, si no el módulo propio."""
    spec = ev.get("spec") or {}
    madre = spec.get("madre") or {}
    return (madre.get("modulo") or (spec.get("estrategia") or {}).get("modulo") or "?")


def chequear_desgaste_holdout(evs: dict[str, dict]) -> Chequeo:
    miradas = sorted(sid for sid, ev in evs.items() if ev.get("holdout") is not None)
    detalle = [f"el holdout (desde 2025-09-09) se miró en {len(miradas)} evaluación(es)"]
    estado = OK
    if len(miradas) >= EVALUACIONES_CON_HOLDOUT_MAX:
        estado = AVISO
        detalle.append("cada mirada lo gasta: planificar su renovación (un holdout nuevo con datos posteriores)")
    familias: dict[str, list[str]] = {}
    for sid in miradas:
        familias.setdefault(_familia(evs[sid]), []).append(sid)
    detalle.append("miradas por familia (madre.modulo si la spec la declara, si no estrategia.modulo): "
                   + (", ".join(f"{f}={len(v)}" for f, v in sorted(familias.items())) or "ninguna"))
    for f, v in sorted(familias.items()):
        if len(v) >= MIRADAS_HOLDOUT_FAMILIA_MAX:
            estado = AVISO
            detalle.append(f"familia {f}: holdout mirado {len(v)} veces ({', '.join(v)}); cada variante nueva lo gasta")
    return Chequeo("Desgaste del holdout", "Regla 2", estado, detalle)


def _positiva(ev: dict) -> bool:
    """Prueba positiva (el plan no la define; criterio laxo a propósito para no dar falsas alarmas):
    aprobada/observación, o desarrollo con avgR neto > 0 y ±2 EE fuera del cero."""
    if _es_aprobada(ev):
        return True
    g = (ev.get("desarrollo") or {}).get("global") or {}
    ic = g.get("ic95")
    return bool(ic and ic[0] > 0)


def chequear_pruebas_familia(evs: dict[str, dict]) -> Chequeo:
    """Por familia: nº de pruebas, mejor avgR neto de desarrollo y z corregido por pruebas (Bonferroni).
    Avisa si una familia tiene >= PRUEBAS_FAMILIA_SIN_POSITIVAS pruebas y ninguna positiva. Sólo avisa."""
    from bt.evaluar import FAMILIA_POR_MODULO, z_por_pruebas

    # Misma familia que usa evaluar.antecedentes (spec.familia o FAMILIA_POR_MODULO), no la del módulo madre.
    familias: dict[str, list[dict]] = defaultdict(list)
    for ev in evs.values():
        s = ev.get("spec") or {}
        modulo = (s.get("estrategia") or {}).get("modulo")
        familias[s.get("familia") or FAMILIA_POR_MODULO.get(modulo, modulo) or "?"].append(ev)
    detalle, estado = [], OK
    for f, lista in sorted(familias.items()):
        mejores = [ev["desarrollo"]["global"]["avgRNeto"] for ev in lista
                   if ((ev.get("desarrollo") or {}).get("global") or {}).get("avgRNeto") is not None]
        mejor = f"{max(mejores):+.3f}R" if mejores else "—"
        n = len(lista)
        linea = f"{f}: {n} prueba(s), mejor avgR neto de desarrollo {mejor}, z corregido {z_por_pruebas(n):.2f}"
        if n >= PRUEBAS_FAMILIA_SIN_POSITIVAS and not any(_positiva(ev) for ev in lista):
            estado = AVISO
            linea += (f" ⚠️ {n} pruebas sin ninguna positiva: la familia no rinde; "
                      "rotar a otra antes de sumar variantes")
        detalle.append(linea)
    return Chequeo("Pruebas por familia", "reglas-de-medicion.md", estado, detalle or ["sin evaluaciones"])


_NUM = r"([+-]?\d+(?:\.\d+)?)"
_LINEA_CUPO = re.compile(
    r"^- `(?P<id>[^`]+)`.*?backtest n=\d+ " + _NUM + r" \[" + _NUM + r", " + _NUM + r"\]"
    r" · paper n=\d+ " + _NUM + r" \[(?P<plo>[+-]?\d+(?:\.\d+)?), (?P<phi>[+-]?\d+(?:\.\d+)?)\]"
)


def chequear_paridad_cupo(raiz: Path, hoy=None) -> Chequeo:
    """Paridad del cupo (3 por dirección): ¿el reporte está al día y el backtest cae dentro del IC del paper?
    Sólo avisa; si el formato cambia, dice que no pudo leerlo."""
    import datetime as dt

    nombre, regla = "Paridad del cupo con el paper", "results/reports/paridad-cupo.md"
    ruta = raiz / "results" / "reports" / "paridad-cupo.md"
    if not ruta.exists():
        return Chequeo(nombre, regla, OK, ["todavía no hay reporte de paridad del cupo"])
    texto = ruta.read_text()
    hoy = hoy or dt.date.today()
    avisos = []
    m = re.search(r"Generado .*? el (\d{4}-\d{2}-\d{2})", texto)
    if not m:
        return Chequeo(nombre, regla, AVISO, ["no se pudo leer la fecha del reporte (formato cambiado)"])
    edad = (hoy - dt.date.fromisoformat(m.group(1))).days
    if edad > REPORTE_CUPO_DIAS_MAX:
        avisos.append(f"el reporte es del {m.group(1)} ({edad} días; máximo {REPORTE_CUPO_DIAS_MAX}): "
                      "revisá que paridad-cupo.yml esté corriendo")
    lineas = 0
    for linea in texto.splitlines():
        lm = _LINEA_CUPO.match(linea)
        if not lm:
            continue
        lineas += 1
        backtest, plo, phi = float(lm.group(2)), float(lm.group("plo")), float(lm.group("phi"))
        if not plo <= backtest <= phi:
            avisos.append(f"{lm.group('id')}: el backtest con cupo ({backtest:+.3f}) queda fuera del IC del paper "
                          f"[{plo:+.3f}, {phi:+.3f}]")
    if not lineas:
        avisos.append("no se pudo leer ninguna línea de «Paridad con el cupo» (formato cambiado)")
    return Chequeo(nombre, regla, AVISO if avisos else OK,
                   avisos or [f"reporte del {m.group(1)}; {lineas} línea(s) dentro del IC del paper"])


def chequear_universo_tradfi(raiz: Path) -> Chequeo:
    """¿Se coló un perpetuo sin clasificar al universo cripto? Binance lista acciones, ETF y materias primas
    desde dic-2025 y los datos no dicen cuál es cuál: todo lo listado desde `bt.tradfi.INICIO_TRADFI` que
    entra a la tabla tiene que estar clasificado en `bt.tradfi` (no cripto, o cripto revisado). Falla, porque
    una acción dentro del universo cripto cambia las mediciones sin que nadie lo note (Felipe, 2027-01-01)."""
    from bt import tradfi

    nombre, regla = "Universo cripto sin acciones", "bt.tradfi: todo lo listado desde dic-2025 clasificado"
    dir_u = raiz / "results" / "universo"
    ruta_t, ruta_l = dir_u / "futures-usdt.json", dir_u / "listados.json"
    if not ruta_t.exists():
        return Chequeo(nombre, regla, OK, ["todavía no hay tabla del universo"])
    tabla = json.loads(ruta_t.read_text(encoding="utf-8"))["meses"]
    listados = json.loads(ruta_l.read_text(encoding="utf-8")) if ruta_l.exists() else {}
    colados = tabla_no_cripto(tabla)
    faltan = tradfi.sin_clasificar(tabla, listados)
    detalle = [f"{s}: está en la tabla pero es no cripto ({', '.join(m)}); reconstruir con "
               "`python -m bt.universo --construir`" for s, m in colados]
    detalle += [f"{s}: listado desde {tradfi.INICIO_TRADFI} y sin clasificar (top en {', '.join(m)}); "
                "agregarlo en `bt.tradfi` a una lista no cripto o a CRIPTO_REVISADOS" for s, m in faltan.items()]
    if detalle:
        return Chequeo(nombre, regla, FALLA, detalle)
    return Chequeo(nombre, regla, OK, [f"{len(tabla)} meses; todo lo nuevo está clasificado"])


def tabla_no_cripto(tabla: dict[str, list[str]]) -> list[tuple[str, list[str]]]:
    from bt import tradfi

    out: dict[str, list[str]] = {}
    for mes, lista in sorted(tabla.items()):
        for s in lista:
            if tradfi.es_no_cripto(s):
                out.setdefault(s, []).append(mes)
    return sorted(out.items())


def auditar(raiz: Path = Path(".")) -> list[Chequeo]:
    evs = _evaluaciones(raiz)
    ruta_b = raiz / "results" / "mediciones.jsonl"
    bitacora = [json.loads(x) for x in ruta_b.read_text().splitlines() if x.strip()] if ruta_b.exists() else []
    return [
        chequear_specs(raiz),
        chequear_preregistro(raiz, evs),
        chequear_holdout(raiz, evs, bitacora),
        chequear_aprobadas(raiz, evs),
        chequear_lookahead_tests(raiz),
        chequear_brain(raiz, evs),
        chequear_bitacora(bitacora),
        chequear_snooping(evs),
        chequear_ventana(evs),
        chequear_calidad_datos(evs),
        chequear_rechazos_al_borde(evs),
        chequear_salidas(evs, _timeouts_diagnosticados(raiz)),
        chequear_robustez(evs),
        chequear_desgaste_holdout(evs),
        chequear_pruebas_familia(evs),
        chequear_ficha(raiz),
        chequear_madre(raiz),
        chequear_cribado_madre(raiz, evs),
        chequear_paper(raiz),
        chequear_nivel_bot(raiz),
        chequear_adelante(raiz),
        chequear_paridad_cupo(raiz),
        chequear_estabilidad(evs),
        chequear_revisiones(raiz, evs),
        chequear_universo_tradfi(raiz),
    ]


def informe_md(chequeos: list[Chequeo]) -> str:
    fallas = sum(c.estado == FALLA for c in chequeos)
    avisos = sum(c.estado == AVISO for c in chequeos)
    lineas = ["# Auditoría del proceso", "",
              f"{len(chequeos)} chequeos · {fallas} violaciones · {avisos} advertencias", "",
              "| | Chequeo | Regla |", "|---|---|---|"]
    lineas += [f"| {ICONO[c.estado]} | {c.nombre} | {c.regla} |" for c in chequeos]
    for c in chequeos:
        if c.detalle:
            lineas += ["", f"### {ICONO[c.estado]} {c.nombre}", ""] + [f"- {d}" for d in c.detalle]
    return "\n".join(lineas) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--raiz", type=Path, default=Path("."))
    p.add_argument("--md", type=Path, help="escribir el informe en markdown")
    p.add_argument("--json", type=Path, help="escribir el informe en JSON (lo lee el dashboard)")
    a = p.parse_args(argv)
    chequeos = auditar(a.raiz)
    texto = informe_md(chequeos)
    print(texto)
    if a.md:
        a.md.parent.mkdir(parents=True, exist_ok=True)
        a.md.write_text(texto, encoding="utf-8")
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps([asdict(c) for c in chequeos], ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if any(c.estado == FALLA for c in chequeos) else 0


if __name__ == "__main__":
    sys.exit(main())
