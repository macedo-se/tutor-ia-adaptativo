# Tutor IA Adaptativo

Sistema inteligente de aprendizagem adaptativa e preparação para concursos públicos.

[Abrir o aplicativo](https://tutor-ia-adaptativo-4zwqdvwnt3app2sxaqxxfcn.streamlit.app/)

**Preparação PC-PE · Agente:** selecione o pacote PC-PE no aplicativo. São 68 questões autorais, incluindo um simulado exclusivamente objetivo de 60 questões (20 de Direito e 40 de Conhecimentos Específicos) e oito itens de reserva. O banco cobre os grupos de matérias, não todos os subtópicos do edital. Confira os [documentos oficiais e a trilha inicial](docs/PCPE-TRILHA-INICIAL.md). O aplicativo não calcula chance de aprovação.

**Treino por assunto (PC-PE · Agente):** no campo inicial, digite por exemplo *Quero 5 exercícios de fixação de contabilidade sobre balanço patrimonial*. O banco local funciona sem conta ou chave e não mexe no simulado, na nota anterior nem no roteiro de revisão. A correção traz explicações, confiança/motivo e relatório TXT. São itens autorais, não previsão da prova.

**PC-PE · Biblioteca e revisão:** a biblioteca documenta o edital e retificações, pares de prova/gabarito, a distribuição histórica de 2024 e sete fichas de lacunas. O conjunto comparável é uma prova (53 válidas); PC-RO 2022 e PC-PE 2016 servem a prática complementar, não ao denominador nem à lei de hoje. Depois de responder, o app prioriza erros certos, erros, brancos e acertos inseguros e monta uma revisão por tema em áudio do navegador, com roteiro para podcast. Explicações e gabaritos vêm de itens conferidos, não de um gerador. Há links de videoaula apenas para os temas com vídeo catalogado; fichas para responder no papel podem ser baixadas. A seleção de revisão não é uma previsão de resultado.

**Domingos:** modo independente de 60 questões em 6 blocos; sem gabarito até o fim; 6 variações numéricas/transferência por edição, rotação de itens e uma redação opcional histórica ou autoral, com a mesma janela de 4h e folha A4 de 30 linhas. A maior parte do banco é reutilizada. A foto manuscrita pode ser levada para o IA-ESTUDOS; a nota calculada usando uma correção informada é estimativa, não correção automática. O relógio e as rodadas ficam na sessão temporária; guarde os relatórios. Recarregar ou fechar a sessão pode apagar o andamento.

**IA opcional neste novo campo:** se quiser usar o modelo para identificar o tema, informe sua própria chave do OpenRouter no campo de senha e marque a autorização. A solicitação vai para `openrouter/free` (sujeito a cotas), enviando o pedido e o catálogo público de temas, não suas respostas. Não informe dados pessoais. A chave não entra no repositório, relatório ou roteiro. O modelo não escreve questões nem gabaritos; só escolhe um tema existente. Sem chave, sem autorização ou se o provedor falhar, o banco local continua disponível. O Curador Copilot ainda é ferramenta de manutenção no GitHub, não parte da sessão de estudo.

**Revisão:** transfira o [relatório para um tutor privado](docs/RELATORIO-PARA-TUTOR.md) quando quiser uma explicação mais profunda. O [curador do repositório](.github/agents/curador-concursos.agent.md) ajuda a propor atualizações no código e conteúdo; não recebe resultados de alunos.

**Matemática básica:** o piloto original continua disponível com 18 questões autorais de partilha, porcentagem e preço por unidade.

## Como experimentar o pacote de Matemática básica

Abra **Aula guiada** e tente resolver o problema das peças. Toque na resposta e indique a confiança para avançar, ou use o botão para pular a confiança. Se errar, informe onde travou. Compare a explicação com o desenho e tente outra questão da mesma habilidade.

| Modalidade | Como funciona |
| --- | --- |
| Aula guiada e simulado guiado | Tentativa, explicação e até dois exercícios novos de fixação, conforme o desempenho, o tempo informado e os itens disponíveis. |
| Treino rápido e diagnóstico | Até dez questões. O tutor pode mudar a ordem das próximas questões. A correção fica para o fim. O diagnóstico deste piloto tem uma rodada de um bloco. |
| Simulado real | Amostra de até seis questões em ordem fixa, com revisão antes da entrega. Sem dicas, feedback, confiança ou adaptação durante a prova. A confiança retrospectiva é opcional. Não há cronômetro nem nota de edital. |
| Reteste sem consulta | Uma questão inédita por habilidade selecionada, vinculada à origem. O resultado é separado. Se uma habilidade esgotar a amostra, deixa de ter retestes inéditos. |

Erros, brancos e acertos com dúvida, chute ou dificuldade declarada entram na revisão. O prazo informado pode encurtar os intervalos. Acertar antes da data de revisão mantém a checagem futura. Os intervalos e a quantidade de exercícios são critérios ajustáveis do piloto.

## Privacidade e continuidade

A sessão é temporária e pode se perder ao recarregar a página. O uso dispensa cadastro. Os campos opcionais de identificação não selecionam conteúdo. Evite incluir dados pessoais.

No resumo, abra **Guardar revisões para outro dia** e baixe o roteiro se houver pendências. Em uma nova sessão, use **Retomar um roteiro de revisão**. O JSON contém a versão do formato, a identificação da base, códigos de questões, prazos e prioridades. Guarde esse arquivo em local privado. O tutor verifica a compatibilidade antes de usá-lo e não importa notas. Não há sincronização de contas, banco de histórico nem notificações.

## Implementação

- `00_CEREBRO_UNIVERSAL_ADAPTATIVO.txt` documenta o comportamento pedagógico. A seção `POLITICA_JSON` define modos, intervalos e estratégias lidos pelo código.
- `cerebro_universal.py` avalia itens, escolhe ações, sugere causas a confirmar e organiza revisões. O classificador de texto usa exemplos sintéticos e roda no servidor do próprio aplicativo.
- `base_piloto.json` traz enunciados, referências, opções e verificações aritméticas. A aplicação recalcula as contas e verifica os selos para detectar alterações acidentais. Isso não valida a veracidade de textos arbitrários. Incluir um novo concurso exige preparar e revisar uma base própria.
- `app.py` controla a interface e mantém a separação das sessões.
- `tests/test_nucleo.py` verifica o motor e os fluxos da interface, incluindo o bloqueio de ajuda na prova.

O piloto funciona sem chave de IA externa. Uma integração opcional com OpenRouter só fica disponível com o segredo de servidor `TUTOR_OPENROUTER_KEY` e após ação explícita no modo guiado. O serviço recebe as instruções públicas e sinais de estratégia, sem nome, resposta ou relato livre. Só pode sugerir uma opção de apoio permitida. A pontuação continua sob controle do aplicativo. Os testes simulam o serviço. A cota é compartilhada em sites públicos e o limite por rodada não protege uma cota global.

**Não publique segredos, roteiros pessoais, perfis de alunos ou documentos privados no repositório.**

## Execução e testes locais

Use um ambiente Python com as dependências declaradas no projeto. Execute os comandos na raiz do repositório.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m streamlit run app.py
```
