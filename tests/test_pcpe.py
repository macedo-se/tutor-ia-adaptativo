from collections import Counter
from pathlib import Path
from streamlit.testing.v1 import AppTest
import cerebro_universal as motor

ROOT = Path(__file__).resolve().parents[1]

def test_bank_and_partial_round_without_model():
    base = motor.consultar(ROOT / "base_pcpe.json")
    assert base["bloqueados"] == 0
    assert Counter(x["bloco"] for x in base["itens"].values() if not x.get("reserva")) == {"Direito": 20, "Específicos": 40}
    assert sum(x.get("reserva", False) for x in base["itens"].values()) == 8
    t = AppTest.from_file(str(ROOT / "app.py")).run()
    def click(label):
        next(b for b in t.button if b.label == label).click().run()
        assert not t.exception
    click("⚡ Treino rápido")
    i = t.session_state.amostra["ordem"][0]
    t.radio[0].set_value(base["itens"][i]["correta"]).run()
    t.radio[1].set_value("Dúvida").run()
    click("Corrigir o que já fiz")
    assert any(x.value == "1 de 10 acertos" for x in t.subheader)
    assert "dúvida/chute: 1" in t.text_area[0].value
    assert "brancos: 9" in t.text_area[0].value
    click("Voltar ao início")
    click("📝 Simulado")
    click("Real · sem ajuda")
    assert len(t.session_state.amostra["ordem"]) == 60
