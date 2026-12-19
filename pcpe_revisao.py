"""Revisão PC-PE: sinais da tentativa, material auditável e áudio no navegador."""
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ARQUIVO = Path(__file__).with_name("biblioteca_pcpe.json")
EDITAL = "https://www.cebraspe.org.br/concursos/pc_pe_26"
EVIDENCIA = "https://pubmed.ncbi.nlm.nih.gov/16507066/"
ESPACAMENTO = "https://pubmed.ncbi.nlm.nih.gov/16719566/"


def normal(s):
    return " ".join(re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKD", str(s).casefold()).encode("ascii", "ignore").decode()))


def biblioteca():
    if not ARQUIVO.exists():  # Ao testar módulos de forma independente.
        return {}
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))


def prioridade(q, r):
    resultado, conf = r.get("resultado"), normal(r.get("confianca") or "")
    if resultado == "erro":
        return 5 if conf == "certeza" else 4
    if resultado == "branco":
        return 3
    if resultado == "acerto" and conf in ("duvida", "chute"):
        return 2
    return 0


def focos(pares):
    grupos = defaultdict(list)
    for q, r in pares:
        if prioridade(q, r):
            grupos[q["habilidade"]].append((q, r))
    ocorrencias = {
        d["discipline"]: d["valid"]
        for prova in biblioteca().get("historical_exams", [])
        if prova.get("included_in_discipline_frequency")
        for d in prova.get("discipline_counts", [])
    }
    return sorted(grupos.items(), key=lambda g: (-sum(prioridade(*p) for p in g[1]),
                 -len(g[1]), -ocorrencias.get(g[1][0][0].get("disciplina"), 0), g[0]))


def resposta_texto(q, r):
    valor = r.get("resposta")
    if not valor:
        return ""
    op = q.get("opcoes")
    if isinstance(op, dict) and valor in op:
        return op[valor]
    if isinstance(op, list) and valor in list("ABCDE")[:len(op)]:
        return op[ord(valor) - ord("A")]
    return str(valor)


def roteiro_lacuna(tema, pares, limite=3):
    """Só usar casos registrados; não adivinhar o motivo nem ler texto privado."""
    trechos = []
    vistos = set()
    for q, r in sorted(pares, key=lambda p: -prioridade(*p)):
        explicacao = str(q.get("explicacao") or "").strip()
        if not explicacao or explicacao in vistos:
            continue
        vistos.add(explicacao)
        estado = r.get("resultado")
        marcado = resposta_texto(q, r)
        if estado == "erro":
            frase = "A armadilha deste caso foi escolher: " + marcado.rstrip(".") + ". " if marcado else "Neste caso houve erro. "
        elif estado == "branco":
            frase = "Este caso ficou em branco. "
        else:
            frase = "Houve acerto, mas sem segurança. "
        motivos = {"não conhecia a regra": "Você marcou que não conhecia a regra. ",
                   "confundi conceitos": "Você marcou que confundiu os conceitos. ",
                   "travei na leitura": "Você marcou que travou na leitura. ",
                   "travei na conta": "Você marcou que travou na conta. ",
                   "fui por eliminação": "Você marcou que foi por eliminação. "}
        trechos.append(frase + motivos.get(str(r.get("motivo") or "").lower(), "") + explicacao)
        if len(trechos) == limite:
            break
    if not trechos:
        return ""
    return tema.replace("·", ":") + ". " + " ".join(trechos)


def pauta_podcast(tema, pares):
    roteiro = roteiro_lacuna(tema, pares)
    return ("Crie um áudio curto em português do Brasil. Um tema, sem apresentação dos locutores, "
            "piadas, perguntas, quiz ou cálculos para o ouvinte. Comece pela armadilha registrada, "
            "diga a regra em palavras simples e resolva um exemplo até o fim. Não atribua ao aluno "
            "um motivo que ele não informou; não introduza matérias paralelas. Encerre repetindo "
            "a distinção que evitava o erro. Use somente estas evidências e as fontes oficiais anexadas:\n\n"
            + roteiro)


def encontrar_ficha(tema, dados):
    nt = " " + normal(tema) + " "
    c = []
    for f in dados.get("focus_topics", []):
        if "processo penal" in nt and "direito penal" in normal(f.get("label", "")):
            continue
        nomes = [f.get("label", ""), *f.get("aliases", [])]
        a = max([len(normal(n)) for n in nomes if normal(n) and " " + normal(n) + " " in nt] or [0])
        if a:
            c.append((a, f))
    return max(c, key=lambda v: v[0])[1] if c else {}


def _audio(st, texto):
    payload = json.dumps(texto, ensure_ascii=True).replace("<", r"\u003c")
    html = """<button id="ler" style="min-height:44px">Ouvir revisão</button>
<button id="pausar" style="min-height:44px">Parar</button><p id="estado" role="status"></p>
<script>const e=document.getElementById('estado'), s=window.speechSynthesis;
document.getElementById('ler').onclick=()=>{if(!s){e.textContent='Sem voz neste navegador.';return;}
s.cancel();const a=new SpeechSynthesisUtterance(""" + payload + """);a.lang='pt-BR';a.rate=.94;
a.onerror=()=>{e.textContent='A voz do navegador falhou. Leia ou baixe o roteiro.';};
a.onend=()=>{e.textContent='';};e.textContent='Reproduzindo.';s.speak(a);};
document.getElementById('pausar').onclick=()=>{if(s){s.cancel();}e.textContent='';};</script>"""
    st.components.v1.html(html, height=112)


def render_revisao(st, pares, prefixo):
    resultado = focos(pares)
    if not resultado:
        return
    dados = biblioteca()
    with st.expander("🎧 Revisão dos meus erros por assunto"):
        st.caption("Prioridade: erro com certeza, erro, branco, acerto com dúvida/chute. Empate: número de ocorrências da disciplina na prova comparável de 2024.")
        temas = [t for t, _ in resultado]
        tema = st.selectbox("Qual lacuna revisar?", temas, key=prefixo + "_rev")
        registros = dict(resultado)[tema]
        c = Counter(r["resultado"] for _, r in registros)
        st.write(f"{c['erro']} erro(s), {c['branco']} em branco, {c['acerto']} acerto(s) inseguro(s) neste tema.")
        resumo = roteiro_lacuna(tema, registros)
        st.write(resumo)
        st.caption("Áudio curto narrado pelo navegador, sem perguntas. Ouça com a moto parada.")
        _audio(st, resumo)
        st.download_button("Baixar roteiro de podcast", pauta_podcast(tema, registros),
                           file_name="pcpe-podcast-do-tema.txt", mime="text/plain", key=prefixo + "_pod")
        fichas = encontrar_ficha(tema, dados)
        if fichas:
            render_recursos(st, fichas, prefixo + "_aula")
        else:
            st.markdown("[Consultar a biblioteca de fontes no portal da banca](" + EDITAL + ")")
        st.caption("Depois, sem olhar, explique a regra em uma frase. Reteste amanhã; se firmar, repita em alguns dias.")
        st.markdown(f"[Prática de recuperação]({EVIDENCIA}) · [revisão espaçada]({ESPACAMENTO})")


def render_recursos(st, topico, chave):
    from simulado_semanal import render_ficha_video

    tema = str(topico.get("label", "Tema"))
    videos = topico.get("videos", [])
    url = None
    for v in videos:
        if isinstance(v, dict) and isinstance(v.get("url"), str) and v["url"].startswith(("https://www.youtube.com/", "https://youtu.be/")):
            url = url or v["url"]
            st.link_button(v.get("label") or v.get("title") or "Abrir videoaula", v["url"])
    if not url:
        st.caption("Não há videoaula auditada para este recorte no catálogo.")
    for fonte in topico.get("sources", []):
        if fonte.get("url", "").startswith("https://"):
            st.markdown(f"[{fonte.get('label', 'Fonte')}]({fonte['url']})")
    ficha = topico.get("worksheet", [])
    if isinstance(ficha, dict):
        ficha = [x for v in ficha.values() for x in (v if isinstance(v, list) else [v])]
    if isinstance(ficha, str):
        ficha = [ficha]
    render_ficha_video(tema, tuple(str(x) for x in ficha[:8]), url=url, key=chave)


def render_biblioteca(st):
    dados = biblioteca()
    with st.expander("📚 Biblioteca PC-PE: edital, banca e estudo"):
        st.caption("Conteúdo conferido nas fontes oficiais nas datas indicadas. Frequência histórica não é previsão.")
        st.link_button("Conferir publicações atuais do Cebraspe", EDITAL)
        if dados.get("updated_on"):
            st.caption("Última atualização da biblioteca: " + str(dados["updated_on"]))
        for d in dados.get("documents", []):
            if d.get("url", "").startswith("https://"):
                st.markdown(f"[{d.get('label') or d.get('title') or 'Documento oficial'}]({d['url']})")
        for prova in dados.get("historical_exams", []):
            st.markdown("**" + (prova.get("label") or prova.get("title") or prova.get("id") or "Prova histórica") + "**")
            cols = prova.get("discipline_counts") or prova.get("counts") or []
            if cols:
                st.caption(f"{prova.get('printed')} impressas; {prova.get('valid')} válidas. Frequência observada em 1 aplicação.")
                den = max(1, int(prova.get("valid") or 1))
                st.dataframe([{"Disciplina": r["discipline"], "Impressas": r["printed"], "Válidas": r["valid"],
                               "% válidas": f"{100*r['valid']/den:.1f}%"} for r in cols], hide_index=True)
            for c in prova.get("cadernos", []):
                if c.get("url", "").startswith("https://"):
                    st.markdown(f"[{c['label']}]({c['url']})")
                if c.get("gabarito_url", "").startswith("https://"):
                    st.markdown(f"[Gabarito definitivo correspondente]({c['gabarito_url']})")
            for k, v in prova.items():
                if isinstance(v, str) and v.startswith("https://"):
                    st.markdown("[" + k.replace("_", " ") + "](" + v + ")")
                if isinstance(v, list) and k in ("sources", "links", "documents"):
                    for s in v:
                        if isinstance(s, dict) and s.get("url", "").startswith("https://"):
                            st.markdown(f"[{s.get('label', 'Documento oficial')}]({s['url']})")
            if prova.get("notable_items"):
                st.caption("Exemplos no caderno: " + "; ".join(
                    f"Q{x['number']} — {x['topic']}" for x in prova["notable_items"]
                ))
        st.caption(dados.get("methodology", {}).get("limits", ""))
        topicos = dados.get("focus_topics", [])
        if topicos:
            f = st.selectbox("Escolha um tema para estudar", topicos, format_func=lambda t: t["label"],
                             key="pcpe_biblio_escolha")
            st.caption(str(f.get("exam_section", "")))
            render_recursos(st, f, "biblio")
        if ARQUIVO.exists():
            st.download_button("Baixar biblioteca e método de auditoria (JSON)", ARQUIVO.read_text(encoding="utf-8"),
                               file_name="biblioteca_pcpe.json", mime="application/json")
