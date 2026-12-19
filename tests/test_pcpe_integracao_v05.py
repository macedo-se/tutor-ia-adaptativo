from collections import Counter
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path
from streamlit.testing.v1 import AppTest

import cerebro_universal as motor
from pcpe_domingo import montar, variantes
from pcpe_revisao import focos, roteiro_lacuna, biblioteca

ROOT = Path(__file__).resolve().parents[1]


def test_prova_e_variantes_semanais():
    b = motor.consultar(ROOT / "base_pcpe.json")
    assert b["hash"] == "c768813df42a3d3baa7b003d0dde7b61ec1c3a97dc426f2b21acaf11b5afa01c"
    data = date(2026, 12, 20)
    for k in range(56):
        dia = (data + timedelta(weeks=k)).isoformat()
        qs = montar(b["itens"], dia)
        assert qs == montar(b["itens"], dia)
        assert len({q["id"] for q in qs}) == 60
        assert Counter(q["bloco"] for q in qs) == {"Direito": 20, "Específicos": 40}
        qa = variantes(dia)
        assert len([q for q in qs if q["id"].startswith("W")]) == len(qa) == 6
        assert len(set(map(Fraction, qa[-1]["opcoes"]))) == 5
        assert all(len(set(q["opcoes"])) == 5 and q["correta"] in q["opcoes"] for q in qs)


def test_revisao_separa_motivo_observado_e_fonte():
    q = dict(habilidade="Balanço patrimonial", explicacao="Ativo menos dívida.", opcoes=["Caixa", "Dívida"])
    certo = dict(resultado="acerto", confianca="certeza", resposta="A")
    lacuna = dict(resultado="erro", confianca="certeza", resposta="B", motivo_relato="Texto privado")
    ranked = focos([(q,certo),(q,lacuna)])
    assert len(ranked) == 1 and ranked[0][1] == [(q,lacuna)]
    r = roteiro_lacuna(*ranked[0])
    assert "Dívida." in r and "Ativo menos dívida" in r and "Texto privado" not in r


def test_manifesto_tem_matriz_e_fontes():
    b = biblioteca()
    assert len(b["focus_topics"]) >= 7
    h = next(p for p in b["historical_exams"] if p["discipline_counts"] and p.get("included_in_discipline_frequency"))
    assert sum(r["printed"] for r in h["discipline_counts"]) == 60
    assert sum(r["valid"] for r in h["discipline_counts"]) == 53
    assert all(t["sources"] and t["worksheet"] for t in b["focus_topics"])


def test_entrada_real_e_folha():
    a = AppTest.from_file(str(ROOT / "app.py")).run()
    assert not a.exception
    assert any("folha de redação" in str(i.proto) for i in a.get("download_button"))
    next(b for b in a.button if b.label == "Iniciar objetiva de domingo").click().run()
    assert not a.exception
    assert len(a.session_state.pcpe_domingo_rodada["questoes"]) == 60
    assert not any("Resposta correta" in x.value for x in a.markdown)
    for _ in range(5):
        next(b for b in a.button if b.label == "Salvar e avançar").click().run()
        assert not a.exception
    next(b for b in a.button if b.label == "Entregar objetiva").click().run()
    assert not a.exception
    assert any(x.value == "0/60 · objetiva de domingo" for x in a.subheader)
    next(w for w in a.checkbox if "Mostrar diagnóstico" in w.label).set_value(True).run()
    assert not a.exception
    assert any("Revisão dos meus erros" in x.label for x in a.expander)
