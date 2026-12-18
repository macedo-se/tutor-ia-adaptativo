"""Testes locais do tutor. Execute com python -m unittest discover -s tests."""

import json
import sys
import unittest
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
import cerebro_universal as c
from streamlit.testing.v1 import AppTest


class Nucleo(unittest.TestCase):
    def test_01_carrega(self):
        self.assertEqual(c.VERSAO, "1.1")
        self.assertLess(len(c.TEXTO), 7800)
        self.assertEqual(len(c.MODOS), 6)

    def test_02_item_novo(self):
        self.assertEqual(len({c.inicio(m) for m in ("nenhuma", "nota", "itens")}), 3)

    def test_03_mesmo_erro_tres_causas(self):
        for causa in ("leitura", "base", "calculo"):
            d = c.decidir(
                "aula", resultado="erro", validado=True, motivo=causa, dias=80, minutos=20
            )
            self.assertEqual(d["acao"], causa)
            self.assertTrue(d["reteste"])

    def test_04_classificador(self):
        for relato, tipo in [
            ("errei a conta", "calculo"),
            ("não sei dividir", "base"),
            ("não entendi a pergunta", "leitura"),
            ("não tenho certeza", None),
            ("...", None),
        ]:
            self.assertEqual(c.sugerir_motivo(relato), tipo)

    def test_05_sondagem_e_recusa(self):
        self.assertEqual(c.decidir("guiado", resultado="erro", validado=True)["acao"], "sondar")
        self.assertNotEqual(
            c.decidir("guiado", resultado="erro", validado=True, sondado=True)["acao"], "sondar"
        )

    def test_06_sem_pistas(self):
        for resultado, conf, motivo in product(
            ["acerto", "erro", "branco", "pendente"],
            [None, "certeza", "duvida", "chute"],
            [None, *c.MOTIVOS],
        ):
            d = c.decidir("real", resultado=resultado, confianca=conf, motivo=motivo, validado=True)
            self.assertEqual(d, {"acao": "prova_sem_ajuda"})
        self.assertEqual(c.decidir("real", encerramento="prova"), {"acao": "relato_opcional"})

    def test_07_correcao_diferida(self):
        for modo in ("rapido", "diagnostico"):
            self.assertEqual(
                c.decidir(modo, resultado="erro", validado=True), {"acao": "proxima_sem_correcao"}
            )
        self.assertEqual(c.decidir("diagnostico", encerramento="bloco"), {"acao": "somente_totais"})

    def test_08_reteste(self):
        for conf in ["duvida", "chute"]:
            self.assertTrue(
                c.decidir("aula", resultado="acerto", validado=True, confianca=conf, dias=80)[
                    "reteste"
                ]
            )
        self.assertTrue(
            c.decidir("aula", resultado="acerto", validado=True, com_ajuda=True)["reteste"]
        )
        self.assertTrue(
            c.decidir("aula", resultado="erro", validado=True, confianca="certeza", sondado=True)[
                "urgente"
            ]
        )

    def test_09_prazo(self):
        for dias in [0, 1, 2, 14, 80]:
            d = c.decidir(
                "guiado",
                resultado="acerto",
                validado=True,
                acerto_tardio=True,
                intervalo_anterior=4,
                dias=dias,
            )
            self.assertEqual(d["revisar_em_dias"], min(max(0, dias - 1), 8))
        self.assertEqual(c.decidir("aula", minutos=0)["acao"], "retomar_depois")
        self.assertEqual(
            c.decidir("aula", resultado="erro", motivo="base", validado=True, minutos=2)[
                "exercicios"
            ],
            1,
        )

    def test_10_fila_sem_duplicar(self):
        regs = [
            {
                "id": i,
                "resultado": "acerto" if i < 6 else "erro" if i < 9 else "branco",
                "confianca": "duvida" if i < 2 else "certeza",
            }
            for i in range(10)
        ]
        r = c.fila(
            regs
            + [regs[0], {"id": "x", "resultado": "pendente"}, {"id": "y", "resultado": "bloqueada"}]
        )
        self.assertEqual([r[k] for k in ("total", "acertos", "erros", "brancos")], [10, 6, 3, 1])
        self.assertEqual(len(r["reteste"]), 6)

    def test_11_sem_fonte(self):
        self.assertEqual(c.decidir("aula", resultado="erro")["acao"], "bloquear")
        orig = json.loads((root / "base_piloto.json").read_text())
        with TemporaryDirectory() as t:
            f = Path(t) / "base.json"
            for k, v in [
                ("fonte", ""),
                ("conflito", True),
                ("correta", "6"),
                ("pergunta", "Outra"),
                ("revisado", False),
                ("alvo", "outro"),
            ]:
                dados = {**orig, "itens": [{**orig["itens"][0], k: v}]}
                f.write_text(json.dumps(dados))
                self.assertEqual(c.consultar(f)["bloqueados"], 1)
            dados["itens"] = [orig["itens"][0]] * 2
            f.write_text(json.dumps(dados))
            self.assertEqual(c.consultar(f)["bloqueados"], 2)
            self.assertEqual(c.conferir(c.consultar(), "F01", "4", f), "bloqueada")

    def test_12_prova_oficial_incompleta(self):
        exemplo = dict(c.consultar()["itens"]["F01"], origem="oficial")
        self.assertFalse(c._valida(exemplo, {"alvo": "fundamentos", "versao": "1"}))

    def test_13_18_contas_e_72_alternativas(self):
        b = c.consultar()
        self.assertEqual(len(b["itens"]), 18)
        self.assertEqual(b["bloqueados"], 0)
        gabaritos = [4, 15, 9, 7, 12, 7, 8, 12, 15, 6, 20, 8, 9, 18, 14, 18, 70, 12]
        for (i, q), esperado in zip(b["itens"].items(), gabaritos):
            self.assertEqual(q["correta"], str(esperado))
            self.assertEqual(c.conferir(b, i, None), "pendente")
            self.assertEqual(c.conferir(b, i, ""), "branco")
            for v in q["opcoes"]:
                self.assertEqual(c.conferir(b, i, v), "acerto" if int(v) == esperado else "erro")

    def test_14_prioridade(self):
        a, b = [
            {"id": k, "elegivel": True, "minutos": t, "ganho": g}
            for k, t, g in [("a", 8, 4), ("b", 3, 3)]
        ]
        self.assertEqual(c.priorizar([a, b]), "b")
        self.assertEqual(c.priorizar([dict(a, risco_minimo=True), b]), "a")
        self.assertEqual(c.priorizar([dict(a, sem_medida=True), b], cobertura=True), "a")
        self.assertIsNone(c.priorizar([dict(a, elegivel=False)]))

    def test_15_falha_ia(self):
        d = c.decidir("aula", validado=True, resultado="erro", motivo="calculo")

        def falha(*args):
            raise TimeoutError()

        for fn in [falha, lambda *_: "Gabarito novo = 6", lambda *_: "leitura", lambda *_: ""]:
            self.assertEqual(
                c.selecionar_apoio("aula", d, chave="teste", autorizado=True, transporte=fn),
                ("calculo", False),
            )

    def test_16_ia_limitada(self):
        d = c.decidir("guiado", validado=True, resultado="erro", motivo="calculo")

        def transporte(k, p):
            self.assertEqual(p["model"], "openrouter/free")
            self.assertNotIn("TESTE_PRIVADO", p["input"])
            return "base"

        d["texto"] = "TESTE_PRIVADO"
        self.assertEqual(
            c.selecionar_apoio("guiado", d, chave="teste", autorizado=True, transporte=transporte),
            ("base", True),
        )

    def test_17_sem_chamada(self):
        d = c.decidir("aula", validado=True, resultado="acerto")
        for m, k, a in [
            ("real", "teste", True),
            ("aula", "", True),
            ("aula", "teste", False),
            ("diagnostico", "teste", True),
        ]:
            c.selecionar_apoio(
                m, d, chave=k, autorizado=a, transporte=lambda *_: self.fail("chamada indevida")
            )

    def test_18_duas_falhas(self):
        d = c.decidir("aula", validado=True, resultado="erro", motivo="calculo", falhas=2)
        self.assertNotEqual(d["acao"], "calculo")



def abrir_matematica():
    teste = AppTest.from_file(str(root / "app.py")).run()
    return teste.selectbox(key="seletor_trilha").select("Fundamentos · Matemática").run()

class Tela(unittest.TestCase):
    def setUp(self):
        sem_rede = patch.object(
            c, "_consultar_ia", side_effect=AssertionError("Internet não autorizada nos testes")
        )
        sem_rede.start()
        self.addCleanup(sem_rede.stop)
        self.at = abrir_matematica()
        self.ok()

    def ok(self):
        self.assertFalse(list(self.at.exception))
        self.assertFalse(list(self.at.error))

    def botao(self, nome):
        btn = next((b for b in self.at.button if nome in b.label), None)
        self.assertIsNotNone(btn, [b.label for b in self.at.button])
        btn.click().run()
        self.ok()

    def radio(self, valor, pos=0):
        self.at.radio[pos].set_value(valor).run()
        self.ok()

    def texto(self):
        return " ".join(
            str(x.value)
            for grupo in (self.at.markdown, self.at.caption, self.at.info)
            for x in grupo
        )

    def test_19_aula_tres_percursos(self):
        for causa, trecho in [
            ("Fazer a conta", "trás para frente"),
            ("Entender a pergunta", "apenas um dos 6 grupos"),
            ("Não conhecia a regra", "Desenhe 6 círculos"),
        ]:
            self.at = abrir_matematica()
            self.botao("Aula guiada")
            self.radio("6")
            self.botao("Confirmar")
            self.assertNotIn("Correta", self.texto())
            self.radio(causa)
            self.botao("Ver correção")
            self.assertIn(trecho, self.texto())
            self.botao("Aplicar em outro caso")
            self.assertIn("35 livros", self.texto())
            self.radio("7")
            self.radio("Certeza", 1)
            self.botao("Resumo")
            self.assertIn("Reteste · 1", self.texto())
            self.botao("Voltar ao início")

    def test_20_simulado_real(self):
        self.botao("Simulado")
        self.botao("Real ·")
        for n in range(6):
            self.assertEqual(len(self.at.radio), 1)
            self.assertNotIn("Correta", self.texto())
            self.assertFalse(list(self.at.metric))
            self.radio("Em branco")
            self.botao("Registrar")
        self.botao("Questão 1 ")
        self.radio("4")
        self.botao("Salvar e voltar à revisão")
        self.botao("Encerrar e travar")
        self.assertNotIn("Correta", self.texto())
        self.assertEqual(len(self.at.radio), 6)
        self.botao("Ver resultado")
        self.assertIn("Em branco · 5", self.texto())

    def test_21_diagnostico(self):
        self.botao("Diagnóstico")
        for n in range(10):
            self.radio(self.at.radio[0].options[0])
            self.botao("Registrar")
            self.assertNotIn("Correta", self.texto())
        self.botao("Encerrar e travar")
        self.assertIn("Correta", self.texto())

    def test_22_rapido(self):
        self.at.number_input[0].set_value(4).run()
        self.botao("Treino rápido")
        for _ in range(2):
            self.radio("Em branco")
            self.botao("Registrar")
        self.botao("Encerrar e travar")
        self.assertIn("Em branco · 2", self.texto())

    def test_23_guiado(self):
        self.botao("Simulado")
        self.botao("Guiado ·")
        self.radio("4")
        self.radio("Chute", 1)
        self.radio("Pular")
        self.botao("Ver correção")
        self.assertIn("Correta — 4", self.texto())
        self.botao("Resumo")
        self.assertIn("Reteste · 1", self.texto())

    def test_24_texto_local(self):
        self.botao("Aula guiada")
        self.radio("6")
        self.botao("Confirmar")
        self.radio("Outro")
        self.at.text_input[0].set_value("não sei dividir").run()
        self.at.checkbox[0].check().run()
        self.botao("Ver correção")
        self.assertIn("Desenhe 6 círculos", self.texto())

    def test_25_separacao(self):
        self.botao("Aula guiada")
        outro = abrir_matematica()
        self.assertFalse(list(outro.radio))
        self.assertIn("📘 Aula guiada", [b.label for b in outro.button])

    def test_26_escolha_tema(self):
        self.at.selectbox(key="tema").select("Porcentagem de uma quantidade").run()
        self.botao("Aula guiada")
        self.assertIn("25%", self.texto())

    def test_27_fonte_mudou(self):
        self.botao("Aula guiada")
        novo = c.consultar()
        novo["hash"] = "mudou"
        with patch.object(c, "consultar", return_value=novo):
            self.at.run()
            self.assertTrue(list(self.at.warning))
            self.assertFalse(list(self.at.radio))

    def test_28_ia_opcional_na_tela(self):
        self.at.secrets["TUTOR_OPENROUTER_KEY"] = "chave-ficticia"
        self.botao("Aula guiada")
        self.radio("6")
        self.botao("Confirmar")
        self.radio("Fazer a conta")
        self.botao("Ver correção")
        with patch.object(c, "_consultar_ia", return_value="base") as consulta:
            self.botao("Consultar IA")
            consulta.assert_called_once()
        self.assertIn("Desenhe 6 círculos", self.texto())
        self.assertIn("Correta — 4", self.texto())

    def test_29_reteste_novo_sem_pistas_ou_nota_anterior(self):
        self.botao("Aula guiada")
        self.radio("6")
        self.radio("Certeza", 1)
        self.botao("Ver correção")
        self.botao("Resumo")
        self.assertIn("Reteste · 1", self.texto())
        anterior = self.at.session_state["roteiro"]["pendencias"]["F01"]["quando"]
        self.at.run()
        self.assertEqual(self.at.session_state["roteiro"]["pendencias"]["F01"]["quando"], anterior)
        self.botao("Retestar sem ajuda")
        self.assertIn("35 livros", self.texto())
        self.assertNotIn("Correta", self.texto())
        self.assertFalse(list(self.at.metric))
        self.radio("7")
        self.radio("Certeza", 1)
        self.assertNotIn("Correta", self.texto())
        self.botao("Encerrar e travar")
        self.assertIn("originou este reteste · F01", self.texto())
        self.assertIn("F01", self.at.session_state["roteiro"]["pendencias"])
        self.assertEqual(self.at.session_state["ultimo"]["acertos"], 1)
        self.assertEqual(self.at.session_state["ultimo"]["total"], 1)

    def test_30_separacao_da_fila(self):
        self.at.text_input[0].set_value("APELIDO_PRIVADO").run()
        self.botao("Aula guiada")
        self.radio("6")
        self.radio("Dúvida", 1)
        self.radio("Outro")
        self.at.text_input[0].set_value("TESTE_PRIVADO").run()
        self.botao("Ver correção")
        self.botao("Resumo")
        dados = json.dumps(self.at.session_state["roteiro"])
        for proibido in (
            "APELIDO_PRIVADO",
            "TESTE_PRIVADO",
            "resposta",
            "acertos",
            "confianca",
            "nome",
            "motivo",
            "resultado",
        ):
            self.assertNotIn(proibido, dados)
        outro = abrir_matematica()
        self.assertFalse(outro.session_state["roteiro"]["pendencias"])
        self.assertFalse(list(outro.metric))
        self.botao("Voltar ao início")
        self.assertIn("Retestar sem ajuda", str([b.label for b in self.at.button]))

    def test_31_confianca_confirma_sem_clique_extra(self):
        self.at.number_input[0].set_value(4).run()
        self.botao("Treino rápido")
        self.assertTrue(self.at.radio[1].disabled)
        self.radio("4")
        self.radio("Certeza", 1)
        self.assertIn("turma de 60", self.texto())
        self.assertNotIn("Correta", self.texto())

    def test_32_simulado_sem_historico_ou_desenho(self):
        self.botao("Aula guiada")
        self.radio("4")
        self.radio("Certeza", 1)
        self.assertIn("Ver com um desenho", [e.label for e in self.at.expander])
        self.botao("Resumo")
        self.botao("Voltar ao início")
        self.botao("Simulado")
        self.botao("Real ·")
        self.assertFalse(list(self.at.expander))
        self.assertFalse(list(self.at.metric))
        self.assertNotIn("Última rodada", self.texto())
        self.assertNotIn("F01", self.texto())
        self.assertEqual(
            self.at.session_state["amostra"]["ordem"], ["F01", "F02", "F03", "F04", "F05", "F06"]
        )

    def test_33_erro_na_fixacao_muda_proposta(self):
        self.botao("Aula guiada")
        self.radio("4")
        self.radio("Certeza", 1)
        self.botao("Aplicar em outro caso")
        self.radio("30")
        self.radio("Certeza", 1)
        self.botao("Ver correção")
        self.botao("Aplicar em outro caso")
        self.assertIn("72 fichas", self.texto())


class Revisoes(unittest.TestCase):
    def setUp(self):
        self.base = c.consultar()
        self.tempo = 1800000000
        self.inicio = c.roteiro_vazio(self.base)
        self.rodada = {
            "modo": "diagnostico",
            "hash": self.base["hash"],
            "resp": {
                "F01": {"resultado": "erro", "confianca": "certeza"},
                "F02": {"resultado": "acerto", "confianca": "duvida"},
                "F03": {"resultado": "acerto", "confianca": "certeza"},
                "F04": {"resultado": "branco"},
            },
        }
        self.roteiro = c.concluir_rodada(self.base, self.inicio, self.rodada, self.tempo)

    def test_34_transferencia(self):
        dados = json.dumps(self.roteiro).encode()
        r = c.ler_roteiro(self.base, dados)
        self.assertEqual(r, self.roteiro)
        self.assertEqual(c.planejar_reteste(self.base, r, self.tempo), {"F07": "F01", "F05": "F02"})
        self.assertFalse(self.inicio["vistos"])
        self.assertEqual(r["pendencias"]["F02"]["quando"], self.tempo + 172800)

    def test_35_recusa_de_arquivos(self):
        invalido = [
            dict(self.roteiro, base="outro"),
            dict(self.roteiro, nota=99),
            dict(self.roteiro, vistos=["F99"]),
            dict(self.roteiro, vistos=[{}]),
            dict(self.roteiro, pendencias={"F01": {"quando": True, "prioridade": 0}}),
            dict(
                self.roteiro, pendencias={"F03": {"quando": 1, "prioridade": False, "texto": "x"}}
            ),
        ]
        for dado in [json.dumps(i).encode() for i in invalido] + [
            b"{",
            b"1" * 17000,
            b"[" * 3000 + b"]" * 3000,
            b"[]",
            b"\xff",
        ]:
            with self.assertRaises(ValueError):
                c.ler_roteiro(self.base, dado)

    def test_36_reteste_apos_intervalo(self):
        rodada = dict(
            self.rodada,
            modo="reteste",
            origens={"F07": "F01"},
            resp={"F07": {"resultado": "acerto", "confianca": "certeza"}},
        )
        cedo = c.concluir_rodada(self.base, self.roteiro, rodada, self.tempo + 20)
        tarde = c.concluir_rodada(self.base, self.roteiro, rodada, self.tempo + 86400)
        self.assertEqual(len(cedo["pendencias"]), 3)
        self.assertEqual(list(tarde["pendencias"]), ["F02"])

    def test_37_sem_item_inedito(self):
        cheio = dict(self.roteiro, vistos=list(self.base["itens"]))
        self.assertEqual(c.planejar_reteste(self.base, cheio, self.tempo), {})

    def test_38_falha_de_rede(self):
        from http.client import IncompleteRead

        d = c.decidir("aula", resultado="erro", validado=True, motivo="calculo")

        def interrupcao(*args):
            raise IncompleteRead(b"")

        self.assertEqual(
            c.selecionar_apoio("aula", d, chave="teste", autorizado=True, transporte=interrupcao),
            ("calculo", False),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
