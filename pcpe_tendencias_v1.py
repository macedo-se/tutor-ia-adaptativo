"""Piloto auditável sobre formas de cobrança: não prevê enunciados."""
from collections import Counter
import json
import math
from pathlib import Path

BANCO = Path(__file__).with_name("pcpe_amostra_tendencias.json")
MIN_TESTES_TEMPORAIS = 3
FONTES_METODO = {
    "Validação por ordem cronológica (Hyndman/Athanasopoulos)": "https://otexts.com/fpptr/tscv.html",
    "Perdas logarítmica e de Brier (Gneiting/Raftery)": "https://sites.stat.washington.edu/raftery/Research/PDF/Gneiting2007jasa.pdf",
    "Suavização de categorias com amostras pequenas (Hausser/Strimmer)": "https://jmlr.org/papers/volume10/hausser09a/hausser09a.pdf",
}


def dados():
    return json.loads(BANCO.read_text(encoding="utf-8"))


def elegiveis(prova, rotulos):
    return [r for r in prova["itens"] if r["status"] == "válida/aderente" and r["tema"] in rotulos]


def pesos(temas, contagens, alpha=1.0):
    """Uma pseudocontagem por tema evita declarar chance zero por falta de dados."""
    if not temas or alpha <= 0 or any(contagens.get(t, 0) < 0 for t in temas):
        raise ValueError("Prior inválido.")
    total = sum(contagens.get(t, 0) for t in temas) + alpha * len(temas)
    return {t: (contagens.get(t, 0) + alpha) / total for t in temas}


def pontuar(p, avaliacao):
    n = sum(avaliacao.values())
    if not n:
        return None
    ll = -sum(v * math.log(p[k]) for k, v in avaliacao.items()) / n
    br = sum(v * sum((pr - (t == k)) ** 2 for t, pr in p.items()) for k, v in avaliacao.items()) / n
    return {"log": ll, "brier": br}


def backtest(d, alpha=1):
    temas = tuple(d["temas"])
    provas = sorted(d["provas"], key=lambda x: (x["data"], x["id"]))
    if len({p["id"] for p in provas}) != len(provas):
        raise ValueError("Uma única entrada por aplicação.")
    saida = []
    for i, alvo in enumerate(provas):
        treino = [p for p in provas[:i] if p.get("resultado_final_data") and p["data"] <= p["resultado_final_data"] < alvo["data"]]
        if not treino:
            continue
        antigos = Counter(r["tema"] for p in treino for r in elegiveis(p, temas))
        reais = Counter(r["tema"] for r in elegiveis(alvo, temas))
        if not antigos or not reais:
            continue
        base = pesos(temas, {})
        freq = pesos(temas, antigos, alpha)
        saida.append({"treino": [p["id"] for p in treino], "teste": alvo["id"], "N_treino": sum(antigos.values()),
                      "N_teste": sum(reais.values()), "uniforme": pontuar(base, reais),
                      "frequencia": pontuar(freq, reais),
                      "temas_nos_dois": tuple(sorted(antigos.keys() & reais.keys()))})
    return saida


def historico_habilitado(d, testes):
    # Uma prova de outro estado é piloto; não extrapolar sem vários alvos comparáveis.
    comparaveis = {p["id"] for p in d["provas"] if p.get("coorte") == "mesmo cargo e órgão"}
    checados = [t for t in testes if t["teste"] in comparaveis]
    return len(checados) >= MIN_TESTES_TEMPORAIS and all(
        sum(t["frequencia"][k] - t["uniforme"][k] for t in checados) < 0
        for k in ("log", "brier")
    )


def render(st, iniciar_pratica=None):
    d = dados()
    testes = backtest(d)
    with st.expander("📊 Padrões da banca e teste da estratégia"):
        st.markdown("**Primeiro, o edital. Depois, histórico e erros do treino.**")
        st.caption("O piloto abaixo é só de Contabilidade, não de todo o concurso. Não estima chance de aprovação nem enunciados da prova.")
        st.write("Fixamos 11 categorias do edital, marcamos um tema principal por questão e separamos o jeito de cobrar. Excluímos anuladas e itens fora do escopo ou apenas adjacentes.")
        for p in d["provas"]:
            st.markdown(f"**{p['rotulo']}** · {p['coorte']}")
            st.markdown(f"[Caderno oficial]({p['caderno']}) · [Gabarito definitivo]({p['gabarito']}) · [Data do resultado final]({p['resultado_final_url']})")
            st.dataframe([{"Questão": r["n"], "Tema": d["temas"].get(r["tema"], r["tema"]),
                           "Como cobra": r["forma"], "Uso no teste": r["status"]} for r in p["itens"]],
                         hide_index=True)
        for r in testes:
            st.write(f"Teste retrospectivo: {r['treino'][0]} ({r['N_treino']} itens aderentes) → {r['teste']} ({r['N_teste']} válidos).")
            st.dataframe([{"Modelo": "Uniforme (referência)", "Perda logarítmica": round(r["uniforme"]["log"], 3), "Brier": round(r["uniforme"]["brier"], 3)},
                          {"Modelo": "Frequência suavizada", "Perda logarítmica": round(r["frequencia"]["log"], 3), "Brier": round(r["frequencia"]["brier"], 3)}], hide_index=True)
            st.caption("Nos dois indicadores, menor é melhor. Não é uma nota de prova.")
            st.write("Famílias observadas nas duas provas: " + ", ".join(d["temas"][t] for t in r["temas_nos_dois"]) + ".")
        if not historico_habilitado(d, testes):
            st.info("Amostra insuficiente para usar frequência como previsão. O treino mantém a cobertura do edital e usa suas lacunas para escolher o que revisar. As formas de cobrança históricas servem para variar a prática.")
        st.caption("Excluímos a PC-PE 2016 deste recorte: seu caderno não tinha o bloco de Contabilidade. Não misturamos bancos autorais nem modelos Certo/Errado.")
        st.write("Aplicação prática: sobre o mesmo assunto, treine três formatos. Em Balanço Patrimonial, classifique uma conta, calcule o patrimônio líquido e explique o efeito de uma operação em duas contas.")
        if iniciar_pratica:
            aberta = st.session_state.get("focus_rodada")
            if st.button("Treinar Balanço Patrimonial em 3 formatos", disabled=bool(aberta and aberta.get("resultado") is None), key="banca_3_formatos"):
                iniciar_pratica()
            if aberta and aberta.get("resultado") is None:
                st.caption("Finalize o treino por assunto em aberto para iniciar outro.")
        st.caption("Regra do piloto: proporção = (contagem + 1) ÷ (total + 11). Até haver pelo menos três testes temporais do mesmo cargo e órgão e melhora média nas duas métricas, não usar essa proporção para mexer no peso dos temas.")
        for nome, url in FONTES_METODO.items():
            st.markdown(f"[{nome}]({url})")
        st.download_button("Baixar amostra por questão (JSON)", BANCO.read_text(encoding="utf-8"),
                           file_name=BANCO.name, mime="application/json")
