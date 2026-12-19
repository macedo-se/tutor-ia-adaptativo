"""Discursiva, cronômetro de sessão e fichas impressas para PC-PE Agente."""

from datetime import datetime
from textwrap import wrap
from time import time
from zoneinfo import ZoneInfo

EDITAL = ("https://cdn.cebraspe.org.br/concursos/PC_PE_26/arquivos/"
          "519CF9F3EE34C628187EC74117A647546F1BAC48B20D818048E5D3DC90DF3515.html")
CADERNO_2024 = "https://cdn.cebraspe.org.br/concursos/PC_PE_23/arquivos/954_PC_PE_DISC_01.PDF"
PADRAO_2024 = ("https://cdn.cebraspe.org.br/concursos/pc_pe_23/arquivos/"
              "PC_PE_23_PADRO_DE_RESPOSTA_DEFINITIVO_CARGO_01.PDF")
TEMAS = (
    ("Prevenção de fraudes digitais e proteção do cidadão", (
        "Explique dois fatores que dificultam a prevenção de fraudes digitais.",
        "Mostre como a educação digital e a orientação à vítima se complementam.",
        "Proponha uma forma de cooperação institucional que respeite a privacidade.",
    )),
    ("Qualidade dos dados e políticas de segurança pública", (
        "Explique por que registros de qualidade ajudam a identificar problemas.",
        "Discuta um limite de interpretar números sem considerar o contexto.",
        "Proponha uma medida de transparência que preserve dados pessoais.",
    )),
    ("Atendimento e encaminhamento de vítimas", (
        "Explique por que o primeiro atendimento influencia o acesso aos serviços.",
        "Analise uma barreira de comunicação e seu efeito para a vítima.",
        "Proponha duas medidas de integração com a rede de apoio.",
    )),
    ("Prevenção da violência e cooperação entre instituições", (
        "Distinga prevenção e resposta a ocorrências, com exemplos gerais.",
        "Explique um desafio da cooperação entre órgãos diferentes.",
        "Proponha uma ação e um indicador para acompanhar seus resultados.",
    )),
    ("Confiança pública e prestação de contas na segurança", (
        "Explique como a confiança pode afetar os registros de ocorrências.",
        "Analise um desafio da transparência que envolva informações sensíveis.",
        "Proponha uma ação de comunicação com avaliação de resultados.",
    )),
    ("Formação continuada e qualidade do serviço policial", (
        "Relacione formação continuada e qualidade do atendimento ao público.",
        "Explique um desafio de transformar formação em prática cotidiana.",
        "Proponha uma medida para avaliar o efeito de uma formação.",
    )),
)
HISTORICA = "Prova oficial de Agente (aplicada em 2024)"
AUTORAL = "Tema autoral da semana"
CHAVE_INICIO = "pcpe_simulado_semanal_inicio"
TEMPO_TOTAL = 4 * 60 * 60


def nota_treino(conteudo, erros, linhas, fuga=False):
    """Calcula pontuação a partir de avaliação já feita, não corrige redações."""
    if not 0 <= conteudo <= 30 or type(linhas) is not int or not 0 <= linhas <= 30:
        raise ValueError("Conteúdo entre 0 e 30; linhas avaliadas entre 0 e 30.")
    if type(erros) is not int or erros < 0:
        raise ValueError("Informe um número inteiro de erros a partir de zero.")
    return 0.0 if fuga or linhas == 0 else max(0.0, conteudo - 6 * erros / linhas)


def segundos_restantes(inicio, agora=None):
    agora = time() if agora is None else agora
    return min(TEMPO_TOTAL, max(0, int(inicio + TEMPO_TOTAL - agora)))


def tema_semana(hoje=None):
    hoje = datetime.now(ZoneInfo("America/Recife")).date() if hoje is None else hoje
    return TEMAS[(hoje.toordinal() // 7) % len(TEMAS)]


def _bloco(x, y, valor, tamanho=11):
    v = ''.join(c for c in str(valor) if c.isprintable()).encode("cp1252", "replace")
    v = v.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
    return f"BT /F1 {tamanho} Tf {x} {y} Td (".encode() + v + b") Tj ET\n"


def _pagina(comandos):
    """PDF 1.4 A4, uma página, fonte Helvetica padrão, sem script nem dependências."""
    cabecalho = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
    stream = b"".join(comandos)
    objetos = (
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"endstream",
    )
    saida = bytearray(cabecalho)
    offsets = [0]
    for i, objeto in enumerate(objetos, 1):
        offsets.append(len(saida))
        saida.extend(f"{i} 0 obj\n".encode() + objeto + b"\nendobj\n")
    xref = len(saida)
    saida.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        saida.extend(f"{offset:010} 00000 n \n".encode())
    saida.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(saida)


def folha_redacao():
    comandos = [
        _bloco(40, 802, "PC-PE Agente | Folha de redação de treino", 16),
        _bloco(40, 778, "Texto manuscrito, até 30 linhas. Não coloque nome, assinatura ou documentos."),
        _bloco(40, 758, "Esta folha é material de prática; não é documento oficial do Cebraspe.", 10),
        b"0.65 G 0.40 w\n",
    ]
    for n in range(1, 31):
        y = 714 - (n - 1) * 20
        comandos.extend((_bloco(43, y + 3, f"{n:02}", 9), f"67 {y} m 550 {y} l S\n".encode()))
    return _pagina(comandos)


def folha_video(tema, pontos=()):
    comandos = [
        _bloco(40, 803, "Ficha de videoaula | PC-PE Agente", 16),
        _bloco(40, 783, "Preencha com suas palavras após pausar ou terminar o vídeo.", 10),
        b"0.65 G 0.40 w\n",
    ]
    y = 759
    for linha in wrap("Tema: " + str(tema)[:140], width=85)[:3]:
        comandos.append(_bloco(40, y, linha))
        y -= 16
    for n, ponto in enumerate(tuple(pontos)[:3], 1):
        for linha in wrap(f"{n}. {str(ponto)[:120]}", width=85)[:2]:
            comandos.append(_bloco(40, y, linha))
            y -= 15
    y -= 18
    for questao in (
        "Antes: em que ponto eu travo? Qual regra eu preciso identificar?",
        "Depois: explique o conceito de memória em duas frases.",
        "Pegadinha: o que eu confundia? Como vou perceber na próxima vez?",
        "Aplicação: invente um exemplo curto e resolva sem olhar.",
        "Reteste: o que ainda preciso verificar amanhã?",
    ):
        comandos.append(_bloco(40, y, questao))
        y -= 20
        for _ in range(3):
            comandos.append(f"40 {y} m 550 {y} l S\n".encode())
            y -= 21
        y -= 17
    return _pagina(comandos)


def render_ficha_video(tema, pontos=(), url=None, *, key="semanal"):
    import streamlit as st
    if url and url.startswith(("https://www.youtube.com/", "https://youtu.be/")):
        st.link_button("Abrir videoaula indicada", url)
    st.download_button(
        "Baixar ficha de videoaula (PDF)", folha_video(tema, pontos),
        "ficha-video-pcpe.pdf", "application/pdf", key=f"sem_ficha_{key}",
    )


def render_timer_semanal(*, permitir_inicio=True):
    """Pode ser chamado no menu ou durante a objetiva; 4h desde o início registrado."""
    import streamlit as st
    ss = st.session_state
    inicio = ss.get(CHAVE_INICIO)
    if inicio is None:
        if permitir_inicio and st.button("Iniciar cronômetro de 4 horas", key="sem_crono_inicio"):
            ss[CHAVE_INICIO] = time()
            st.rerun()
        return
    restante = segundos_restantes(inicio)
    horas, sec = divmod(restante, 3600)
    minutos, seg = divmod(sec, 60)
    if restante:
        st.write(f"Tempo restante na última atualização: **{horas:02}:{minutos:02}:{seg:02}**")
    else:
        st.warning("O tempo de quatro horas terminou.")
    st.caption("Contagem da sessão, sem extensão automática. Use também um alarme no aparelho; recarregar ou fechar a sessão pode apagar a contagem.")
    st.button("Atualizar tempo", key="sem_crono_atualizar")
    if st.button("Encerrar cronômetro", key="sem_crono_stop"):
        ss.pop(CHAVE_INICIO, None)
        st.rerun()


def render_simulado_semanal():
    import streamlit as st
    st.subheader("Simulado semanal e redação")
    st.write("No domingo, treine a prova inteira: 60 questões objetivas (20 Direito e 40 Específicos) e uma redação, em até 4 horas no total.")
    st.caption("A objetiva no app usa questões autorais. O piso de 30/60 não garante correção da redação: há limite de classificação. Redação de até 30 linhas; mínimo de 15/30 quando corrigida.")
    st.markdown(f"[Edital vigente: itens 7, 8 e 9]({EDITAL})")
    escolha = st.radio("Qual redação vai praticar?", [AUTORAL, HISTORICA], key="sem_red_tipo")
    titulo, comandos = tema_semana()
    if escolha == AUTORAL:
        st.subheader(titulo)
        st.caption("Proposta de treino autoral, não previsão de tema. Muda a cada semana e pode repetir após o ciclo.")
        for n, item in enumerate(comandos, 1):
            st.write(f"{n}. {item}")
    else:
        st.markdown(f"[Abrir o caderno oficial, sem o padrão de resposta]({CADERNO_2024})")
        st.caption("Prova histórica de Agente de Polícia. Dados do texto motivador são da época, não dados atuais.")
    st.download_button("Baixar folha de redação com 30 linhas (PDF)", folha_redacao(), "folha-redacao-pcpe.pdf", "application/pdf", key="sem_folha_red")
    st.caption("Receita para o ensaio: 2h35 na objetiva, 1h para a redação e 25 min para transferir e conferir. Não são tempos separados do edital. Use papel, caneta preta e um só relógio.")
    render_timer_semanal()
    st.write("Para começar a objetiva desta edição, vá até **Iniciar objetiva de domingo**, logo abaixo. Reserve esta folha para escrever e só depois veja as correções.")
    if st.checkbox("Já terminei e quero revisar minha redação", key="sem_red_revelar"):
        if escolha == HISTORICA:
            st.markdown(f"[Abrir o padrão definitivo de resposta da banca]({PADRAO_2024})")
        st.markdown(
            "**1. Conteúdo primeiro.** Marque onde respondeu a cada item. Introduza a ideia; "
            "desenvolva cada ponto com explicação ou exemplo; conclua retomando o argumento.\n\n"
            "**2. Escrita depois.** Em uma releitura, separe grafia (S/C/Z), acentos e pontuação. "
            "Não conte um trecho ilegível como erro certo. Reescreva o parágrafo mais fraco."
        )
        with st.expander("Calcular estimativa se já tenho correção"):
            nc = st.number_input("Nota de conteúdo atribuída pelo corretor (0–30)", min_value=0.0, max_value=30.0, value=None, format="%.2f", key="sem_nc")
            ne = st.number_input("Erros confirmados pelo corretor", min_value=0, value=None, step=1, key="sem_ne")
            tl = st.number_input("Linhas avaliadas (0–30)", min_value=0, max_value=30, value=None, step=1, key="sem_tl")
            fuga = st.checkbox("Foi identificada fuga ao tema", key="sem_fuga")
            if nc is not None and ne is not None and tl is not None:
                nota = nota_treino(nc, ne, tl, fuga)
                st.write(f"**Estimativa de treino: {nota:.2f}/30.** Fórmula: NC − 6 × NE ÷ TL. Não é nota oficial.")
        assunto = titulo if escolha == AUTORAL else "Agente PC-PE 2024"
        st.download_button(
            "Baixar guia para corrigir no IA-ESTUDOS",
            (f"Corrija como treino, não como nota oficial: PC-PE Agente | {assunto}.\n"
             f"Edital da prova atual: {EDITAL}\n"
             + (f"Caderno: {CADERNO_2024}\nPadrão definitivo: {PADRAO_2024}\n" if escolha == HISTORICA
                else "Comandos da proposta autoral:\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(comandos, 1)) + "\n")
             + "Anexarei foto legível, sem dados pessoais. Peça tempo gasto e linhas efetivas se faltarem. "
               "Diga onde respondi a cada comando; dê nota estimada e justifique. Separe grafia, acento e pontuação. "
               "Marque trechos incertos como ilegíveis. Dê só as duas correções de maior impacto e peça que eu "
               "reescreva o meu parágrafo mais fraco. Não trate mínimos do edital como garantia de classificação.\n"),
            "guia-correcao-pcpe.txt", "text/plain", key="sem_guia",
        )
    with st.expander("Ficha para estudar uma videoaula"):
        tema = st.text_input("Tema para escrever na folha", max_chars=140, key="sem_vid_tema", placeholder="Ex.: balanço patrimonial")
        render_ficha_video(tema.strip() or "________________________________", key="menu")
