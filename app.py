"""Ponto de entrada Streamlit • piloto do núcleo universal 1.1."""

import json
import secrets
import time
from pathlib import Path
from collections import Counter
from inspect import signature

import cerebro_universal as motor
import treino_assunto_pcpe_v05 as treino_assunto
import pcpe_revisao
import pcpe_domingo
import pcpe_tendencias_v1
from simulado_semanal import render_simulado_semanal
import streamlit as st

st.set_page_config(page_title="Tutor IA Adaptativo", page_icon="🧠", layout="centered")
ss = st.session_state
LARGO = (
    {"width": "stretch"}
    if "width" in signature(st.button).parameters
    else {"use_container_width": True}
)
# Só estilos fixos. Nenhum campo do aluno ou do material entra no HTML.
st.markdown(
    """
<style>
.stMainBlockContainer {padding-top:3.8rem; padding-bottom:2.2rem; max-width:49rem;}
[data-testid="stSidebarUserContent"] {padding-top:1.2rem}
.stMainBlockContainer h1 {letter-spacing:-.035em; padding-bottom:.05rem}
.stMainBlockContainer h3 {padding-top:.25rem}
.st-key-respostas [data-testid="stElementContainer"],.st-key-respostas [role="radiogroup"],.st-key-respostas [role="radiogroup"]>div {width:100% !important;}
.st-key-respostas [role="radiogroup"]>div {gap:.3rem;}
.st-key-respostas label p {font-size:1.08rem; font-weight:550;}
.st-key-aviso {background:rgba(41,164,142,.075); border-left:4px solid #0e8778; padding:1rem; border-radius:2px 12px 12px 2px}
.st-key-aviso p {margin:0;}
.st-key-modalidades button[kind="primary"]:hover {background:#095B55}
.st-key-modalidades button[kind="primary"] {box-shadow:0 4px 9px rgba(8,114,102,.13)}
.st-key-modalidades button {min-height:3.9rem; border-radius:14px; justify-content:flex-start; padding-left:1.1rem;}
.st-key-modalidades button p {font-size:1.06rem; font-weight:600}
.st-key-modalidades button:hover {background:rgba(34,174,148,.07)}
.st-key-respostas div[role="radiogroup"] {gap:.35rem}
.st-key-respostas [role="radiogroup"] label {width:100%; margin:0; min-height:2.65rem; border:1px solid rgba(120,140,150,.38); border-radius:10px; padding:.45rem .7rem}
.st-key-respostas [role="radiogroup"] label:has(input:checked) {border-color:#07816f; background:rgba(34,174,148,.10)}
.st-key-respostas [role="radiogroup"] label:hover {background:rgba(34,174,148,.07)}
@media (max-width:640px) {
.stMainBlockContainer {padding:3.65rem 1.1rem 2rem;}
.stMainBlockContainer h1 {font-size:1.7rem}
.st-key-modalidades button {min-height:3rem}
.st-key-modalidades [data-testid="stHorizontalBlock"] {gap:.7rem}
}
</style>""",
    unsafe_allow_html=True,
)
NOMES = {
    "aula": "Aula guiada",
    "rapido": "Treino rápido",
    "diagnostico": "Diagnóstico",
    "guiado": "Simulado guiado",
    "real": "Simulado real",
    "reteste": "Reteste sem consulta",
}
CONFIANCA = {"Certeza": "certeza", "Dúvida": "duvida", "Chute": "chute"}
GUIADOS = ("aula", "guiado")
ROTAS = {"PC-PE · Agente": "base_pcpe.json", "Fundamentos · Matemática": "base_piloto.json"}
CHAVES_DE_TRILHA = ("roteiro", "ultimo", "provas", "tema")
if "trilha" not in ss:
    ss.trilha = "Fundamentos · Matemática" if ss.get("amostra") or ss.get("roteiro") else "PC-PE · Agente"
if not ss.get("amostra"):
    if "seletor_trilha" not in ss:
        ss.seletor_trilha = ss.trilha
    ss.trilha = st.selectbox("Trilha de estudo", list(ROTAS), key="seletor_trilha")
trilha = ss.trilha
PCPE = trilha == "PC-PE · Agente"
if ss.get("trilha_ativa") != trilha:
    anterior = ss.get("trilha_ativa")
    if anterior:
        ss.setdefault("trilhas_guardadas", {})[anterior] = {k:ss[k] for k in CHAVES_DE_TRILHA if k in ss}
        for k in CHAVES_DE_TRILHA:
            ss.pop(k, None)
        for k, v in ss.trilhas_guardadas.get(trilha, {}).items():
            ss[k] = v
    ss.trilha_ativa = trilha
caminho_base = Path(__file__).with_name(ROTAS[trilha])
try:
    base = motor.consultar(caminho_base)
except (OSError, ValueError, TypeError):
    st.error("Base indisponível. O tutor suspendeu as questões e a pontuação.")
    st.stop()
itens = base["itens"]
if not itens:
    st.error("Nenhum item passou na conferência da base. Pontuação suspensa.")
    st.stop()
if "roteiro" not in ss or ss.roteiro["base"] != base["hash"]:
    ss.roteiro = motor.roteiro_vazio(base)
    ss.pop("ultimo", None)
    ss.provas = 0
if "amostra" in ss and ss.amostra["hash"] != base["hash"]:
    del ss["amostra"]
    st.warning("A base mudou. Descartei a rodada anterior para não misturar gabaritos.")
if base["bloqueados"]:
    st.warning(f"Itens isolados na conferência da base — {base['bloqueados']}.")


def nova(modo, primeiro=None, excluidos=(), origens=None):
    ss["escolha_simulado"] = False
    disponiveis = [i for i in itens if i not in excluidos]
    if PCPE and modo == "real":
        disponiveis = [i for i in disponiveis if not itens[i].get("reserva")]
    if not disponiveis:
        return
    if modo != "real":
        disponiveis.sort(key=lambda j: j in ss.roteiro["vistos"])
    else:
        # Rodízio de cadernos predefinido, independente do desempenho do aluno.
        inicio = (ss.provas * 6) % len(disponiveis)
        disponiveis = disponiveis[inicio:] + disponiveis[:inicio]
    if primeiro is None and modo in GUIADOS and ss.get("tema"):
        primeiro = next((j for j in disponiveis if itens[j]["habilidade"] == ss.tema), None)
    if PCPE and modo in ("rapido", "diagnostico"):
        grupos = {}
        for j in disponiveis:
            grupos.setdefault(itens[j]["disciplina"], []).append(j)
        disponiveis = [
            grupo[k] for k in range(max(map(len, grupos.values())))
            for grupo in grupos.values() if k < len(grupo)
        ]
    primeiro = primeiro or disponiveis[0]
    limite = (60 if PCPE else 6) if modo == "real" else 10
    if modo in ("rapido", "diagnostico") and ss.get("tempo"):
        limite = min(limite, max(1, ss["tempo"] // 2))
    ordem = [primeiro] if modo in GUIADOS else disponiveis[:limite]
    if modo == "reteste":
        ordem = list(origens or {})
        if not ordem:
            return
        if ss.get("tempo"):
            ordem = ordem[: max(1, ss["tempo"] // 2)]
    ss.amostra = {
        "inicio": time.time(),
        "origens": origens or {},
        "editando": False,
        "hash": base["hash"],
        "modo": modo,
        "ordem": ordem,
        "pos": 0,
        "fase": "questao",
        "marcas": {},
        "resp": {},
        "excluidos": list(excluidos),
        "uid": str(time.monotonic_ns()),
        "sugestoes": {},
        "tentativas_ia": 0,
    }
    st.rerun()


def menu():
    ss.pop("amostra", None)
    ss["escolha_simulado"] = False
    st.rerun()


def acertos(rodada):
    return motor.fila(rodada["resp"].values())


def revisoes():
    roteiro = ss.roteiro
    pendentes = roteiro["pendencias"]
    if not pendentes:
        return
    agora = int(time.time())
    plano = motor.planejar_reteste(base, roteiro, agora)
    if plano:
        vencidas = sum(pendentes[i]["quando"] <= agora for i in plano.values())
        total = len(plano)
        if ss.get("tempo"):
            total = min(total, max(1, ss.tempo // 2))
        if vencidas:
            plano = {j: i for j, i in plano.items() if pendentes[i]["quando"] <= agora}
            total = min(total, len(plano))
            st.write("Chegou a hora de testar o que ficou. Resolva sem consulta.")
        else:
            st.caption(
                "Se praticar agora, a revisão futura continua marcada. O reteste usa um caso novo por tema."
            )
        rotulo = f"Retestar sem ajuda · {total} " + ("questão" if total == 1 else "questões")
        if st.button(rotulo, type="primary" if vencidas else "secondary", **LARGO):
            nova("reteste", origens=plano)
    else:
        st.info(
            "A amostra acabou para esses temas. As questões já vistas servem para praticar, sem contar como reteste novo."
        )
    with st.expander("Guardar revisões para outro dia"):
        st.write(
            "Baixe o roteiro e abra-o na tela inicial na próxima sessão. Ele contém apenas códigos das questões, datas de revisão, prioridade e versão da base."
        )
        st.download_button(
            "Baixar roteiro de revisão",
            data=json.dumps(roteiro).encode(),
            file_name="revisao-tutor.json",
            mime="application/json",
        )
        st.caption(
            "O roteiro é pessoal. Guarde no seu aparelho. Ele não contém nome, respostas ou notas."
        )


def iniciar_pratica_de_formatos():
    questoes = {q["id"]: q for q in treino_assunto.itens_bp()}
    conjunto = [questoes[k] for k in ("BPX06", "BPX01", "BPX03")]
    ss["focus_rodada"] = dict(
        id=secrets.token_hex(6), questoes=treino_assunto.nova_rodada(conjunto),
        temas=[treino_assunto.BP], limite=3,
        status="Roteiro de formatos: classificação, cálculo e efeito de uma operação. Sem chamada externa.",
    )
    st.rerun()


def menu_inicial():
    if PCPE:
        with st.expander("Fontes oficiais e limites do treino"):
            st.markdown("[Edital consolidado PC-PE 2026, Cebraspe](https://cdn.cebraspe.org.br/concursos/PC_PE_26/arquivos/519CF9F3EE34C628187EC74117A647546F1BAC48B20D818048E5D3DC90DF3515.html)")
            oficial = "https://cdn.cebraspe.org.br/concursos/pc_pe_23/arquivos/"
            for titulo, arq in (
                ("Prova anterior Agente 2024, Noções de Direito", "MATRIZ_954PC_PECB1_00_COM_JUSTIFICATIVA.PDF"),
                ("Gabarito definitivo, Direito", "GAB_DEFINITIVO_MATRIZ_954PC_PECB1_00.PDF"),
                ("Prova anterior Agente 2024, Específicos", "MATRIZ_954PC_PE001_00_COM_JUSTIFICATIVA.PDF"),
                ("Gabarito definitivo, Específicos", "GAB_DEFINITIVO_MATRIZ_954PC_PE001_00.PDF"),
            ):
                st.markdown(f"[{titulo}]({oficial}{arq})")
            st.caption("O banco abaixo é autoral. Reproduz a divisão e a pontuação da objetiva, não a dificuldade da banca nem todo o conteúdo do edital. As provas oficiais estão nos links externos.")
    if ss.roteiro["pendencias"]:
        revisoes()
    if PCPE:
        treino_assunto.interface(st, itens, revisao=lambda pares, chave: pcpe_revisao.render_revisao(st, pares, chave))
        with st.expander("🗓️ Simulado de domingo + redação", expanded=bool(ss.get("pcpe_domingo_rodada"))):
            render_simulado_semanal()
            pcpe_domingo.render(st, itens)
        pcpe_revisao.render_biblioteca(st)
        pcpe_tendencias_v1.render(st, iniciar_pratica=iniciar_pratica_de_formatos)
    st.subheader("Como vamos estudar?")
    with st.container(key="modalidades"):
        a, b = st.columns(2)
        if a.button(
            "📘 Aula guiada", type="primary" if not ss.roteiro["vistos"] else "secondary", **LARGO
        ):
            nova("aula")
        if b.button("⚡ Treino rápido", **LARGO):
            nova("rapido")
        if a.button("🎯 Diagnóstico", **LARGO):
            nova("diagnostico")
        if b.button("📝 Simulado", **LARGO):
            ss["escolha_simulado"] = True
    if ss.get("escolha_simulado"):
        st.write("Escolha o formato da simulação.")
        c, d = st.columns(2)
        if c.button("Guiado · com explicações", **LARGO):
            nova("guiado")
        if d.button("Real · sem ajuda", **LARGO):
            nova("real")
        st.caption(
            "No PC-PE: 60 itens autorais, 20 de Direito e 40 específicos, com a regra objetiva do edital; questões-reserva ficam para reteste; no piloto de Matemática: até 6 itens. Só há correção depois da entrega."
        )
    elif not ss.roteiro["vistos"]:
        with st.container(key="aviso"):
            st.markdown("**Primeira vez? Comece pela aula guiada.**")
            st.write(
                "Tente resolver uma questão. Se travar, diga onde. O tutor muda a explicação e propõe outro exemplo."
            )
            st.caption("No treino rápido e no diagnóstico, você recebe a correção no final.")
    if not ss.roteiro["vistos"]:
        with st.expander("Retomar um roteiro de revisão"):
            arq = st.file_uploader(
                "Selecione o arquivo revisao-tutor.json que você baixou aqui.", type=["json"]
            )
            if arq and st.button("Retomar revisões"):
                try:
                    lido = motor.ler_roteiro(base, arq.getvalue())
                    if not lido["pendencias"]:
                        raise ValueError("Este roteiro não contém revisões.")
                except ValueError as err:
                    st.warning(str(err))
                else:
                    ss.roteiro = lido
                    st.rerun()
    st.caption(
        "Sessão temporária. Se houver revisões pendentes, você pode baixar o roteiro ao terminar."
    )


def chave_opcional():
    try:
        valor = st.secrets.get("TUTOR_OPENROUTER_KEY", "")
        return valor.strip() if isinstance(valor, str) else ""
    except (FileNotFoundError, KeyError):
        return ""


def escolher_apoio(q, r, d):
    local = d["acao"]
    st.write(q.get("apoios", {}).get(local, motor.ACOES[local]))
    chave = chave_opcional()
    if not chave:
        return
    if q["id"] not in r["sugestoes"] and r["tentativas_ia"] < 2:
        st.caption(
            "Opcional. O OpenRouter receberá a orientação geral e códigos de apoio, sem seu texto, nome ou resposta. A IA só pode escolher uma estratégia."
        )
        if st.button("Consultar IA para outra abordagem", key="ia_" + q["id"]):
            r["tentativas_ia"] += 1
            r["sugestoes"][q["id"]] = motor.selecionar_apoio(
                r["modo"], d, chave=chave, autorizado=True
            )
    if q["id"] in r["sugestoes"]:
        codigo, ok = r["sugestoes"][q["id"]]
        if not ok:
            st.caption("A consulta não trouxe uma opção válida. Mantive o apoio local.")
        elif codigo == local:
            st.caption("A IA escolheu a estratégia acima. O gabarito permaneceu igual.")
        else:
            st.info(q.get("apoios", {}).get(codigo, motor.ACOES[codigo]))


def decidir_uma(r, i, resposta, confianca=None, motivo=None, motivo_relato=None):
    try:
        resultado = motor.conferir(base, i, resposta, caminho_base)
    except (OSError, ValueError, TypeError):
        resultado = "bloqueada"
    if resultado not in ("acerto", "erro", "branco"):
        st.error("Não foi possível validar o item. Nenhum ponto atribuído.")
        if st.button("Voltar ao início"):
            menu()
        st.stop()
    return {
        "id": i,
        "resposta": resposta,
        "resultado": resultado,
        "confianca": confianca,
        "motivo": motivo,
        "motivo_relato": motivo_relato,
    }


def orientacao(r, registro, sondado):
    return motor.decidir(
        r["modo"],
        resultado=registro["resultado"],
        validado=True,
        confianca=registro["confianca"],
        motivo=registro["motivo"],
        sondado=sondado,
        falhas=sum(x["resultado"] == "erro" for x in r["resp"].values()),
        dias=ss.get("prazo"),
        minutos=ss.get("tempo"),
    )


def apoio_opcional(r, q, registro):
    st.markdown("**O que mais dificultou?**")
    escolhas = {v: k for k, v in motor.MOTIVOS.items()}
    rotulo = st.radio(
        "Escolha uma causa, se souber",
        list(escolhas) + ["Outro", "Pular"],
        index=None,
        key="mot_" + r["uid"] + q["id"],
    )
    motivo = escolhas.get(rotulo)
    if rotulo == "Outro":
        texto = st.text_input("Descreva em poucas palavras, sem dados pessoais", max_chars=160)
        sinal = motor.sugerir_motivo(texto)
        if sinal:
            marcado = st.checkbox("Foi isso? " + motor.MOTIVOS[sinal], key="sim_" + sinal)
            if marcado:
                motivo = sinal
        elif texto:
            st.caption("Não identifiquei uma causa clara. Você pode pular.")
    if st.button("Ver correção", type="primary"):
        registro["motivo"] = motivo
        r["fase"] = "explicar"
        st.rerun()


def corrigir(q, reg):
    escolha = reg["resposta"] or "Em branco"
    st.markdown(
        "**"
        + {"acerto": "Acertou", "erro": "Vamos rever", "branco": "Em branco"}[reg["resultado"]]
        + "**"
    )
    st.write(f"Sua resposta — {escolha}  ·  Correta — {q['correta']}")
    st.write(q["explicacao"])
    st.caption(q["pista"])
    st.caption(f"{q['origem'].capitalize()} · {q['id']} · {q['fonte']}")


def desenho(q):
    """Representação opcional construída só com os inteiros já conferidos do piloto."""
    if not q.get("verificacao"):
        return
    tipo, a, b = q["verificacao"]
    if not (0 < a <= 200 and 0 < b <= 100 and q["correta"].isdigit()):
        return
    valor = int(q["correta"])
    with st.expander("Ver com um desenho"):
        if tipo == "percentual":
            st.write(
                f"Divida o total de {a} em 100 partes iguais. As {b} partes destacadas valem {valor} juntas."
            )
            lado = 10
            blocos = "".join(
                '<span style="background:'
                + ("#087b6b" if n < b else "#dce7e7")
                + ';aspect-ratio:1;border-radius:2px"></span>'
                for n in range(100)
            )
            st.markdown(
                f'<div aria-hidden="true" style="display:grid;grid-template-columns:repeat({lado},1fr);gap:3px;width:150px">{blocos}</div>',
                unsafe_allow_html=True,
            )
        elif tipo in ("partilha", "custo_unitario") and a == valor * b:
            unidade = "reais" if tipo == "custo_unitario" else "unidades"
            st.write(
                f"Cada quadro representa um grupo de {valor} {unidade}. Conte os pontos de um quadro e compare com o total."
            )
            pontos = (
                '<span style="border-radius:50%;width:8px;height:8px;background:#087b6b"></span>'
                * valor
            )
            grupo = (
                '<span style="display:grid;gap:4px;grid-template-columns:repeat('
                + str(min(5, valor))
                + ',8px);padding:9px;border:1px solid #81b6ad;border-radius:9px;background:#edf8f5">'
                + pontos
                + "</span>"
            )
            st.markdown(
                '<div aria-hidden="true" style="display:flex;flex-wrap:wrap;gap:8px">'
                + grupo * b
                + "</div>",
                unsafe_allow_html=True,
            )
            st.write(f"{b} × {valor} = {a}")


def explicar(r, i, q):
    reg = r["resp"][i]
    d = orientacao(r, reg, True)
    corrigir(q, reg)
    with st.container(key="aviso"):
        escolher_apoio(q, r, d)
    desenho(q)
    ordem = r["ordem"]
    if len(ordem) == 1 and r["pos"] == 0:
        novos = [
            j
            for j, x in itens.items()
            if x["habilidade"] == q["habilidade"]
            and j != i
            and j not in r["excluidos"]
            and j not in ss.roteiro["vistos"]
        ]
        ordem.extend(novos[: d["exercicios"]])
    elif r["pos"] == 1 and d["reteste"] and len(ordem) == 2 and (ss.get("tempo") or 4) >= 4:
        extra = next(
            (
                j
                for j, x in itens.items()
                if x["habilidade"] == q["habilidade"]
                and j not in ordem
                and j not in r["excluidos"]
                and j not in ss.roteiro["vistos"]
            ),
            None,
        )
        if extra:
            ordem.append(extra)
    # Se já demonstrou aplicação independente no segundo item, dispensar o extra.
    if len(r["resp"]) >= 2 and not d["reteste"] and reg["confianca"] == "certeza":
        del ordem[r["pos"] + 1 :]
    faltam = len(ordem) - 1 - r["pos"]
    if faltam:
        st.caption(
            f"Fixação · {faltam} " + ("exercício novo" if faltam == 1 else "exercícios novos")
        )
        if st.button("Aplicar em outro caso", type="primary", **LARGO):
            r["pos"] += 1
            r["fase"] = "questao"
            st.rerun()
    elif len(ordem) == 1:
        st.caption("Não há outro exemplo inédito desse tema na amostra.")
    if st.button("Resumo deste treino"):
        travar_tempo(r)
        r["fase"] = "fim"
        st.rerun()


def pergunta(r, i, q):
    modo = r["modo"]
    agora = modo in GUIADOS
    st.markdown("**" + q["pergunta"] + "**")
    opcoes = q["opcoes"] + ["Em branco"]
    antes = r["marcas"].get(i, {})
    anterior = antes.get("resposta")
    indicado = opcoes.index(anterior if anterior else "Em branco") if anterior is not None else None
    with st.container(key="respostas"):
        escolha = st.radio(
            "Sua resposta",
            opcoes,
            index=indicado,
            key="r" + r["uid"] + i,
            label_visibility="collapsed",
        )
    conf = None
    if modo != "real":
        ant = antes.get("confianca")
        ch = list(CONFIANCA)
        ini = list(CONFIANCA.values()).index(ant) if ant else None
        titulo = (
            "Confiança · opcional"
            if r["editando"]
            else "Indique a confiança e depois registre a resposta" if PCPE else "Toque na confiança para confirmar e avançar"
        )
        conf = CONFIANCA.get(
            st.radio(
                titulo,
                ch,
                index=ini,
                horizontal=True,
                disabled=escolha is None,
                key="c" + r["uid"] + i,
            )
        )
    motivo = None
    if PCPE and escolha not in (None, "Em branco") and modo != "real" and not agora:
        motivos_pcpe = {
            "Não estudei o assunto": "base",
            "Confundi duas regras ou alternativas": "confusao",
            "Já vi, mas esqueci": "base",
            "Travei na leitura": "leitura",
            "Travei no cálculo": "calculo",
            "Fui por eliminação": "confusao",
        }
        motivo_rotulo = st.selectbox("O que aconteceu? (opcional)", list(motivos_pcpe), index=None, key="pcmot" + r["uid"] + i)
        motivo = motivos_pcpe.get(motivo_rotulo)
    texto = "Confirmar" if agora else "Registrar e avançar"
    if modo != "real":
        texto += " sem indicar confiança" if not PCPE else ""
    if r["editando"]:
        texto = "Salvar e voltar à revisão"
    avancar = st.button(
        texto,
        type="primary" if modo == "real" or r["editando"] else "secondary",
        disabled=escolha is None,
        key="enviar_" + r["uid"] + i,
    )
    if PCPE and not agora and not r["editando"] and st.button("Corrigir o que já fiz", disabled=escolha is None and not r["marcas"], key="parcial_" + r["uid"] + i):
        if escolha is not None:
            r["marcas"][i] = {"resposta": "" if escolha == "Em branco" else escolha, "confianca": conf, "motivo": motivo, "motivo_relato": locals().get("motivo_rotulo")}
        for j in r["ordem"]:
            r["marcas"].setdefault(j, {"resposta": "", "confianca": None})
        fechar(r)
    if escolha is not None and (avancar or (conf and not r["editando"] and (not PCPE or agora))):
        resposta = "" if escolha == "Em branco" else escolha
        r["marcas"][i] = {"resposta": resposta, "confianca": conf, "motivo": motivo, "motivo_relato": locals().get("motivo_rotulo")}
        if agora:
            reg = decidir_uma(r, i, resposta, conf)
            r["resp"][i] = reg
            d = orientacao(r, reg, False)
            r["fase"] = (
                "motivo" if d["acao"] == "sondar" or conf in ("duvida", "chute") else "explicar"
            )
        elif r["editando"] or r["pos"] + 1 == len(r["ordem"]):
            r["editando"] = False
            r["fase"] = "revisar"
        else:
            if modo in ("rapido", "diagnostico"):
                # Somente a ordem dos itens ainda não vistos pode mudar.
                resultado = decidir_uma(r, i, resposta, conf)["resultado"]
                if resultado in ("erro", "branco") or conf in ("duvida", "chute"):
                    candidatos = [
                        j
                        for j in r["ordem"][r["pos"] + 1 :]
                        if j not in r["marcas"] and itens[j]["habilidade"] == q["habilidade"]
                    ]
                    if candidatos:
                        r["ordem"].remove(candidatos[0])
                        r["ordem"].insert(r["pos"] + 1, candidatos[0])
            r["pos"] += 1
        st.rerun()


def travar_tempo(r):
    # O relatório não deve incluir a confiança retrospectiva nem novos reruns.
    if "duracao_segundos" not in r:
        inicio = r.get("inicio")
        if inicio is not None:
            r["duracao_segundos"] = int(max(0, time.time() - inicio))


def fechar(r):
    travar_tempo(r)
    r["resp"] = {i: decidir_uma(r, i, **r["marcas"][i]) for i in r["ordem"]}
    r["fase"] = "fim"
    st.rerun()


def revisar(r):
    st.write(
        "Confira as respostas. Toque em uma questão para alterar a marcação antes de encerrar."
    )
    for n, i in enumerate(r["ordem"]):
        resposta = r["marcas"][i]["resposta"] or "Em branco"
        if st.button(f"Questão {n + 1}  ·  {resposta}  ·  Revisar", key="editar" + i):
            r["pos"] = n
            r["editando"] = True
            r["fase"] = "questao"
            st.rerun()
    if st.button("Encerrar e travar respostas", type="primary"):
        if r["modo"] == "real":
            travar_tempo(r)
            r["fase"] = "relato"
            st.rerun()
        fechar(r)


def relato_final(r):
    st.write(
        "Respostas encerradas. Se quiser, indique agora a confiança que tinha em cada questão."
    )
    for n, i in enumerate(r["ordem"]):
        r["marcas"][i]["confianca"] = CONFIANCA.get(
            st.radio(
                f"Questão {n + 1} · relato retrospectivo",
                list(CONFIANCA),
                index=None,
                horizontal=True,
                key="final" + i,
            )
        )
    if st.button("Ver resultado", type="primary"):
        fechar(r)


def resumo(r):
    a = acertos(r)
    st.subheader(f"{a['acertos']} de {a['total']} acertos")
    if PCPE:
        por_disc = {}
        for i, reg in r["resp"].items():
            por_disc.setdefault(itens[i]["disciplina"], Counter())[reg["resultado"]] += 1
        if r["modo"] == "real":
            st.caption("Formato objetivo: 1 ponto por acerto, sem desconto. Rodada autoral; não substitui a prova completa, redação ou demais etapas.")
        duvidas = sum(reg["confianca"] in ("duvida","chute") for reg in r["resp"].values())
        duracao = r.get("duracao_segundos")
        tempo_relato = "não registrado" if duracao is None else f"{duracao//60} min {duracao%60} s"
        partes = [
            "PC-PE AGENTE · " + NOMES[r["modo"]] + " · base autoral v" + base["versao"],
            f"Nota: {a['acertos']}/{a['total']} | erros: {a['erros']} | brancos: {a['brancos']} | dúvida/chute: {duvidas} | tempo corrido: {tempo_relato}",
        ]
        st.markdown("**Diagnóstico por disciplina**")
        for nome, c in por_disc.items():
            linha = f"{nome}: {c['acerto']} certas, {c['erro']} erradas e {c['branco']} em branco"
            st.write(linha)
            partes.append(linha)
        revisao = []
        for i in a["reteste"]:
            reg, q = r["resp"][i], itens[i]
            partes.append(f"{i} | {q['disciplina']} / {q['habilidade']} | {reg['resultado']} | {reg['confianca'] or 'confiança não informada'} | {reg.get('motivo_relato') or reg['motivo'] or 'motivo não informado'} | {q['explicacao']}")
            revisao.append(q["explicacao"])
        relatorio = "\n".join(partes)
        with st.expander("Levar relatório para IA -ESTUDOS"):
            st.text_area("Texto para copiar e colar no projeto", value=relatorio, height=230)
            st.download_button("Baixar relatório TXT", relatorio, file_name="pc-pe-rodada.txt", mime="text/plain")
            st.link_button("Abrir IA -ESTUDOS", "https://chatgpt.com/g/g-p-695cde8f23248191a0df981a3a3ba13a/project")
            st.caption("O aplicativo não envia dados automaticamente ao ChatGPT.")
        if revisao:
            pcpe_revisao.render_revisao(st, [(itens[i], r["resp"][i]) for i in r["resp"]], "objetiva")
            with st.expander("Resumo e áudio de revisão"):
                trecho = " ".join(dict.fromkeys(revisao[:5]))
                st.write(trecho)
                st.caption("Teste a memória: explique a regra em voz alta sem ler. Depois confira e resolva outro caso da mesma habilidade.")
                texto_seguro = json.dumps(trecho, ensure_ascii=True).replace("<", r"\u003c")
                st.components.v1.html("""<button id="ler" style="min-height:40px">Ouvir revisão</button> <button id="parar" style="min-height:40px">Parar</button><p id="status" role="status"></p><script>document.querySelector('#ler').onclick=()=>{if(!window.speechSynthesis){document.querySelector('#status').textContent='Sem voz neste navegador.';return;}speechSynthesis.cancel();const a=new SpeechSynthesisUtterance(""" + texto_seguro + """);a.lang='pt-BR';a.onerror=()=>document.querySelector('#status').textContent='Áudio indisponível. Leia o resumo.';speechSynthesis.speak(a);};document.querySelector('#parar').onclick=()=>window.speechSynthesis?.cancel();</script>""", height=90)
    st.write(
        f"Erros · {a['erros']}   |   Em branco · {a['brancos']}   |   Reteste · {len(a['reteste'])}"
    )
    if r["modo"] in GUIADOS:
        primeira = next(iter(r["resp"].values()))
        st.caption(
            "Primeira tentativa · "
            + {"acerto": "Acerto", "erro": "Erro", "branco": "Em branco"}[primeira["resultado"]]
            + f"   |   Acertos na fixação · {a['acertos'] - int(primeira['resultado'] == 'acerto')}/{a['total'] - 1}"
            if a["total"] > 1
            else "Resultado desta tentativa inicial."
        )
    elif r["modo"] == "reteste":
        st.caption(
            "Este resultado é separado da nota original. A prática antecipada não comprova retenção."
        )
    else:
        st.caption("Resultado bruto da rodada. Cada marcação final conta uma vez.")
    for n, (i, reg) in enumerate(r["resp"].items(), 1):
        with st.expander(f"{n} · {itens[i]['habilidade']}"):
            st.write(itens[i]["pergunta"])
            corrigir(itens[i], reg)
            if r["modo"] == "reteste":
                st.caption("Questão que originou este reteste · " + r["origens"][i])
    usados = list(dict.fromkeys(r["excluidos"] + list(r["resp"])))
    if a["reteste"]:
        temas = [
            {
                "id": j,
                "elegivel": True,
                "erro_certeza": r["resp"][j]["resultado"] == "erro"
                and r["resp"][j]["confianca"] == "certeza",
                "recorrente": sum(
                    1 for k in a["reteste"] if itens[k]["habilidade"] == itens[j]["habilidade"]
                )
                > 1,
            }
            for j in a["reteste"]
        ]
        i = motor.priorizar(temas)
        alvo = itens[i]["habilidade"]
        st.markdown("**Próximo foco** · " + alvo)
        reg = r["resp"][i]
        d = motor.decidir(
            r["modo"],
            resultado=reg["resultado"],
            validado=True,
            encerramento=motor.MODOS[r["modo"]],
            relato_finalizado=True,
            sondado=True,
            motivo=reg["motivo"],
            confianca=reg["confianca"],
            dias=ss.get("prazo"),
        )
        dias = d["revisar_em_dias"]
        st.write(
            "Tente de novo sem ajuda em outro momento hoje."
            if dias == 0
            else (
                "Reteste sugerido amanhã, sem consulta."
                if dias == 1
                else f"Reteste sugerido em {dias} dias, sem consulta."
            )
        )
        disponiveis = [
            j for j, x in itens.items() if j not in ss.roteiro["vistos"] and x["habilidade"] == alvo
        ]
        if disponiveis and st.button("Praticar agora com outro exemplo", type="primary"):
            nova("aula", disponiveis[0], usados)
    else:
        st.write("Tente um caso novo depois de um intervalo para confirmar o que ficou.")
    revisoes()
    if st.button("Voltar ao início", key="inicio_resumo", **LARGO):
        menu()
    st.caption("As revisões ficam nesta sessão. Nenhum lembrete é enviado.")


r = ss.get("amostra")
if not r:
    st.title("🧠 Tutor IA Adaptativo")
    st.caption(f"{base['titulo']} · Banco autoral · {len(itens)} itens disponíveis")
else:
    st.caption(f"🧠  Tutor IA Adaptativo    /    {base['titulo']}    /    Questões autorais")
if r and r["fase"] == "fim" and not r.get("registrada"):
    ss.roteiro = motor.concluir_rodada(base, ss.roteiro, r, time.time(), ss.get("prazo"))
    ss.ultimo = dict(modo=NOMES[r["modo"]], **acertos(r))
    if r["modo"] == "real":
        ss.provas += 1
    r["registrada"] = True
with st.sidebar:
    st.header("Painel do candidato")
    if not r:
        st.selectbox(
            "Tema da aula ou do simulado guiado",
            list(dict.fromkeys(q["habilidade"] for q in itens.values())),
            key="tema",
            index=None,
            placeholder="Começar pelo primeiro tema",
        )
        with st.expander("Identificação opcional"):
            st.caption(
                "Prefira um apelido. Esses campos não alteram a base de questões e ficam fora do roteiro."
            )
            for campo in ("Nome do candidato", "Concurso", "Cargo", "Banca examinadora"):
                st.text_input(campo, max_chars=64)
    st.number_input(
        "Minutos disponíveis hoje",
        min_value=1,
        max_value=1440,
        value=None,
        key="tempo",
        disabled=bool(r),
    )
    st.number_input(
        "Dias até a prova", min_value=0, max_value=3650, value=None, key="prazo", disabled=bool(r)
    )
    st.divider()
    if (not r or r["fase"] == "fim") and ss.get("ultimo"):
        a = ss.ultimo
        st.caption("Última rodada · " + a["modo"])
        st.metric("Questões fechadas", a["total"])
        st.metric("Taxa de acertos", f"{a['acertos'] / a['total']:.0%}" if a["total"] else "—")
    if r and r["fase"] != "fim" and st.button("Sair e descartar treino"):
        menu()
    st.caption(f"Versão 0.5.2 · Núcleo {motor.VERSAO} · sessão temporária")

if not r:
    menu_inicial()
else:
    st.subheader(NOMES[r["modo"]])
    if r["fase"] in ("questao", "motivo", "explicar"):
        i = r["ordem"][r["pos"]]
        q = itens[i]
        if r["modo"] in GUIADOS:
            st.caption(
                "Tentativa inicial"
                if r["pos"] == 0
                else f"Fixação {r['pos']} de {len(r['ordem']) - 1}"
            )
        else:
            st.progress(
                (r["pos"] + 1) / len(r["ordem"]),
                text=f"Questão {r['pos'] + 1} de {len(r['ordem'])}",
            )
        if r["fase"] == "questao":
            pergunta(r, i, q)
        elif r["fase"] == "motivo":
            st.write(q["pergunta"])
            apoio_opcional(r, q, r["resp"][i])
        else:
            st.write(q["pergunta"])
            explicar(r, i, q)
    elif r["fase"] == "revisar":
        revisar(r)
    elif r["fase"] == "relato":
        relato_final(r)
    elif r["fase"] == "fim":
        resumo(r)
