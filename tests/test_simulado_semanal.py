from datetime import date, timedelta
import re

import pytest
from streamlit.testing.v1 import AppTest

import simulado_semanal as sem


def test_nota_e_cronometro():
    assert sem.nota_treino(26, 4, 24) == 25
    assert sem.nota_treino(18, 10, 20) == 15
    assert sem.nota_treino(18, 11, 20) < 15
    assert sem.nota_treino(8, 10, 1) == 0
    assert sem.nota_treino(20, 0, 0) == 0
    assert sem.nota_treino(30, 0, 30, True) == 0
    with pytest.raises(ValueError):
        sem.nota_treino(30, 0, 31)
    assert sem.segundos_restantes(1000, 1000) == 14400
    assert sem.segundos_restantes(1000, 1060) == 14340
    assert sem.segundos_restantes(1000, 15401) == 0


def test_pdfs_com_xref():
    folha = sem.folha_redacao()
    assert len(re.findall(rb"67 \d+ m 550 \d+ l S", folha)) == 30
    ficha = sem.folha_video("Balanço (ativo)", ["Atenção ao passivo."])
    assert b"\\(ativo\\)" in ficha
    assert len(re.findall(rb"40 \d+ m 550 \d+ l S", ficha)) == 15
    for doc in (folha, ficha):
        xref = int(doc.split(b"startxref\n")[1].split(b"\n")[0])
        assert doc.startswith(b"%PDF-1.4") and doc[xref:].startswith(b"xref\n")


def test_rotacao_semanal():
    domingo = date(2026, 12, 20)
    assert sem.tema_semana(domingo) == sem.tema_semana(domingo + timedelta(days=6))
    assert sem.tema_semana(domingo) != sem.tema_semana(domingo + timedelta(days=7))


def test_streamlit_simulacao_oculta_padrao_antes():
    app = AppTest.from_string(
        "from simulado_semanal import render_simulado_semanal; render_simulado_semanal()"
    ).run()
    assert not app.exception
    assert any(w.proto.label == "Baixar folha de redação com 30 linhas (PDF)" for w in app.get("download_button"))
    app.radio(key="sem_red_tipo").set_value(sem.HISTORICA).run()
    assert any(sem.CADERNO_2024 in x.value for x in app.markdown)
    assert not any(sem.PADRAO_2024 in x.value for x in app.markdown)
    app.checkbox(key="sem_red_revelar").set_value(True).run()
    assert any(sem.PADRAO_2024 in x.value for x in app.markdown)
    assert not app.exception
