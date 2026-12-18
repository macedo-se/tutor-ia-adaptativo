import unittest
from pathlib import Path
from unittest.mock import Mock

from streamlit.testing.v1 import AppTest

import cerebro_universal as motor
import treino_assunto as treino

ROOT = Path(__file__).resolve().parents[1]


class TreinoAssuntoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grupos = treino.catalogo(motor.consultar(ROOT / "base_pcpe.json")["itens"])

    def test_exemplo_usuario_sem_api(self):
        pedido = "Quero cinco exercícios de fixação de contabilidade sobre Balanço Patrimonial"
        temas = treino.escolher(pedido, self.grupos)
        self.assertEqual(temas, [treino.BP])
        self.assertEqual(treino.quantidade(pedido), 5)
        qs = treino.montar_rodada(self.grupos, temas, 5)
        self.assertEqual(len(qs), 5)
        self.assertTrue(all(q["disciplina"] == "Contabilidade" for q in qs))

    def test_bp_gabarito_e_alternativas(self):
        qs = treino.nova_rodada(treino.itens_bp())
        self.assertEqual([q["correta"] for q in qs], [
            "R$ 400", "O caixa cai e as ferramentas aumentam no mesmo valor.",
            "O ativo e o passivo caem R$ 60.", "R$ 600",
            "O ativo e o passivo sobem R$ 240; o patrimônio líquido não muda.",
            "No ativo, como valor a receber.", "Caixa e patrimônio líquido aumentam R$ 500.",
        ])
        self.assertTrue(all(len(set(q["opcoes"])) == 5 and q["opcoes"].count(q["correta"]) == 1 for q in qs))
        self.assertEqual(len(set(q["id"] for q in qs)), len(qs))

    def test_assunto_ausente_nao_vira_dre(self):
        self.assertEqual(treino.escolher("Contabilidade · ajustes superbancários", self.grupos), [])
        self.assertEqual(treino.escolher("exercícios de DRE", self.grupos), ["Contabilidade · DRE"])

    def test_openrouter_so_pode_identificar_assunto(self):
        retorno = Mock(return_value="T01")
        self.assertEqual(treino.escolher_com_ia("balanço", self.grupos, "fake", transporte=retorno), (treino.BP, True))
        self.assertEqual(retorno.call_args.args[1]["model"], "openrouter/free")
        self.assertNotIn("R$ 400", retorno.call_args.args[1]["input"])
        for texto in ("Inventei uma questão", "T99"):
            self.assertEqual(treino.escolher_com_ia("balanço", self.grupos, "fake", transporte=Mock(return_value=texto)), (None, False))
        self.assertEqual(treino.escolher_com_ia("balanço", self.grupos, "fake", transporte=Mock(side_effect=OSError)), (None, False))

    def test_interface_pedido_correcao_e_simulado_preservado(self):
        app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=15)
        self.assertFalse(app.exception)
        roteiro = app.session_state["roteiro"].copy()
        next(x for x in app.text_input if x.label == "O que você quer praticar?").set_value("Quero 5 exercícios de fixação de contabilidade sobre balanço patrimonial")
        next(x for x in app.button if x.label == "Montar treino").click().run()
        self.assertFalse(app.exception)
        respostas = [r for r in app.radio if r.label.startswith("Resposta ")]
        self.assertEqual(len(respostas), 5)
        self.assertFalse(any("de 5 acertos" in x.value for x in app.subheader))
        for n, (q, radio) in enumerate(zip(app.session_state["focus_rodada"]["questoes"], respostas)):
            if n <= 1:
                letra = chr(65 + q["opcoes"].index(q["correta"]))
                radio.set_value(letra)
        next(x for x in app.button if x.label == "Corrigir treino por assunto").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("2 de 5 acertos" in x.value for x in app.subheader))
        self.assertEqual(app.session_state["roteiro"], roteiro)
        next(x for x in app.button if x.label == "Praticar com outras questões deste assunto").click().run()
        self.assertEqual(len(app.session_state["focus_rodada"]["questoes"]), 2)
        next(x for x in app.button if x.label == "📝 Simulado").click().run()
        next(x for x in app.button if x.label == "Real · sem ajuda").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.session_state["amostra"]["ordem"]), 60)
        self.assertFalse(any(i.startswith("BPX") for i in app.session_state["amostra"]["ordem"]))
