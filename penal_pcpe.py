"""Questões autorais de fixação conferidas para PC-PE Agente, edital de 02/10/2026."""

CP = "https://www.planalto.gov.br/ccivil_03/decreto-lei/del2848compilado.htm"
LEI_15397 = "https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/lei/l15397.htm"
STJ_934 = "https://processo.stj.jus.br/repetitivos/temas_repetitivos/pesquisa.jsp?cod_tema_final=934&cod_tema_inicial=934&novaConsulta=true&tipo_pesquisa=T"

REPOUSO = "Penal · Repouso noturno"
CONSUMACAO = "Penal · Consumação e tentativa"
LEI_TEMPO = "Penal · Lei penal no tempo"


def itens_penal():
    def q(i, habilidade, pergunta, correta, distratores, explicacao, fonte, url):
        opcoes = [correta, *distratores]
        assert len(opcoes) == len(set(opcoes)) == 5
        return dict(id=f"PNX{i:02}", disciplina="Penal", habilidade=habilidade,
                    pergunta=pergunta, opcoes=opcoes, correta=correta,
                    explicacao=explicacao, fonte=fonte, fonte_url=url, origem="autoral")

    return [
        q(1, REPOUSO,
          "Conforme a redação do Código Penal vigente na data do edital de Agente da PC-PE (02/10/2026), de quanto é o aumento da pena para furto simples praticado durante o repouso noturno?",
          "Metade.", ["Um terço.", "Um sexto.", "Dois terços.", "O dobro."],
          "A Lei 15.397/2026 mudou o aumento de um terço para metade. A pegadinha é usar a antiga fração ao resolver uma questão sobre a lei vigente no edital.",
          "CP, art. 155, § 1º, com redação da Lei 15.397/2026; edital, item 21.32.", LEI_15397),
        q(2, CONSUMACAO,
          "Em um caso hipotético, a execução de um crime começou, mas faltou um elemento necessário à consumação por circunstância alheia à vontade do agente. Qual é a classificação geral?",
          "Crime tentado.", ["Crime consumado.", "Desistência voluntária.", "Arrependimento posterior.", "Mero ato preparatório."],
          "Execução iniciada, crime incompleto e interrupção por causa externa: tentativa. Se a pessoa decide parar voluntariamente, a regra é outra.",
          "CP, arts. 14, II, e 15.", CP + "#art14"),
        q(3, LEI_TEMPO,
          "Uma lei nova eleva a pena de um crime. Em relação a um fato já completo antes de sua vigência, qual regra se aplica, em princípio?",
          "A lei nova mais grave não retroage.", ["A lei nova incide sempre se não houve denúncia.", "A lei nova incide se o processo ainda não terminou.", "O juiz pode escolher a lei mais grave.", "O fato se torna automaticamente atípico."],
          "Uma lei pior para o acusado não pode voltar no tempo para piorar a situação de um fato anterior. O que pode retroagir é a lei penal mais benéfica.",
          "Constituição Federal, art. 5º, XL; CP, art. 2º, parágrafo único.",
          "https://www.planalto.gov.br/ccivil_03/constituicao/constituicao.htm#art5"),
        q(4, REPOUSO,
          "Em uma hipótese de furto simples submetida à redação de 2026, a pena imediatamente antes da incidência exclusiva da majorante do repouso noturno é de 2 anos. Após aplicar a fração legal, qual é o resultado?",
          "3 anos.", ["2 anos e 4 meses.", "2 anos e 8 meses.", "4 anos.", "2 anos."],
          "Metade de 2 anos é 1 ano. Como é um aumento, some: 2 + 1 = 3. Somar um terço usaria a redação anterior.",
          "CP, art. 155, § 1º, com redação da Lei 15.397/2026.", LEI_15397),
        q(5, CONSUMACAO,
          "Para o art. 14, I, do Código Penal, quando se diz que um crime está consumado?",
          "Quando estão reunidos todos os elementos de sua definição legal.",
          ["Quando o agente decide praticá-lo.", "Assim que começam os atos de execução, em qualquer crime.", "Apenas quando há sentença condenatória.", "Somente quando a vítima comunica o fato."],
          "Consumou quando se completou tudo o que a lei exige para aquele crime. Começar a execução, sozinho, não significa consumar.",
          "CP, art. 14, I.", CP + "#art14"),
        q(6, CONSUMACAO,
          "Em um caso de furto, ficou provada a posse de fato do bem subtraído pelo agente, por breve momento, com recuperação logo depois. Segundo o Tema 934 do STJ, o que caracteriza o furto?",
          "Consumado, pois houve posse de fato, sem necessidade de posse tranquila.",
          ["Tentado, pois a posse durou pouco.", "Tentado, pois o bem foi recuperado.", "Consumado só se o bem não for recuperado.", "Consumado apenas se o agente sair do local."],
          "O ponto decisivo é se já houve posse de fato. A recuperação logo depois não apaga a consumação. A pegadinha é exigir posse longa ou tranquila.",
          "STJ, Tema Repetitivo 934.", STJ_934),
        q(7, CONSUMACAO,
          "Conforme a regra geral do Código Penal, de quanto é a redução da pena na tentativa, salvo disposição em contrário?",
          "De um a dois terços.", ["Sempre de metade.", "Sempre de um sexto.", "De um sexto a um terço.", "Não existe redução."],
          "O art. 14, parágrafo único, usa a pena correspondente ao crime consumado e prevê redução de um a dois terços. Não confunda com o aumento do repouso noturno.",
          "CP, art. 14, parágrafo único.", CP + "#art14"),
        q(8, LEI_TEMPO,
          "Uma lei deixa de considerar crime uma conduta. A pessoa já tinha condenação definitiva só por aquele fato. Pelo Código Penal, qual é o efeito sobre a execução da pena e os efeitos penais dessa sentença?",
          "Cessam a execução e os efeitos penais.",
          ["A execução continua por haver sentença definitiva.", "Somente a multa é afastada.", "Todos os efeitos civis também são automaticamente apagados.", "A lei nova não alcança quem já cumpriu parte da pena."],
          "Se a conduta deixou de ser crime, a lei nova alcança o caso anterior: cessa a execução da pena e cessam os efeitos penais. A pergunta não trata de apagar efeitos civis.",
          "CP, art. 2º, caput.", CP + "#art2"),
        q(9, REPOUSO,
          "Uma questão pede a redação vigente em 2 de outubro de 2026 para o furto simples durante o repouso noturno. Um resumo anterior à Lei 15.397/2026 diz que a pena aumenta um terço. Como responder à questão?",
          "Aplicar o aumento de metade previsto na redação de 2026.",
          ["Usar um terço, porque é a fração dos materiais antigos.", "Aplicar as duas frações sucessivamente.", "Escolher livremente a fração de aumento.", "Não aplicar aumento, porque a mudança revogou o parágrafo."],
          "O enunciado fixa a data do texto legal. Para essa data, a regra é metade. Uma anotação antiga precisa ser atualizada antes do treino.",
          "CP, art. 155, § 1º, com redação da Lei 15.397/2026.", LEI_15397),
    ]
