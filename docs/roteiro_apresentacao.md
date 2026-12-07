# Roteiro da apresentação e checklist da demonstração

Este roteiro cobre os itens que a orientação do professor pede na apresentação final e organiza a demonstração ao vivo. Os tempos são proporções: ajuste ao tempo que a turma receber, porque passar do tempo reduz pontos.

## Antes de apresentar (checklist)

Faça isto no computador que será usado, de preferência no dia anterior e de novo uma hora antes.

1. `git pull` e conferir que o repositório está na versão final.
2. Criar o ambiente e instalar as dependências (README, "Guia de instalação e execução").
3. **Treinar o modelo**: `python -m src.modelo`. O arquivo `models/modelo_diagnostico.joblib` não é versionado, e sem ele o aplicativo mostra só um aviso.
4. Rodar os testes: `python -m pytest` (todos devem passar).
5. Abrir o aplicativo: `streamlit run app/app.py`. Fazer uma entrevista completa até a tela de resultado.
6. Abrir `docs/casos_demo.md` e deixar numa aba ao lado. Se o modelo for treinado de novo, regenerar com `python scripts/casos_demo.py`.
7. Deixar abertos e prontos: `docs/figuras/matriz_confusao_real.png`, `docs/figuras/curva_entrevistas.png` e `docs/comparacao_estrategias.md`.
8. Plano B: os prints em `docs/prints/` mostram as telas caso o aplicativo falhe. Não depende de internet.
9. Combinar quem fala em cada bloco e quem opera o aplicativo. A presença e a participação de todos é obrigatória.

## Roteiro por bloco

| # | Bloco | Tempo | O que mostrar | Item pedido pelo professor |
| ---: | --- | ---: | --- | --- |
| 1 | Problema e objetivo | 10% | Diagnóstico de falhas de PC por entrevista. Oito falhas, 27 sintomas, só causa provável (sem reparo). | Objetivos e contextualização |
| 2 | Dados | 10% | FACTO, 841 relatos (333 reais, 508 sintéticos), teste de 101 relatos reais anotados à mão. | Dataset utilizado |
| 3 | Métodos de IA | 20% | Naive Bayes (raciocínio probabilístico), atualização das probabilidades a cada resposta, ganho de informação para escolher a pergunta. | Métodos de IA do agente |
| 4 | PEAS e arquitetura | 10% | Tabela PEAS e propriedades do ambiente. Agente baseado em modelo e em utilidade. Diagrama de `relatorio.md`. | Modelagem PEAS e arquitetura |
| 5 | Demonstração ao vivo | 25% | Veja a próxima seção. | Recomendação: apresentar o agente ao vivo |
| 6 | Resultados e métricas | 10% | Classificador 60,4%, agente 55,4% com cerca de 14 perguntas, baseline 8,9%, comparação de estratégias, matriz de confusão. | Métricas, teste e validação |
| 7 | Limitações e melhorias | 10% | Limitações do projeto e da arquitetura, depois as melhorias de `relatorio.md`. | Limitações, dificuldades e sugestões |
| 8 | Perguntas | folga | Veja "Perguntas difíceis". | |

## Demonstração ao vivo (cerca de 25% do tempo)

Use os casos de `docs/casos_demo.md`. As respostas são as que o agente recebeu na avaliação, então o resultado na tela bate com o relatório.

1. **Entrevista completa (caso 1, 4 perguntas).** Mostre a tela de boas-vindas, responda e aponte as barras de probabilidade mudando a cada resposta. Na tela de resultado, mostre o percentual, o que sustenta a hipótese e o **grafo do caminho**. Abra **Detalhes técnicos da entrevista** e explique o ganho de informação de uma rodada.
2. **O agente contra as linhas de base.** No menu lateral, troque **Estratégia de perguntas** para *Ordem fixa* e refaça o mesmo caso. Compare o número de perguntas feitas. Depois volte para *Ganho de informação*. Feche com a tabela de `comparacao_estrategias.md`: com 10 perguntas, 37,6% contra 27,5% (aleatória) e 18,8% (ordem fixa).
3. **"Não sei".** Em qualquer caso, responda "Não sei" a uma pergunta e mostre que a probabilidade não muda e a pergunta não se repete.
4. **Um erro (caso 3).** Mostre o resultado em vez de refazer as 17 perguntas, ou use o print. A falha real era memória RAM e o agente concluiu placa-mãe. Mostre as outras possibilidades: a falha real aparece entre as três primeiras. Conecte com a confusão `falha_ram` → `falha_placa_mae` da matriz.
5. **Parâmetros.** Mova τ ou o limite de perguntas e mostre o efeito na próxima entrevista (menos certeza exigida, menos perguntas).

Dica: mostrar um erro explicado costuma convencer mais do que só mostrar acertos.

## Perguntas difíceis (respostas curtas, com números do repositório)

- **Por que Naive Bayes e não uma rede bayesiana?** Com 27 sintomas binários e poucas centenas de casos, uma rede exigiria estimar mais probabilidades do que os dados permitem. O Naive Bayes estima uma por sintoma e falha e permite calcular o ganho de informação direto. Está em "Decisões da equipe".
- **55% é pouco?** O baseline é 8,9%, e o classificador com a ficha completa (todos os sintomas) chega a 60,4%. O agente fica a 5 pontos disso perguntando cerca de 14 sintomas em vez de 27. Com 101 casos, o intervalo de confiança é largo (50,6% a 69,4%).
- **Outro modelo acertaria mais?** Em uma verificação rápida no mesmo teste, Random Forest e regressão logística ficaram na faixa de 57% a 63%. O teto vem dos dados, não do modelo: poucos sintomas e relatos que citam em geral um só.
- **Por que o agente é melhor que perguntar tudo em ordem?** Porque escolhe a pergunta que mais reduz a incerteza dadas as respostas anteriores. Com 10 perguntas, acerta 37,6% contra 18,8% da ordem fixa (`comparacao_estrategias.md`).
- **Os casos sintéticos ajudam?** Não está demonstrado. É uma limitação registrada e uma das melhorias propostas (ablação com e sem sintéticos).
- **O teste vaza para o treino?** Não. O código confere o identificador do relato no FACTO, e a base de treino não contém os 101 relatos de teste na avaliação.
- **Treino e teste são medidos igual?** Não: o treino usa sintomas detectados por palavras (precisão 0,83 e revocação 0,80) e o teste usa anotação manual. Está nas limitações.
- **Funciona em português com pessoas reais?** Os relatos do FACTO são em inglês e as perguntas estão em português. Não houve teste com usuários, e isso consta como limitação e melhoria.
