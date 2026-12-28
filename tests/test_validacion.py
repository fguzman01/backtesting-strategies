import dataclasses

from bt import validacion
from bt.validacion import CASOS, Resultado


def test_tolerancias():
    c = CASOS[0]  # 567 trades, +0.545
    assert Resultado(c, 567, 0.545, None, []).reproduce
    assert Resultado(c, 578, 0.56, None, []).reproduce  # dentro de 2% y 0.02R
    assert not Resultado(c, 600, 0.545, None, []).reproduce
    assert not Resultado(c, 567, 0.50, None, []).reproduce
    assert not Resultado(c, 567, 0.545, None, ["BTCUSDT"]).reproduce


def test_sin_datos_no_reproduce_y_lo_dice(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert validacion.main(["--caso", "oro"]) == 1
    assert "faltan datos: PAXGUSDT" in capsys.readouterr().out


def _scalp():
    return next(c for c in CASOS if c.estrategia == "scalp_1h")


def test_caso_scalp_1h_con_la_tolerancia_fijada_antes_de_correr():
    """#186: ventana de la paridad, gestión del bot y tolerancias que no se aflojan después."""
    c = _scalp()
    assert (c.esperado_n, c.esperado_avg) == (6250, -0.128)
    assert (c.desde, c.hasta, c.holdout) == ("2023-09-10", "2025-09-09", False)  # no toca el holdout
    assert len(c.simbolos) == 14 and c.intervalo == "1h" and c.intrabar == "1m"
    assert (c.cfg.tp1_r, c.cfg.tp1_cierre, c.cfg.timeout_velas) == (1.5, 1.0, 8)
    assert (c.cfg.entrada_cruce, c.cfg.puertas, c.cfg.max_desliz_r) == (True, 2, 0.6)
    assert (c.tol_n, c.tol_avg) == (0.05, 0.03)  # si no reproduce, no se tocan


def test_tolerancia_scalp_1h():
    c = _scalp()
    assert Resultado(c, 6250, -0.128, None, []).reproduce
    assert Resultado(c, 6500, -0.15, None, []).reproduce
    assert not Resultado(c, 5900, -0.128, None, []).reproduce  # n fuera de ±5 %
    assert not Resultado(c, 6250, -0.05, None, []).reproduce  # avgR fuera de ±0.03


def test_scalp_1h_sin_1m_no_reproduce_y_lo_dice(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert validacion.main(["--caso", "scalp"]) == 1
    assert "faltan datos" in capsys.readouterr().out


def test_correr_caso_pasa_las_velas_de_1m_al_motor(tmp_path, monkeypatch):
    """Con datos sintéticos el caso corre de punta a punta usando las 1m para la entrada al cruce."""
    import numpy as np
    import pandas as pd

    rng = np.random.default_rng(1)
    idx = pd.date_range("2023-06-01", "2023-12-31 23:00", freq="1h", tz="UTC")
    c1 = 100 * np.exp(np.cumsum(rng.normal(0, 0.004, len(idx))))
    h1 = pd.DataFrame({"open": c1, "high": c1 * 1.003, "low": c1 * 0.997, "close": c1, "volume": 1.0}, index=idx)
    llamadas = {}

    def falso_cargar(s, i, m="futures", base=None):
        llamadas[i] = llamadas.get(i, 0) + 1
        return h1 if i == "1h" else h1.iloc[:50]

    monkeypatch.setattr(validacion.data, "cargar", falso_cargar)
    monkeypatch.setattr(validacion.bitacora, "registrar", lambda f: None)
    recibido = {}
    real = validacion.run.correr

    def espia(*a, **kw):
        recibido["intrabar"] = kw.get("intrabar")
        return real(*a, **kw)

    monkeypatch.setattr(validacion.run, "correr", espia)
    c = dataclasses.replace(_scalp(), simbolos=["BTCUSDT"], desde="2023-09-10", hasta="2023-12-31")
    r = validacion.correr_caso(c)
    assert llamadas == {"1h": 1, "1m": 1} and not r.faltan
    assert recibido["intrabar"] is not None and len(recibido["intrabar"]) == 50


def test_caso_por_cierres_con_confirmacion_tolerancia_fijada_antes_de_correr():
    """#186 paso 4: caso intermedio contra el bot por cierres (btc-signal-web dev, 2026-12-27)."""
    scalps = [c for c in CASOS if c.estrategia == "scalp_1h"]
    assert len(scalps) == 2
    c = scalps[1]
    assert (c.esperado_n, c.esperado_avg) == (2595, -0.048)
    assert (c.desde, c.hasta, c.holdout) == ("2023-09-10", "2025-09-09", False)
    assert (c.tol_n, c.tol_avg) == (0.05, 0.03)  # no se aflojan si no reproduce
    cfg = c.cfg
    assert (cfg.cooldown_por_motivo, cfg.confirmacion_ruptura_r, cfg.deslizamiento_extra_r) == (True, 0.25, 0.12)
    assert Resultado(c, 2595, -0.048, None, []).reproduce
    assert not Resultado(c, 4045, 0.030, None, []).reproduce  # el backtest sin confirmación no cuenta
    # el caso de −0.128 no se toca
    a = scalps[0]
    assert (a.esperado_n, a.esperado_avg, a.tol_n, a.tol_avg) == (6250, -0.128, 0.05, 0.03)


def test_caso_aceptado_no_hace_fallar_pero_se_informa_tal_cual():
    """#186: Felipe aceptó la paridad de SCALP_1H con nota (2026-12-28). El caso sigue sin reproducir
    (las tolerancias no se tocan) y el informe lo muestra con la nota; sólo deja de hacer fallar."""
    from bt.validacion import informe

    scalps = [c for c in CASOS if c.estrategia == "scalp_1h"]
    assert scalps and all(c.aceptado for c in scalps)
    assert all((c.tol_n, c.tol_avg) == (0.05, 0.03) for c in scalps)
    r = Resultado(scalps[0], 3844, -0.129, (-0.158, -0.100), [])
    assert not r.reproduce
    texto = informe([r])
    assert "❌ (aceptado" in texto and "Aceptado: " in texto
    # Los casos de tendencia no están aceptados: si dejan de reproducir, fallan.
    assert not any(c.aceptado for c in CASOS if c.estrategia != "scalp_1h")


def test_main_falla_si_un_caso_aceptado_no_tiene_datos(tmp_path, monkeypatch):
    import bt.validacion as v

    monkeypatch.setattr(v, "correr_caso", lambda c: Resultado(c, 0, 0.0, None, ["BTCUSDT (1m)"]))
    assert v.main(["--caso", "SCALP_1H"]) == 1
    monkeypatch.setattr(v, "correr_caso", lambda c: Resultado(c, 3844, -0.129, None, []))
    assert v.main(["--caso", "SCALP_1H"]) == 0
