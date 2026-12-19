"""Simulado objetivo semanal isolado; questões autorais, nunca previsões."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import random
import time

from pcpe_revisao import render_revisao
from penal_pcpe import itens_penal
TZ = ZoneInfo("America/Maceio")
LIMITE = 4 * 60 * 60
CHAVE_RELOGIO = "pcpe_simulado_semanal_inicio"
CPC = "https://www.cpc.org.br/Arquivos/Documentos/573_CPC00%28R2%29.pdf"
EDITAL = "https://www.cebraspe.org.br/concursos/pc_pe_26"


def domingo_atual():
    hoje = datetime.now(TZ).date()
    hoje -= timedelta(days=(hoje.weekday() + 1) % 7)
    return hoje.isoformat()


def variantes(domingo):
    rng = random.Random(domingo)
    itens = []
    def montar(ref, disc, hab, enunciado, correta, distr, detalhe, secao, formato=str):
        opcoes = list(dict.fromkeys(formato(x) for x in [correta, *distr]))
        certa = formato(correta)
        if len(opcoes) != 5:
            raise ValueError("Alternativas repetidas " + ref)
        return dict(id=f"W{domingo}-{ref}", bloco="Específicos", disciplina=disc,
                    habilidade=disc + " · " + hab, pergunta=enunciado, correta=certa,
                    opcoes=opcoes, explicacao=detalhe, fonte=secao,
                    fonte_url=CPC if disc == "Contabilidade" else EDITAL, origem="autoral")
    dinheiro = lambda x: "R$ " + f"{x:,}".replace(",", ".")
    a = 100 * rng.randint(9, 35)
    b = rng.choice([110, 130, 170, 230, 290])
    c = a + b
    d = 10 * rng.randint(15, 49) + 1
    itens.append(montar("BP1", "Contabilidade", "Balanço patrimonial",
        f"Em uma pequena oficina há {dinheiro(a)} no caixa, {dinheiro(b)} em ferramentas e uma dívida de {dinheiro(d)}. Não há outros saldos. Qual é o patrimônio líquido?",
        c-d, [c, d, c+d, a+b-2*d],
        f"Caixa e ferramentas somam {dinheiro(c)} de ativo. O patrimônio líquido é o ativo menos a dívida: {dinheiro(c-d)}.",
        "CPC 00 (R2), itens 4.3, 4.26 e 4.63; Contabilidade Geral, tópicos 2 e 9.", dinheiro))
    k = 10 * rng.randint(10, 26)
    itens.append(montar("BP2", "Contabilidade", "Balanço patrimonial",
        f"Uma oficina compra a prazo uma ferramenta reconhecida como ativo por {dinheiro(k)}, sem entrada ou juros. Qual alternativa descreve o efeito imediato?",
        "Ativo e passivo aumentam pelo mesmo valor.",
        ["Aumenta só o caixa.", "Só o passivo aumenta.", "Ativo e patrimônio líquido aumentam.", "Passivo diminui e ativo sobe."],
        f"A ferramenta aumenta o ativo e a obrigação aumenta o passivo em {dinheiro(k)}. Não houve pagamento nem alteração no patrimônio líquido.",
        "CPC 00 (R2), itens 4.3, 4.26 e 4.63; Contabilidade Geral, tópicos 2 e 9."))
    k = rng.randint(14, 49)
    itens.append(montar("RL1", "Raciocínio Lógico", "Conjuntos",
        f"Uma turma tem {k+18} pessoas. {k} estudam Penal, 15 estudam Contabilidade e 7 estudam ambas. Quantas estudam pelo menos uma dessas duas matérias?",
        k+8, [k+15,k-7,k,k+18], f"Some os dois grupos e subtraia os 7 contados duas vezes: {k} + 15 − 7 = {k+8}.",
        "Edital, Raciocínio Lógico, tópico 14."))
    k = rng.randint(5, 29)
    itens.append(montar("RL2", "Raciocínio Lógico", "Razões e proporções",
        f"Três pessoas, todas no mesmo ritmo constante, revisam {3*k} páginas em uma hora. Seis pessoas, no mesmo ritmo individual e sem sobreposição, revisam quantas páginas em duas horas?",
        12*k, [3*k,6*k,9*k,15*k], f"Cada pessoa revisa {k} páginas em uma hora. Seis pessoas por duas horas fazem 6 vezes 2 vezes {k}, ou {12*k}.",
        "Edital, Raciocínio Lógico, tópicos 3 e 3.2."))
    k = rng.randint(8, 43)
    itens.append(montar("ES1", "Estatística", "Medidas de posição",
        f"Em três dias foram anotados {k}, {k+3} e {k+9} atendimentos. Qual é a média aritmética diária?",
        k+4, [k,k+3,k+6,k+9], f"Some os três valores e divida por três. São 3 vezes {k} mais 12, o que dá {k+4}. O valor do meio é a mediana, não a média.",
        "Edital, Estatística, tópico 1."))
    k = rng.randrange(2, 8)
    itens.append(montar("ES2", "Estatística", "Probabilidade condicional",
        f"Em um grupo há 12 pessoas: {k+2} estudam Português e, entre essas, {k} também estudam Matemática. Escolhe-se ao acaso uma pessoa entre as que estudam Português. Qual é a probabilidade de ela estudar Matemática?",
        f"{k}/{k+2}", [f"{k-2}/{k+2}",f"{k-1}/{k+2}",f"{k+1}/{k+2}",f"{k+2}/{k+2}"],
        f"A condição restringe o sorteio às {k+2} pessoas que estudam Português. Há {k} casos favoráveis nesse grupo.",
        "Edital, Estatística, tópico 2.2. Frações apresentadas como razões não reduzidas."))
    return itens


def montar(itens, semana):
    rng = random.Random(semana)
    base = {i: q for i, q in itens.items() if not q.get("reserva")}
    n = Counter(q["bloco"] for q in base.values())
    if n != {"Direito": 20, "Específicos": 40}:
        raise ValueError("Base objetiva não confere com o edital.")
    por_disc = defaultdict(list)
    for i, q in base.items():
        por_disc[q["disciplina"]].append(i)
    reservas = defaultdict(list)
    for q in itens.values():
        if q.get("reserva"):
            reservas[q["disciplina"]].append(q)
    reservas["Penal"].extend({**q, "bloco": "Direito"} for q in itens_penal())
    novas = variantes(semana)
    em_uso = set()
    for q in novas:
        candidatos = [i for i in por_disc[q["disciplina"]] if i not in em_uso]
        if not candidatos:
            continue
        tira = rng.choice(candidatos)
        em_uso.add(tira)
        base[tira] = q
    for disc, qs in reservas.items():
        candidatos = [i for i in por_disc[disc] if i not in em_uso]
        if candidatos:
            tira = rng.choice(candidatos)
            base[tira] = rng.choice(qs)
    final = []
    for bloco in ("Direito", "Específicos"):
        lote = [q for q in base.values() if q["bloco"] == bloco]
        rng.shuffle(lote)
        for q in lote:
            ops = list(q["opcoes"])
            rng.shuffle(ops)
            final.append({**q, "opcoes": ops})
    return final


def _relatorio(qs, marcas):
    pares = []
    for q in qs:
        marcado = marcas.get(q["id"])
        r = "branco" if marcado is None else "acerto" if marcado == q["correta"] else "erro"
        pares.append((q, dict(resultado=r, resposta=marcado, confianca=None)))
    return pares


def render(st, itens):
    ss = st.session_state
    st.markdown("**Objetiva de domingo: 60 questões A–E**")
    st.caption("20 Direito e 40 Conhecimentos Específicos. 1 ponto por acerto, zero por erro ou branco. Não há gabarito durante a prova.")
    st.caption("A edição muda aos domingos: 6 variações novas de Contabilidade, Lógica e Estatística; o restante gira entre itens autorais já revisados. Nem todos são inéditos.")
    rodada = ss.get("pcpe_domingo_rodada")
    if not rodada:
        if st.button("Iniciar objetiva de domingo", key="domingo_iniciar"):
            semana = domingo_atual()
            ss.setdefault(CHAVE_RELOGIO, time.time())
            ss["pcpe_domingo_rodada"] = dict(semana=semana, questoes=montar(itens, semana), marcas={}, bloco=0, fim=False, inicio=ss[CHAVE_RELOGIO])
            st.rerun()
        return
    qs, marcas = rodada["questoes"], rodada["marcas"]
    if not rodada["fim"]:
        restante = LIMITE - int(time.time() - rodada["inicio"])
        st.write(f"Rodada {rodada['semana']} · janela total restante: {max(0, restante)//60} min")
        if restante <= 0:
            st.warning("O tempo de prova acabou. Encerre para ver seu resultado.")
        bloco = rodada["bloco"]
        with st.form("domingo_bloco_" + str(bloco)):
            respostas = {}
            for n, q in enumerate(qs[bloco*10:bloco*10+10], bloco*10+1):
                st.write(f"{n}. {q['pergunta']}")
                arr = ["Em branco", *q["opcoes"]]
                marcado = marcas.get(q["id"]) or arr[0]
                r = st.radio("Alternativas", arr, index=arr.index(marcado),
                             key="do_" + rodada["semana"] + q["id"], label_visibility="collapsed",
                             format_func=lambda op, arr=arr: op if op == "Em branco" else f"{chr(64 + arr.index(op))}) {op}")
                respostas[q["id"]] = None if r == arr[0] else r
            a, b, c = st.columns(3)
            voltou = a.form_submit_button("Bloco anterior", disabled=bloco == 0 or restante <= 0)
            avancou = b.form_submit_button("Salvar e avançar", disabled=bloco == 5 or restante <= 0)
            fechou = c.form_submit_button("Entregar objetiva", disabled=bloco != 5 and restante > 0)
        if voltou or avancou or fechou:
            if restante > 0:
                marcas.update(respostas)
            if fechou:
                rodada["fim"] = True
                rodada["tempo"] = int(time.time() - rodada["inicio"])
            else:
                rodada["bloco"] += 1 if avancou else -1
            st.rerun()
        return
    pares = _relatorio(qs, marcas)
    c = Counter(r["resultado"] for _, r in pares)
    st.subheader(f"{c['acerto']}/60 · objetiva de domingo")
    st.caption(f"{c['erro']} erro(s), {c['branco']} em branco. O mínimo oficial de 30/60 não garante correção da redação.")
    st.write("Faça a redação antes de abrir a correção abaixo se quiser preservar o ensaio completo.")
    if st.checkbox("Mostrar diagnóstico, explicações e material de revisão", key="do_corr"):
        d = defaultdict(Counter)
        for q, r in pares:
            d[q["disciplina"]][r["resultado"]] += 1
        st.dataframe([{"Disciplina": k, "Certas": v["acerto"], "Erros": v["erro"], "Brancos": v["branco"]} for k, v in d.items()], hide_index=True)
        for n, (q, r) in enumerate(pares, 1):
            with st.expander(f"{n}. {r['resultado'].capitalize()} · {q['habilidade']}"):
                st.write(q["pergunta"])
                st.write("Marcou:", r["resposta"] or "Em branco")
                st.write("Gabarito:", q["correta"])
                st.write(q["explicacao"])
                st.caption(q["fonte"])
        render_revisao(st, pares, "domingo")
        txt = [f"PC-PE · objetiva de domingo · {rodada['semana']} · {c['acerto']}/60"]
        txt += [f"{q['id']} | {q['habilidade']} | {r['resultado']} | marcou {r['resposta'] or 'em branco'} | correta {q['correta']} | {q['explicacao']} | {q['fonte']}"
                for q,r in pares]
        st.download_button("Baixar correção da objetiva", "\n".join(txt), "pcpe-objetiva-domingo.txt", mime="text/plain")
    if rodada["semana"] != domingo_atual() and st.button("Preparar a edição deste domingo", key="do_nova"):
        ss.pop("pcpe_domingo_rodada", None)
        ss.pop(CHAVE_RELOGIO, None)
        st.rerun()
