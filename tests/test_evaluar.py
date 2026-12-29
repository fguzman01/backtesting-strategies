

def test_anotar_en_ideas_cierra_la_idea_de_la_spec(tmp_path):
    from bt.evaluar import anotar_en_ideas

    ruta = tmp_path / "ideas.md"
    ruta.write_text("| # | Idea | Estado |\n|---|---|---|\n| 7 | algo → otra cosa | **pre-registrada** (s-1): 4h |\n"
                    "| 8 | otra | propuesta |\n", encoding="utf-8")
    ev = {"id": "s-1", "veredicto": "RECHAZADA", "nivel": None, "fecha": "2026-11-10T06:00:00+00:00",
          "desarrollo": {"global": {"n": 100, "avgRNeto": -0.05, "ic95": [-0.1, 0.0]}}, "holdout": None}
    assert anotar_en_ideas(ev, ruta)
    texto = ruta.read_text(encoding="utf-8")
    assert "**pre-registrada** (s-1): 4h → **rechazada** (2026-11-10): desarrollo n=100 -0.050" in texto
    assert "holdout no mirado" in texto and "| 8 | otra | propuesta |" in texto
    assert not anotar_en_ideas(ev, ruta)  # ya anotada: no repite
    assert not anotar_en_ideas({**ev, "id": "otra"}, ruta)


def test_anotar_en_ideas_dice_si_pasa_el_cribado(tmp_path):
    from bt.evaluar import anotar_en_ideas

    ruta = tmp_path / "ideas.md"
    fila = "| 20 | x | **pre-registrada** (c-1): cribado |\n| 21 | y | **pre-registrada** (c-2): cribado |\n"
    ruta.write_text(fila, encoding="utf-8")
    base = {"nivel": None, "fecha": "2026-11-18T06:00:00+00:00", "holdout": None, "spec": {"solo_desarrollo": True},
            "desarrollo": {"global": {"n": 300, "avgRNeto": 0.12, "ic95": [0.05, 0.19]}}}
    motivo = "holdout no mirado (solo_desarrollo): sin holdout no hay veredicto de aprobación"
    anotar_en_ideas({**base, "id": "c-1", "veredicto": "NO_CONCLUYENTE", "motivos": [motivo]}, ruta)
    anotar_en_ideas({**base, "id": "c-2", "veredicto": "RECHAZADA", "motivos": ["desarrollo: falla «tramos»"]}, ruta)
    texto = ruta.read_text(encoding="utf-8")
    assert "→ **pasa el cribado: va a pre-registro completo**" in texto and "→ **no pasa el cribado**" in texto


def test_anotar_en_ideas_con_flechas_viejas_en_la_fila(tmp_path):
    """Una fila con notas viejas que ya traen «→ **» igual recibe el veredicto (pasó con la idea 18, 2026-12-07)."""
    from bt.evaluar import anotar_en_ideas

    ruta = tmp_path / "ideas.md"
    ruta.write_text("| 18 | x | **pre-registrada** (l-1): cribado. Antes: espera #129 → **en cola (cribado)** |\n",
                    encoding="utf-8")
    ev = {"id": "l-1", "veredicto": "RECHAZADA", "nivel": None, "fecha": "2026-12-07T06:00:00+00:00", "holdout": None,
          "spec": {"solo_desarrollo": True}, "motivos": ["desarrollo: falla «tramos»"],
          "desarrollo": {"global": {"n": 447, "avgRNeto": 0.086, "ic95": [-0.003, 0.175]}}}
    assert anotar_en_ideas(ev, ruta)
    assert "→ **no pasa el cribado** (2026-12-07)" in ruta.read_text(encoding="utf-8")
    assert not anotar_en_ideas(ev, ruta)


def _ev_madre(sid, dif, ic):
    return {"id": sid, "veredicto": "NO_CONCLUYENTE", "nivel": None, "fecha": "2026-12-29T06:00:00+00:00",
            "holdout": None, "spec": {"solo_desarrollo": True, "madre": {"modulo": "m"}},
            "motivos": ["holdout no mirado (solo_desarrollo): sin holdout no hay veredicto de aprobación"],
            "desarrollo": {"global": {"n": 300, "avgRNeto": 0.2, "ic95": [0.1, 0.3]}},
            "comparacionMadre": {"desarrollo": {"diferencia": dif, "ic95": ic}}}


def test_cribado_con_madre_decide_la_diferencia_no_el_avgr_de_la_hija(tmp_path):
    from bt.evaluar import anotar_en_ideas

    ruta = tmp_path / "ideas.md"
    ruta.write_text("| 1 | x | **pre-registrada** (m-neg): c |\n| 2 | y | **pre-registrada** (m-cero): c |\n"
                    "| 3 | z | **pre-registrada** (m-ok): c |\n", encoding="utf-8")
    anotar_en_ideas(_ev_madre("m-neg", -0.042, [-0.132, 0.048]), ruta)   # diferencia ≤ 0
    anotar_en_ideas(_ev_madre("m-cero", 0.02, [-0.08, 0.12]), ruta)      # 0.02 − 2.5·0.05 < 0
    anotar_en_ideas(_ev_madre("m-ok", 0.20, [0.10, 0.30]), ruta)         # 0.20 − 2.5·0.05 > 0
    f = ruta.read_text(encoding="utf-8").split("\n")
    assert "→ **no pasa el cribado**" in f[0] and "pasa el cribado: va" not in f[0]
    assert "→ **no pasa el cribado**" in f[1]
    assert "→ **pasa el cribado: va a pre-registro completo**" in f[2]


def test_supera_a_la_madre_sin_madre_no_objeta():
    from bt.evaluar import supera_a_la_madre

    assert supera_a_la_madre({"comparacionMadre": None}) and supera_a_la_madre({})
