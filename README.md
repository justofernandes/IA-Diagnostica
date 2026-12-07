
# Agente de diagnóstico de computadores

**Disciplina:** Introdução à Inteligência Artificial (IMD3001)  
**Semestre:** 2026.2  
**Professor:** André Fonseca

## Integrantes do grupo

- João Vitor G. Alberello (20250028983)
- Justo Fernandes de Oliveira Neto (20240028498)
- Kauã das Chagas Rodrigues (20240018544)
- Kauã Vinícius Ramos Campos (20250029793)

## Descrição do projeto

Projeto da disciplina de Introdução à Inteligência Artificial (IMD3001). O agente investiga falhas de hardware e rede em computadores por meio de uma entrevista. Ele faz uma pergunta por vez, atualiza as probabilidades das falhas candidatas e usa as respostas para decidir o que perguntar em seguida.

O projeto usa Python, `BernoulliNB` do scikit-learn para treinar o modelo e Streamlit para a entrevista. O motor de diagnóstico é compartilhado pela interface e pelos scripts de avaliação. O repositório contém o motor, a base de dados, o aplicativo, os scripts de avaliação e a documentação. O [relatório](docs/relatorio.md) descreve o escopo, os métodos, os resultados e as limitações.

## Como a entrevista funciona

1. O motor começa com as probabilidades iniciais das falhas que o modelo conhece.
2. Entre as perguntas disponíveis, escolhe a de maior ganho de informação esperado, ou seja, a que tende a reduzir mais a incerteza sobre a falha.
3. O usuário responde **Sim**, **Não** ou **Não sei**. As duas primeiras respostas indicam presença ou ausência do sintoma. A terceira fica registrada no histórico e o sintoma é omitido do cálculo.
4. O motor apresenta a hipótese líder quando ela atinge o limiar de confiança e abre a margem mínima sobre a segunda hipótese. Se atingir o limite de perguntas antes disso, mostra até três hipóteses, em ordem de probabilidade. O limiar (τ), a margem (Δ) e o limite de perguntas (n_max) são configuráveis na interface. Os valores padrão são τ = 0,5, Δ = 0,1 e n_max = 20, escolhidos por validação cruzada (ver o [relatório de entrevistas](docs/avaliacao_entrevistas.md)).

### Interface

O aplicativo tem três telas:

1. **Boas-vindas.** Explica em três passos como a entrevista funciona e quais problemas o agente sabe investigar.
2. **Entrevista.** Mostra uma pergunta por vez, com as respostas **Sim**, **Não** e **Não sei**, uma barra de progresso, as três hipóteses mais prováveis e as respostas já dadas.
3. **Resultado.** Destaca a **possível causa** com o percentual de confiança e uma explicação em linguagem simples, mostra as respostas que sustentam a hipótese e as outras possibilidades. Abaixo, o **caminho percorrido** aparece como um grafo horizontal: cada caixa é uma pergunta com a sua resposta, e a borda amarela marca a resposta que mudou a hipótese líder. Se a entrevista terminar sem uma hipótese clara, o resultado avisa e mostra as hipóteses mais prováveis.

O agente aponta a causa provável e não o reparo, então a tela de resultado explica o que é a falha, sem instruções de conserto. Os ajustes de τ, Δ, do limite de perguntas e da **estratégia de perguntas** ficam no menu lateral. Os textos estão em `app/conteudo.py`, o tema (paleta turquesa, azul-petróleo, azul-ardósia e âmbar) em `app/tema.py` e `.streamlit/config.toml`, e o grafo em `app/grafo.py`.

### Estratégias de pergunta (troca de algoritmo)

No menu lateral, **Estratégia de perguntas** troca o algoritmo que escolhe a próxima pergunta. As duas últimas são linhas de base para mostrar quanto o agente ganha ao usar as respostas anteriores.

| Estratégia                       | Como escolhe a pergunta                                                   |
| -------------------------------- | ------------------------------------------------------------------------- |
| **Ganho de informação** (agente) | A de maior ganho de informação esperado, dadas as respostas já recebidas. |
| **Aleatória**                    | Sorteia entre as perguntas que ainda não foram feitas.                    |
| **Ordem fixa**                   | Segue sempre a mesma ordem do questionário, como um formulário comum.     |

O modelo, as regras de parada e os parâmetros (τ, Δ, n_max) são os mesmos nas três. A comparação medida está em [comparacao_estrategias.md](docs/comparacao_estrategias.md).

### Painel de trajetória

Em cada rodada, o motor registra a pergunta escolhida, os ganhos de informação esperados das perguntas candidatas, a resposta e as probabilidades das falhas antes e depois da resposta. Ao encerrar a entrevista, também registra o motivo da parada.

O painel **Detalhes técnicos da entrevista**, na tela de resultado, lê esse histórico da sessão no Streamlit. Ele mostra quais perguntas teriam ajudado a reduzir a incerteza, como cada resposta mudou as hipóteses e qual regra encerrou o atendimento. Os scripts de avaliação também usam esse histórico para contar perguntas e analisar as decisões do agente em simulações.

## Dados e treinamento

O [FACTO Dataset](https://github.com/malu-maia/FACTO) é a fonte dos relatos sobre falhas em PCs. O projeto usa as oito falhas de hardware e rede do FACTO e 27 sintomas binários. O arquivo completo (`data/raw/FACTO.csv`) fica só no computador de cada pessoa e não é versionado.

- `data/raw/` reúne a amostra piloto, as anotações manuais e a procedência dos casos.
- `data/processed/` reúne as bases em CSV, com uma linha por caso, a coluna `falha` e uma coluna por sintoma. A **base ampla** (`base_ampla_treino.csv`, 841 casos) é a usada no treino e nas avaliações. O `dataset.csv` guarda os 140 casos anotados à mão.

O [dicionário de dados](docs/dicionario_dados.md) define o formato e o tratamento de sintomas desconhecidos. O [CSV de exemplo](data/processed/dataset_exemplo.csv) serve para testar a leitura e demonstrar o formato.

## Gráficos e avaliação

Os [comandos de execução](#executar) geram os gráficos da base e da avaliação das entrevistas. O painel do Streamlit mostra o histórico da sessão em andamento, e o simulador usa o mesmo motor para avaliar casos rotulados.

| Análise                        | Dados usados                                                                 | Saídas                                                                                                                                                                          |
| ------------------------------ | ---------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Análise da base**            | CSV de casos e sintomas                                                      | Barras de casos por falha, frequência de sintomas por classe, percentual de desconhecidos, gráfico de especificidade (`log₂`) e mapa de calor dos sintomas que aparecem juntos. |
| **Avaliação do classificador** | Casos rotulados de teste, com os sintomas usados pelo modelo                 | Matriz de confusão, precisão, revocação e F1 por falha. Comparação com um `DummyClassifier` que prevê a classe mais frequente do treino.                                        |
| **Avaliação da entrevista**    | Simulações com falha conhecida, incluindo cenários com respostas **Não sei** | Acurácia, taxa de acerto no top 3, média de perguntas e curva de acurácia × média de perguntas para diferentes limiares.                                                        |
| **Trajetória da sessão**       | Histórico de perguntas, respostas e hipóteses                                | Evolução das probabilidades, ganho de informação esperado e motivo da parada.                                                                                                   |

Na frequência e na especificidade, as proporções são calculadas entre os casos com resposta conhecida para o sintoma. A figura ou tabela de apoio informa quantos casos puderam ser avaliados. Para escolher parâmetros do modelo e da entrevista, a equipe usa treino e validação e reserva o conjunto de teste para a medição final.

Na apresentação, o grupo pode demonstrar uma entrevista e abrir o painel para explicar as decisões do agente. A matriz de confusão e a curva de acurácia × número de perguntas dão suporte à discussão de resultados e limitações.

## Resultados em resumo

Medidos em 101 relatos reais anotados à mão, que não aparecem no treino (detalhes no [relatório](docs/relatorio.md)):

| Medida                                      |                                                Resultado |
| ------------------------------------------- | -------------------------------------------------------: |
| Baseline (sempre a falha mais frequente)    |                                                     8,9% |
| Classificador com os 27 sintomas conhecidos |                          60,4% de acerto, 79,2% no top 3 |
| Entrevista com os parâmetros padrão         | 55,4% de acerto, 78,2% no top 3, 14,2 perguntas em média |

Com 101 casos, o intervalo de confiança do classificador vai de 50,6% a 69,4%.

Os três números têm definições diferentes. **60,4%** é o classificador com a ficha completa (todos os 27 sintomas de uma vez). **55,4%** é o agente fazendo a entrevista, perguntando só o necessário (cerca de 14 perguntas). O modo entrevista de [avaliacao_resultados.md](docs/avaliacao_resultados.md) (53,5%) trata o sintoma não citado como "não sei", o cenário mais difícil.

**O agente contra as linhas de base** (mesmo modelo e mesmos 101 casos, detalhes em [comparacao_estrategias.md](docs/comparacao_estrategias.md)):

| Estratégia          | Acerto com 10 perguntas | Acerto com os parâmetros padrão | Perguntas por entrevista |
| ------------------- | ----------------------: | ------------------------------: | -----------------------: |
| Ganho de informação |                   37,6% |                           55,4% |                     14,1 |
| Aleatória           |                   27,5% |                           45,1% |                     17,2 |
| Ordem fixa          |                   18,8% |                           46,5% |                     18,8 |

Escolher bem as perguntas rende cerca de 10 pontos a mais com menos perguntas. Com 3 a 5 perguntas as estratégias ainda ficam próximas, dentro do ruído de 101 casos.

## Estrutura do repositório

| Pasta                           | Responsabilidade                                                                                                                                                                  |
| ------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `data/raw/` e `data/processed/` | Dados de origem e tabelas preparadas.                                                                                                                                             |
| `src/`                          | Leitura do CSV, treinamento e motor da entrevista.                                                                                                                                |
| `app/`                          | Interface Streamlit: telas (`app.py`), textos (`conteudo.py`), tema (`tema.py`), blocos de HTML (`componentes.py`), grafo do caminho (`grafo.py`) e painel técnico (`painel.py`). |
| `scripts/`                      | Montagem da base, gráficos, avaliação do classificador, simulação de entrevistas, comparação de estratégias e medição do detector de sintomas.                                    |
| `docs/`                         | Relatório, dicionário, avaliações, figuras e [prints da aplicação](docs/prints/).                                                                                                 |
| `models/`                       | Artefatos gerados pelo treinamento.                                                                                                                                               |
| `tests/`                        | Testes automatizados.                                                                                                                                                             |

## Guia de instalação e execução

### 1. Instalação das dependências

Instale o Python 3.11 ou 3.12. Abra o PowerShell na pasta do projeto e execute os comandos abaixo para criar o ambiente e instalar as dependências.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Se você instalou o Python 3.11, troque `-3.12` por `-3.11`.

No Linux ou macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

### 2. Como executar

Rode os comandos na pasta raiz do projeto.

| Tarefa                                                                                              | Comando                                                                           |
| --------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| Treinar o modelo com a base do projeto                                                              | `.\.venv\Scripts\python.exe -m src.modelo`                                        |
| Treinar o modelo com o CSV de exemplo                                                               | `.\.venv\Scripts\python.exe -m src.modelo data/processed/dataset_exemplo.csv`     |
| Montar a base ampla a partir do FACTO completo (`data/raw/FACTO.csv`)                               | `.\.venv\Scripts\python.exe scripts/montar_base.py`                               |
| Resumir a base do projeto                                                                           | `.\.venv\Scripts\python.exe scripts/analisar_dados.py`                            |
| Resumir outro CSV                                                                                   | `.\.venv\Scripts\python.exe scripts/analisar_dados.py caminho/para/casos.csv`     |
| Avaliar o classificador com os casos reais anotados (gera `docs/avaliacao_resultados.md`)           | `.\.venv\Scripts\python.exe -m scripts.avaliar_base_ampla`                        |
| Medir o detector de sintomas contra a anotação manual (precisa do `data/raw/FACTO.csv`)             | `.\.venv\Scripts\python.exe -m scripts.medir_detector`                            |
| Gerar os cinco gráficos da base                                                                     | `.\.venv\Scripts\python.exe scripts/gerar_graficos.py data/processed/dataset.csv` |
| Simular entrevistas com a base ampla e gerar o relatório (leva cerca de 3 minutos)                  | `.\.venv\Scripts\python.exe scripts/simular_entrevistas.py`                       |
| Simular entrevistas e mostrar o resumo no terminal                                                  | `.\.venv\Scripts\python.exe scripts/simular_entrevistas.py --sem-relatorio`       |
| Comparar as estratégias de pergunta (leva cerca de 1 minuto; gera `docs/comparacao_estrategias.md`) | `.\.venv\Scripts\python.exe scripts/comparar_estrategias.py`                      |
| Gerar os casos para a demonstração ao vivo (`docs/casos_demo.md`)                                   | `.\.venv\Scripts\python.exe scripts/casos_demo.py`                                |
| Rodar os testes                                                                                     | `.\.venv\Scripts\python.exe -m pytest`                                            |

Se você criou o ambiente Windows como `.venv312`, substitua `.venv` por `.venv312` nos comandos. No Linux ou macOS, use `.venv/bin/python`.

Por padrão, o treino usa `data/processed/base_ampla_treino.csv`, que inclui os 101 relatos do teste. Assim o aplicativo aprende com todos os dados, e os números de avaliação vêm de modelos treinados sem esses relatos (`scripts/avaliar_base_ampla.py`). Para usar outro CSV com sintomas preenchidos em 0 ou 1, passe o caminho depois de `-m src.modelo`. Cada treino atualiza `models/modelo_diagnostico.joblib`, que o Streamlit carrega para a entrevista.

Para abrir a entrevista, treine o modelo uma vez com o comando da tabela. Com o ambiente virtual ativo, rode `streamlit run app/app.py`. No Windows, também é possível iniciar sem ativar o ambiente com `.\.venv\Scripts\python.exe -m streamlit run app/app.py`.

### Onde encontrar os gráficos

Se o Streamlit já estiver aberto, use outro terminal na raiz do projeto para rodar os scripts.

- `gerar_graficos.py` grava cinco figuras em [`docs/figuras/`](docs/figuras/). Elas mostram casos por falha, frequência, respostas desconhecidas, especificidade e coocorrência de sintomas.
- `avaliar_base_ampla.py` grava o [relatório da avaliação com casos reais](docs/avaliacao_resultados.md) e a [matriz de confusão](docs/figuras/matriz_confusao_real.png). O teste usa só relatos reais anotados à mão, que não aparecem no treino. Essa é a medição principal do classificador. A avaliação com 10 casos em `docs/resultados/avaliacao_classificador.txt` fica como registro da divisão 40/10.
- `medir_detector.py` grava a [precisão e a revocação do detector de sintomas](docs/resultados/precisao_detector.csv), com a [leitura dos resultados](docs/precisao_detector.md).
- `simular_entrevistas.py` usa a base ampla e o mesmo teste de casos reais da avaliação do classificador. Grava o [relatório da avaliação](docs/avaliacao_entrevistas.md) e o [gráfico de acurácia por média de perguntas](docs/figuras/curva_entrevistas.png). A opção `--sem-relatorio` mostra as métricas no terminal e preserva os arquivos que já foram gerados.

## Resultados e demonstração

Para abrir o aplicativo: treine o modelo uma vez (`python -m src.modelo`) e rode `streamlit run app/app.py`. O endereço padrão é http://localhost:8501. O roteiro da apresentação, com casos prontos, está em [roteiro_apresentacao.md](docs/roteiro_apresentacao.md).

| Boas-vindas                                           | Entrevista                                          |
| ----------------------------------------------------- | --------------------------------------------------- |
| ![Tela de boas-vindas](docs/prints/1_boas_vindas.png) | ![Tela da entrevista](docs/prints/2_entrevista.png) |

| Resultado e caminho percorrido                    | Ajustes e estratégia de perguntas                                                   |
| ------------------------------------------------- | ----------------------------------------------------------------------------------- |
| ![Tela de resultado](docs/prints/3_resultado.png) | ![Menu lateral com a estratégia de perguntas](docs/prints/4_ajustes_estrategia.png) |

Os gráficos da avaliação estão em [`docs/figuras/`](docs/figuras/), por exemplo a [matriz de confusão](docs/figuras/matriz_confusao_real.png) e a [curva de acurácia por perguntas](docs/figuras/curva_entrevistas.png).

## Referências

- RUSSELL, Stuart; NORVIG, Peter. _Artificial Intelligence: A Modern Approach_. 4. ed. https://aima.cs.berkeley.edu/
- UC Berkeley. _CS188: Introduction to Artificial Intelligence_. https://inst.eecs.berkeley.edu/~cs188/
- FACTO Dataset, fonte dos relatos de falhas em PCs. https://github.com/malu-maia/FACTO
- Documentação do scikit-learn: [`BernoulliNB`](https://scikit-learn.org/stable/modules/generated/sklearn.naive_bayes.BernoulliNB.html).
- Template de projeto da disciplina. https://github.com/oandrefonseca/project_template
