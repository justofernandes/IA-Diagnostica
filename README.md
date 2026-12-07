# Agente de diagnóstico de computadores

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

O agente aponta a causa provável e não o reparo, então a tela de resultado explica o que é a falha, sem instruções de conserto. Os ajustes de τ, Δ e do limite de perguntas ficam no menu lateral. Os textos estão em `app/conteudo.py`, o tema (paleta turquesa, azul-petróleo, azul-ardósia e âmbar) em `app/tema.py` e `.streamlit/config.toml`, e o grafo em `app/grafo.py`.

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

| Análise | Dados usados | Saídas |
| --- | --- | --- |
| **Análise da base** | CSV de casos e sintomas | Barras de casos por falha, frequência de sintomas por classe, percentual de desconhecidos, gráfico de especificidade (`log₂`) e mapa de calor dos sintomas que aparecem juntos. |
| **Avaliação do classificador** | Casos rotulados de teste, com os sintomas usados pelo modelo | Matriz de confusão, precisão, revocação e F1 por falha. Comparação com um `DummyClassifier` que prevê a classe mais frequente do treino. |
| **Avaliação da entrevista** | Simulações com falha conhecida, incluindo cenários com respostas **Não sei** | Acurácia, taxa de acerto no top 3, média de perguntas e curva de acurácia × média de perguntas para diferentes limiares. |
| **Trajetória da sessão** | Histórico de perguntas, respostas e hipóteses | Evolução das probabilidades, ganho de informação esperado e motivo da parada. |

Na frequência e na especificidade, as proporções são calculadas entre os casos com resposta conhecida para o sintoma. A figura ou tabela de apoio informa quantos casos puderam ser avaliados. Para escolher parâmetros do modelo e da entrevista, a equipe usa treino e validação e reserva o conjunto de teste para a medição final.

Na apresentação, o grupo pode demonstrar uma entrevista e abrir o painel para explicar as decisões do agente. A matriz de confusão e a curva de acurácia × número de perguntas dão suporte à discussão de resultados e limitações.

## Resultados em resumo

Medidos em 101 relatos reais anotados à mão, que não aparecem no treino (detalhes no [relatório](docs/relatorio.md)):

| Medida | Resultado |
| --- | ---: |
| Baseline (sempre a falha mais frequente) | 8,9% |
| Classificador com os 27 sintomas conhecidos | 60,4% de acerto, 79,2% no top 3 |
| Entrevista com os parâmetros padrão | 55,4% de acerto, 78,2% no top 3, 14,2 perguntas em média |

Com 101 casos, o intervalo de confiança do classificador vai de 50,6% a 69,4%.

## Organização da equipe

| Frente | Primeira entrega |
| --- | --- |
| **Modelo e aplicação** | Ler e validar o CSV, fazer o primeiro treino com `BernoulliNB` e combinar o formato do histórico da entrevista com a pessoa da visualização. |
| **Dados** | Avaliar a amostra do FACTO, propor classes e perguntas e atualizar o dicionário com os critérios de conversão. |
| **Documentação** | Redigir o escopo, a modelagem PEAS e a arquitetura. Registrar fontes, decisões e, à medida que os testes forem feitos, métricas, resultados e limitações. |
| **Visualização e avaliação** | Preparar os primeiros gráficos da base e esboçar o painel com uma sessão de exemplo. Integrar a avaliação ao modelo quando o código e os casos de teste estiverem disponíveis. |

Para começar em paralelo, a equipe combina duas coisas logo no início: **as colunas do CSV** entre dados e modelo e **os campos do histórico da sessão** entre motor e visualização. O primeiro marco é carregar a amostra, treinar o modelo e gerar um gráfico da base. Depois, a equipe integra a entrevista e o painel e mede o desempenho em sessões simuladas.

## Estrutura do repositório

| Pasta | Responsabilidade |
| --- | --- |
| `data/raw/` e `data/processed/` | Dados de origem e tabelas preparadas. |
| `src/` | Leitura do CSV, treinamento e motor da entrevista. |
| `app/` | Interface Streamlit: telas (`app.py`), textos (`conteudo.py`), tema (`tema.py`), blocos de HTML (`componentes.py`), grafo do caminho (`grafo.py`) e painel técnico (`painel.py`). |
| `scripts/` | Montagem da base, gráficos, avaliação do classificador, simulação de entrevistas e medição do detector de sintomas. |
| `docs/` | Dicionário, documentação acadêmica e figuras exportadas. |
| `models/` | Artefatos gerados pelo treinamento. |
| `tests/` | Testes automatizados. |

## Preparar o ambiente no Windows

Instale o Python 3.11 ou 3.12. Abra o PowerShell na pasta do projeto e execute os comandos abaixo para criar o ambiente e instalar as dependências.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Se você instalou o Python 3.11, troque `-3.12` por `-3.11`.

## Executar

Rode os comandos na pasta raiz do projeto.

| Tarefa | Comando |
| --- | --- |
| Treinar o modelo com a base do projeto | `.\.venv\Scripts\python.exe -m src.modelo` |
| Treinar o modelo com o CSV de exemplo | `.\.venv\Scripts\python.exe -m src.modelo data/processed/dataset_exemplo.csv` |
| Montar a base ampla a partir do FACTO completo (`data/raw/FACTO.csv`) | `.\.venv\Scripts\python.exe scripts/montar_base.py` |
| Resumir a base do projeto | `.\.venv\Scripts\python.exe scripts/analisar_dados.py` |
| Resumir outro CSV | `.\.venv\Scripts\python.exe scripts/analisar_dados.py caminho/para/casos.csv` |
| Avaliar o classificador com os casos reais anotados (gera `docs/avaliacao_resultados.md`) | `.\.venv\Scripts\python.exe -m scripts.avaliar_base_ampla` |
| Medir o detector de sintomas contra a anotação manual (precisa do `data/raw/FACTO.csv`) | `.\.venv\Scripts\python.exe -m scripts.medir_detector` |
| Gerar os cinco gráficos da base | `.\.venv\Scripts\python.exe scripts/gerar_graficos.py data/processed/dataset.csv` |
| Simular entrevistas com a base ampla e gerar o relatório (leva cerca de 3 minutos) | `.\.venv\Scripts\python.exe scripts/simular_entrevistas.py` |
| Simular entrevistas e mostrar o resumo no terminal | `.\.venv\Scripts\python.exe scripts/simular_entrevistas.py --sem-relatorio` |
| Simular entrevistas com a divisão 40/10 antiga, só no terminal | `.\.venv\Scripts\python.exe scripts/simular_entrevistas.py --base oficial` |
| Rodar os testes | `.\.venv\Scripts\python.exe -m pytest` |

Se você criou o ambiente Windows como `.venv312`, substitua `.venv` por `.venv312` nos comandos. No Linux ou macOS, use `.venv/bin/python`.

Por padrão, o treino usa `data/processed/base_ampla_treino.csv`, que inclui os 101 relatos do teste. Assim o aplicativo aprende com todos os dados, e os números de avaliação vêm de modelos treinados sem esses relatos (`scripts/avaliar_base_ampla.py`). Para usar outro CSV com sintomas preenchidos em 0 ou 1, passe o caminho depois de `-m src.modelo`. Cada treino atualiza `models/modelo_diagnostico.joblib`, que o Streamlit carrega para a entrevista.

Para abrir a entrevista, treine o modelo uma vez com o comando da tabela. Com o ambiente virtual ativo, rode `streamlit run app/app.py`. No Windows, também é possível iniciar sem ativar o ambiente com `.\.venv\Scripts\python.exe -m streamlit run app/app.py`.

### Onde encontrar os gráficos

Se o Streamlit já estiver aberto, use outro terminal na raiz do projeto para rodar os scripts.

- `gerar_graficos.py` grava cinco figuras em [`docs/figuras/`](docs/figuras/). Elas mostram casos por falha, frequência, respostas desconhecidas, especificidade e coocorrência de sintomas.
- `avaliar_base_ampla.py` grava o [relatório da avaliação com casos reais](docs/avaliacao_resultados.md) e a [matriz de confusão](docs/figuras/matriz_confusao_real.png). O teste usa só relatos reais anotados à mão, que não aparecem no treino. Essa é a medição principal do classificador. A avaliação com 10 casos em `docs/resultados/avaliacao_classificador.txt` fica como registro da divisão 40/10.
- `medir_detector.py` grava a [precisão e a revocação do detector de sintomas](docs/resultados/precisao_detector.csv), com a [leitura dos resultados](docs/precisao_detector.md).
- `simular_entrevistas.py` usa a base ampla e o mesmo teste de casos reais da avaliação do classificador. Grava o [relatório da avaliação](docs/avaliacao_entrevistas.md) e o [gráfico de acurácia por média de perguntas](docs/figuras/curva_entrevistas.png). A opção `--sem-relatorio` mostra as métricas no terminal e preserva os arquivos que já foram gerados.
