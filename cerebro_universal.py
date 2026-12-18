"""Tutor IA • núcleo adaptativo. Arquivos lidos como dados UTF-8."""

import json
import math
import re
import unicodedata
from collections import Counter
from datetime import date
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener

PASTA = Path(__file__).resolve().parent
TEXTO = (PASTA / "00_CEREBRO_UNIVERSAL_ADAPTATIVO.txt").read_text(encoding="utf-8-sig")
INSTRUCOES, _politica = TEXTO.split("\n[POLITICA_JSON]\n")
REGRAS = json.loads(_politica)
VERSAO = REGRAS["versao"]
MODOS = REGRAS["modos"]
ACOES = REGRAS["acoes"]
if MODOS != {
    "aula": "imediata",
    "guiado": "imediata",
    "rapido": "bloco",
    "diagnostico": "rodada",
    "real": "prova",
    "reteste": "bloco",
}:
    raise ValueError("Política de correção incompatível. Confira o arquivo do núcleo.")
if not (
    len(REGRAS["revisao_dias"]) == 3
    and all(type(d) is int and d > 0 for d in REGRAS["revisao_dias"])
):
    raise ValueError("Intervalos de revisão inválidos.")
MOTIVOS = {
    "leitura": "Entender a pergunta",
    "base": "Não conhecia a regra",
    "calculo": "Fazer a conta",
    "confusao": "Confundi duas regras",
    "esquecimento": "Esqueci",
    "tempo": "Faltou tempo",
}

# Pequeno classificador por vizinho mais próximo. Só sugere um motivo.
# As frases são exemplos sintéticos, nunca respostas reais de alunos.
AMOSTRAS = {
    "leitura": [
        "não entendi o enunciado",
        "não entendi a pergunta",
        "não sei o que pede",
        "não entendi o texto",
        "palavra difícil",
        "dificuldade para ler",
    ],
    "base": [
        "não sei dividir",
        "nunca estudei isso",
        "não conheço a regra",
        "não sei por onde começar",
        "não sei qual operação usar",
        "não aprendi",
    ],
    "calculo": [
        "errei a conta",
        "travei no cálculo",
        "errei a divisão",
        "errei a multiplicação",
        "fiz a conta errada",
        "errei o cálculo",
        "errei ao somar",
    ],
    "confusao": [
        "confundi as regras",
        "misturei as fórmulas",
        "troquei as operações",
        "confundi os conceitos",
    ],
    "esquecimento": [
        "esqueci a fórmula",
        "deu branco",
        "não lembrei da regra",
        "eu sabia mas esqueci",
    ],
    "tempo": ["faltou tempo", "demorei muito", "acabou o tempo", "estava com pressa"],
}


def _termos(texto):
    frase = unicodedata.normalize("NFKD", texto.casefold()).encode("ascii", "ignore").decode()
    palavras = re.findall(r"[a-z]+", frase)
    return [p for p in palavras if len(p) > 2] + [
        "_".join(par) for par in zip(palavras, palavras[1:])
    ]


@lru_cache(maxsize=1)
def _treino():
    docs = [(rotulo, _termos(frase)) for rotulo, grupo in AMOSTRAS.items() for frase in grupo]
    df = Counter(t for _, doc in docs for t in set(doc))
    idf = {t: 1 + math.log((1 + len(docs)) / (1 + freq)) for t, freq in df.items()}
    return idf, [(rotulo, _vetor(doc, idf)) for rotulo, doc in docs]


def _vetor(doc, idf):
    v = {t: n * idf.get(t, 2.5) for t, n in Counter(doc).items()}
    norma = math.sqrt(sum(x * x for x in v.values())) or 1
    return {t: x / norma for t, x in v.items()}


def sugerir_motivo(relato):
    """Sem persistência e sem rede. A sugestão exige confirmação humana."""
    idf, treino = _treino()
    vetor = _vetor(_termos(relato[:200]), idf)
    notas = {k: 0.0 for k in AMOSTRAS}
    for k, v in treino:
        notas[k] = max(notas[k], sum(vetor.get(t, 0) * x for t, x in v.items()))
    a, b = sorted(notas, key=notas.get, reverse=True)[:2]
    return a if notas[a] >= 0.45 and notas[a] - notas[b] >= 0.13 else None


def _texto(x):
    return isinstance(x, str) and bool(x.strip())


def _valida(q, base):
    """Barreiras estruturais. A revisão factual de conteúdo novo continua necessária."""
    if not isinstance(q, dict) or q.get("revisado") is not True or q.get("conflito") is not False:
        return False
    if not all(
        _texto(q.get(k))
        for k in ("id", "habilidade", "pergunta", "fonte", "explicacao", "pista", "origem")
    ):
        return False
    op = q.get("opcoes")
    if not isinstance(op, list) or not 2 <= len(op) <= 8 or not all(_texto(x) for x in op):
        return False
    if len({x.strip().casefold() for x in op}) != len(op) or q.get("correta") not in op:
        return False
    if "Em branco" in op or not isinstance(q.get("apoios", {}), dict):
        return False
    if not all(k in ACOES and _texto(v) for k, v in q.get("apoios", {}).items()):
        return False
    if q.get("alvo") != base["alvo"] or q.get("versao") != base["versao"]:
        return False
    if q["origem"] not in ("autoral", "adaptada", "oficial"):
        return False
    if q["origem"] in ("oficial", "adaptada"):
        if not all(_texto(q.get(k)) for k in ("prova", "caderno", "numero", "gabarito_definitivo")):
            return False
        if not q["gabarito_definitivo"].startswith("https://") or not q.get("validade"):
            return False
    if q.get("validade") and date.fromisoformat(q["validade"]) < date.today():
        return False
    if base.get("piloto") is True:
        # Selo de integridade contra edição acidental. Não substitui a revisão humana.
        corpo = {k: v for k, v in q.items() if k != "selo"}
        resumo = json.dumps(corpo, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        if sha256(resumo.encode()).hexdigest() != q.get("selo"):
            return False
    if base.get("piloto") is True or "verificacao" in q:
        tipo, a, b = q["verificacao"]
        if type(a) is not int or type(b) is not int or min(a, b) <= 0:
            return False
        exato = {
            "partilha": Fraction(a, b),
            "percentual": Fraction(a * b, 100),
            "custo_unitario": Fraction(a, b),
        }[tipo]
        if exato != Fraction(q["correta"]) or sum(Fraction(x) == exato for x in op) != 1:
            return False
    return True


def consultar(caminho=None):
    """Lê novamente a base selecionada. Devolve itens aptos e total em quarentena."""
    caminho = caminho or PASTA / "base_piloto.json"
    raw = Path(caminho).read_bytes()
    b = json.loads(raw.decode("utf-8-sig"))
    if (
        not isinstance(b, dict)
        or not all(_texto(b.get(k)) for k in ("alvo", "versao", "titulo"))
        or not isinstance(b.get("itens"), list)
    ):
        raise ValueError("Base incompleta.")
    if Path(caminho).name == "base_piloto.json" and b.get("piloto") is not True:
        raise ValueError("A validação matemática do piloto é obrigatória.")
    ids = Counter(q["id"] for q in b["itens"] if isinstance(q, dict) and _texto(q.get("id")))
    aceitos = {}
    for q in b["itens"]:
        try:
            if _valida(q, b) and ids[q["id"]] == 1:
                aceitos[q["id"]] = q
        except (ValueError, TypeError, KeyError, ZeroDivisionError, OverflowError):
            continue
    # Uma expiração pode tirar um item da base sem alterar nenhum byte do arquivo.
    identidade = sha256(raw + json.dumps(list(aceitos)).encode()).hexdigest()
    return {
        "titulo": b["titulo"],
        "alvo": b["alvo"],
        "versao": b["versao"],
        "hash": identidade,
        "itens": aceitos,
        "bloqueados": len(b["itens"]) - len(aceitos),
    }


def conferir(base, identificador, resposta, caminho=None):
    """Nota objetiva decidida no servidor. Nunca aceitar gabarito de modelo ou cliente."""
    atual = consultar(caminho)
    if atual["hash"] != base["hash"] or identificador not in atual["itens"]:
        return "bloqueada"
    q = atual["itens"][identificador]
    if resposta is None:
        return "pendente"
    if resposta == "":
        return "branco"
    if resposta not in q["opcoes"]:
        raise ValueError("Alternativa ausente da questão.")
    return "acerto" if resposta == q["correta"] else "erro"


def inicio(evidencia):
    return {
        "nenhuma": "Comece com uma questão curta, sem consultar o exemplo.",
        "nota": "Preserve a nota global e faça uma sondagem por habilidade.",
        "itens": "Confirme a lacuna prioritária em uma questão diferente.",
    }[evidencia]


def priorizar(temas, *, cobertura=False):
    """Recebe temas do mesmo alvo. Pontos estimados já incluem o peso da prova."""
    temas = [x for x in temas if x.get("elegivel") is True]
    if not temas:
        return None
    for chave in (
        "risco_minimo",
        "pre_requisito",
        *(["sem_medida"] if cobertura else []),
        "vencida",
        "erro_certeza",
        "recorrente",
    ):
        grupo = [x for x in temas if x.get(chave) is True]
        if grupo:
            temas = grupo
            break
    # Com dados insuficientes, preserve a ordem do plano, sem fabricar uma razão.
    if all(
        isinstance(x.get("ganho"), (int, float))
        and math.isfinite(x["ganho"])
        and isinstance(x.get("minutos"), (float, int))
        and 0 < x["minutos"] < math.inf
        for x in temas
    ):
        return max(temas, key=lambda x: x["ganho"] / x["minutos"])["id"]
    return temas[0]["id"]


def decidir(
    modo,
    *,
    resultado=None,
    validado=False,
    confianca=None,
    motivo=None,
    encerramento=None,
    relato_finalizado=False,
    com_ajuda=False,
    sondado=False,
    falhas=0,
    dias=None,
    intervalo_anterior=None,
    acerto_tardio=False,
    minutos=None,
    evidencia="nenhuma",
):
    """Modo e encerramento devem ser controlados pelo aplicativo, nunca por texto livre."""
    regra = MODOS[modo]
    if modo == "real":
        if encerramento != "prova":
            return {"acao": "prova_sem_ajuda"}
        if relato_finalizado is not True:
            return {"acao": "relato_opcional"}
    elif regra != "imediata" and encerramento != regra:
        if modo == "diagnostico" and encerramento == "bloco":
            return {"acao": "somente_totais"}
        return {"acao": "proxima_sem_correcao"}
    if minutos is not None and minutos <= 0:
        return {"acao": "retomar_depois"}
    if resultado is None:
        return {"acao": "iniciar", "orientacao": inicio(evidencia)}
    if validado is not True or resultado not in {"acerto", "erro", "branco", "pendente"}:
        return {
            "acao": "bloquear",
            "orientacao": "Falta uma fonte válida. Substitua o item sem pontuar.",
        }
    if resultado == "pendente":
        return {"acao": "aguardar"}
    if motivo not in MOTIVOS and motivo is not None:
        raise ValueError("Motivo não reconhecido.")
    if confianca not in (None, "certeza", "duvida", "chute"):
        raise ValueError("Confiança inválida.")
    if (
        resultado in ("erro", "branco")
        and not motivo
        and not sondado
        and modo in ("aula", "guiado")
        and falhas < 2
    ):
        return {"acao": "sondar", "orientacao": ACOES["sondar"]}
    urgente = resultado == "erro" and confianca == "certeza"
    fragil = bool(com_ajuda or motivo or confianca in ("duvida", "chute"))
    retestar = resultado != "acerto" or fragil
    acao = motivo or (confianca if confianca in ("duvida", "chute") else None)
    if acao is None:
        acao = "transferencia" if resultado == "acerto" else "base"
    if falhas >= 2 and resultado != "acerto":
        acao = "base" if acao != "base" else "leitura"
    curto, medio, longo = REGRAS["revisao_dias"]
    intervalo = curto if resultado != "acerto" else medio if fragil else longo
    if acerto_tardio and not retestar and intervalo_anterior and intervalo_anterior > 0:
        intervalo = max(longo, 2 * intervalo_anterior)
    if dias is not None:
        intervalo = min(intervalo, max(0, dias - 1))
    pratica = 2 if acao in ("base", "duvida", "confusao", "chute") else 1
    if minutos is not None and minutos < 4:
        pratica = 1
    return {
        "acao": acao,
        "orientacao": ACOES[acao],
        "reteste": retestar,
        "urgente": urgente,
        "revisar_em_dias": intervalo,
        "exercicios": pratica,
    }


def fila(registros):
    """Uma entrada por ID. Última marcação antes do fechamento prevalece."""
    finais = {r["id"]: r for r in registros}
    validos = [r for r in finais.values() if r["resultado"] in ("acerto", "erro", "branco")]
    cont = Counter(r["resultado"] for r in validos)
    revisar = [
        r
        for r in validos
        if r["resultado"] != "acerto"
        or r.get("ajuda")
        or r.get("motivo")
        or r.get("confianca") in ("duvida", "chute")
    ]
    revisar.sort(key=lambda r: not (r["resultado"] == "erro" and r.get("confianca") == "certeza"))
    return {
        "total": len(validos),
        "acertos": cont["acerto"],
        "erros": cont["erro"],
        "brancos": cont["branco"],
        "reteste": [r["id"] for r in revisar],
    }


class _SemRedirecionamento(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _consultar_ia(chave, pedido):
    req = Request(
        "https://openrouter.ai/api/v1/responses",
        data=json.dumps(pedido).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + chave},
        method="POST",
    )
    with build_opener(_SemRedirecionamento()).open(req, timeout=8) as resposta:
        dados = json.loads(resposta.read(98304))
    return next(
        c["text"]
        for m in reversed(dados["output"])
        if m.get("type") == "message"
        for c in m["content"]
        if c.get("type") == "output_text"
    )


def selecionar_apoio(modo, decisao, *, chave="", autorizado=False, transporte=None):
    """Consulta opcional. Só códigos fechados saem da sessão. Resposta livre é descartada."""
    local = decisao.get("acao")
    if (
        modo not in ("aula", "guiado")
        or local not in ACOES
        or local == "sondar"
        or "reteste" not in decisao
        or not chave
        or autorizado is not True
    ):
        return local, False
    candidatas = {
        "leitura": ["leitura", "confusao"],
        "calculo": ["calculo", "base"],
        "base": ["base", "leitura"],
        "confusao": ["confusao", "base"],
        "tempo": ["tempo", "calculo"],
        "esquecimento": ["esquecimento", "base"],
        "duvida": ["duvida", "confusao"],
        "chute": ["chute", "base"],
        "transferencia": ["transferencia", "esquecimento"],
    }[local]
    resumo = {
        "primeira_estrategia": local,
        "prioridade": bool(decisao.get("urgente")),
        "precisa_reteste": bool(decisao["reteste"]),
        "opcoes": {k: ACOES[k] for k in candidatas},
    }
    pedido = {
        "model": "openrouter/free",
        "input": INSTRUCOES + "\nSelecione uma estratégia para uma segunda explicação. "
        "Retorne apenas uma chave literal de opcoes. Não escreva uma solução.\n"
        + json.dumps(resumo, ensure_ascii=False),
    }
    try:
        saida = (transporte or _consultar_ia)(chave, pedido).strip()
    except (
        HTTPException,
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        StopIteration,
        IndexError,
        RecursionError,
    ):
        return local, False
    if saida in candidatas:
        return saida, True
    return local, False


# O roteiro contém apenas referências à base e datas. Nunca importa notas ou respostas.
def roteiro_vazio(base):
    return {"formato": "tutor-revisao-1", "base": base["hash"], "vistos": [], "pendencias": {}}


def ler_roteiro(base, dados):
    if not isinstance(dados, bytes) or len(dados) > 16384:
        raise ValueError("Arquivo de revisão inválido.")
    try:
        r = json.loads(dados.decode("utf-8"))
    except (ValueError, RecursionError) as erro:
        raise ValueError("Arquivo de revisão inválido.") from erro
    modelo = roteiro_vazio(base)
    if (
        not isinstance(r, dict)
        or set(r) != set(modelo)
        or r["formato"] != modelo["formato"]
        or r["base"] != base["hash"]
    ):
        raise ValueError("Arquivo incompatível com esta versão da base.")
    vistos, pendentes = r["vistos"], r["pendencias"]
    if (
        not isinstance(vistos, list)
        or any(not isinstance(i, str) or i not in base["itens"] for i in vistos)
        or len(set(vistos)) != len(vistos)
        or not isinstance(pendentes, dict)
        or not set(pendentes).issubset(vistos)
    ):
        raise ValueError("Itens de revisão inválidos.")
    for item in pendentes.values():
        if (
            not isinstance(item, dict)
            or set(item) != {"quando", "prioridade"}
            or type(item["quando"]) is not int
            or not 0 <= item["quando"] < 4102444800
            or type(item["prioridade"]) is not bool
        ):
            raise ValueError("Agendamento inválido.")
    return r


def concluir_rodada(base, roteiro, rodada, agora, dias=None):
    """Produz um novo roteiro. Nenhum estado do aluno é guardado no módulo."""
    if rodada["hash"] != base["hash"] or roteiro["base"] != base["hash"]:
        raise ValueError("Bases diferentes.")
    itens = base["itens"]
    modo = rodada["modo"]
    pendencias = roteiro["pendencias"].copy()
    vistos = list(dict.fromkeys(roteiro["vistos"] + list(rodada["resp"])))
    for i, reg in rodada["resp"].items():
        d = decidir(
            modo,
            validado=True,
            resultado=reg["resultado"],
            confianca=reg.get("confianca"),
            motivo=reg.get("motivo"),
            encerramento=MODOS[modo],
            relato_finalizado=True,
            sondado=True,
            com_ajuda=reg.get("ajuda", False),
            dias=dias,
        )
        if d["reteste"]:
            # Se falhou no reteste, a próxima tentativa parte dessa nova evidência.
            origem = rodada.get("origens", {}).get(i)
            anterior = pendencias.pop(origem, None) or pendencias.get(i)
            quando = int(agora) + 86400 * d["revisar_em_dias"]
            if anterior and anterior["quando"] > agora:
                quando = min(quando, anterior["quando"])
            pendencias[i] = {"quando": quando, "prioridade": d["urgente"]}
        elif modo == "reteste" and i not in roteiro["vistos"]:
            # Acerto antecipado mantém a verificação tardia em aberto.
            for j, prev in list(pendencias.items()):
                if prev["quando"] <= agora and itens[j]["habilidade"] == itens[i]["habilidade"]:
                    del pendencias[j]
    return dict(roteiro, vistos=vistos, pendencias=pendencias)


def planejar_reteste(base, roteiro, agora):
    """Relaciona questões inéditas às origens, uma por habilidade, priorizando as vencidas."""
    if roteiro["base"] != base["hash"]:
        raise ValueError("O roteiro pertence a outra base.")
    itens = base["itens"]
    pendencias = roteiro["pendencias"]

    def prioridade(i):
        p = pendencias[i]
        return (p["quando"] > agora, not p["prioridade"], p["quando"])

    planos = {}
    temas = set()
    for i in sorted(pendencias, key=prioridade):
        tema = itens[i]["habilidade"]
        if tema in temas:
            continue
        temas.add(tema)
        novo = next(
            (j for j, q in itens.items() if j not in roteiro["vistos"] and q["habilidade"] == tema),
            None,
        )
        if novo:
            planos[novo] = i
    return planos
