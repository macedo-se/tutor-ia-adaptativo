"""Regressões do relógio pelo fluxo real do Streamlit."""
import time
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def _botao(app, rotulo):
    return next(b for b in app.button if b.label == rotulo)


def _nova_prova():
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    assert not app.exception
    _botao(app, "📝 Simulado").click().run()
    _botao(app, "Real · sem ajuda").click().run()
    assert not app.exception
    return app


def _questao(app):
    return next(r for r in app.radio if r.label == "Sua resposta")


def _relatorio(app):
    assert not app.exception
    return next(t.value for t in app.text_area if t.label == "Texto para copiar e colar no projeto")


def test_travamento_exclui_confianca_e_novas_renderizacoes(monkeypatch):
    app = _nova_prova()
    r = app.session_state["amostra"]
    # Um item basta para passar pelo caminho completo de revisão e entrega.
    del r["ordem"][1:]
    agora = [r["inicio"] + 60]
    real_time = time.time
    _questao(app).set_value("Em branco").run()
    _botao(app, "Registrar e avançar").click().run()
    assert not app.exception
    with monkeypatch.context() as m:
        m.setattr(time, "time", lambda: agora[0])
        _botao(app, "Encerrar e travar respostas").click().run()
        assert app.session_state["amostra"]["duracao_segundos"] == 60
        agora[0] += 60
        next(radio for radio in app.radio if "relato retrospectivo" in radio.label).set_value("Dúvida").run()
        _botao(app, "Ver resultado").click().run()
        primeiro = _relatorio(app)
        assert "tempo corrido: 1 min 0 s" in primeiro
        assert any(b.proto.label == "Baixar relatório TXT" for b in app.get("download_button"))
        agora[0] += 40
        app.run()
        assert _relatorio(app) == primeiro
    assert time.time is real_time


def test_entrega_parcial_tambem_trava_o_tempo(monkeypatch):
    app = _nova_prova()
    r = app.session_state["amostra"]
    agora = [r["inicio"] + 42]
    _questao(app).set_value("Em branco").run()
    assert not app.exception
    with monkeypatch.context() as m:
        m.setattr(time, "time", lambda: agora[0])
        _botao(app, "Corrigir o que já fiz").click().run()
        assert "tempo corrido: 0 min 42 s" in _relatorio(app)
        agora[0] += 120
        app.run()
        assert "tempo corrido: 0 min 42 s" in _relatorio(app)
