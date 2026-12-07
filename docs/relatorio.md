# Relatório do projeto

Este documento reúne o escopo, a modelagem e os métodos do agente de diagnóstico. O passo a passo de uso está no [README](../README.md). As falhas, os sintomas e o formato da base estão no [dicionário de dados](dicionario_dados.md). O formato das sessões está em [formato_historico.md](formato_historico.md).

**Situação da base de dados.** Dos 853 relatos originais do FACTO, 12 foram descartados por problemas no rótulo da falha. A base ampla reúne os 841 relatos aproveitados (333 reais e 508 sintéticos), com 27 sintomas binários para investigar oito classes de falha. Em 140 relatos, os sintomas vêm de anotação manual (`anotacoes_piloto.csv`). Nos demais, vêm de um detector por palavras (`scripts/sintomas_facto.py`). Na avaliação, 101 relatos reais anotados à mão foram reservados para o teste; os outros 740 casos compõem o treino. A base anotada de 140 casos (`dataset.csv`) continua no repositório.

## Escopo

**O que o agente faz.** Conduz uma entrevista de perguntas de sim ou não para identificar qual das oito falhas do projeto explica o problema relatado pelo usuário. As falhas cobrem hardware (memória, armazenamento, refrigeração, vídeo, bateria, áudio e placa-mãe) e rede. As perguntas podem ser respondidas sem abrir o computador nem usar ferramentas.

**O que fica de fora.**

- Indicar como consertar a falha. O agente aponta a causa provável, não o reparo.
- Problemas fora das oito falhas, como defeitos de periféricos, de programas específicos ou do sistema operacional.
- Mais de uma falha ao mesmo tempo. O modelo supõe uma única falha por caso.
- Testes automáticos no equipamento. Toda a evidência vem das respostas do usuário.

## Modelagem PEAS

| Componente               | Descrição                                                                                                                                             |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Medida de desempenho** | Acerto da primeira hipótese, acerto no top 3 e número médio de perguntas por sessão. Um bom agente acerta a falha fazendo poucas perguntas.           |
| **Ambiente**             | Um usuário com um computador que apresenta uma das oito falhas do projeto. O agente não vê o equipamento e conhece a situação apenas pelas respostas. |
| **Atuadores**            | Fazer a próxima pergunta, apresentar o diagnóstico (a hipótese líder ou até três hipóteses) e exibir o histórico do raciocínio no painel.             |
| **Sensores**             | As respostas do usuário: sim, não ou não sei.                                                                                                         |

## Propriedades do ambiente

| Propriedade     | Classificação           | Justificativa                                                                              |
| --------------- | ----------------------- | ------------------------------------------------------------------------------------------ |
| Observabilidade | Parcialmente observável | A falha real fica oculta. O agente só recebe as respostas.                                 |
| Determinismo    | Estocástico             | Um mesmo sintoma aparece em várias falhas, e o usuário pode responder errado ou não saber. |
| Episódios       | Sequencial              | Cada resposta muda as probabilidades e influencia a escolha da próxima pergunta.           |
| Dinâmica        | Estático                | A falha não muda durante a entrevista.                                                     |
| Estados e ações | Discreto                | O número de perguntas, respostas e falhas é finito.                                        |
| Agentes         | Agente único            | Só o agente decide. O usuário faz parte do ambiente.                                       |

## Arquitetura

O agente é **baseado em modelo**: mantém um estado de crença, que é a distribuição de probabilidade sobre as falhas, e o atualiza a cada resposta. Na escolha da pergunta, ele age como um agente **baseado em utilidade**, em que a utilidade de cada pergunta é o ganho de informação esperado.

```mermaid
flowchart LR
    A[Dados<br/>FACTO] --> B[Modelo<br/>BernoulliNB]
    B --> C[Motor<br/>Entrevista]
    C --> D[Interface<br/>Streamlit]
    C --> E[Avaliação<br/>simulações]
    D --> F[Painel<br/>raciocínio]
```

O ciclo de cada rodada é:

1. Calcular o ganho de informação de cada sintoma ainda não perguntado.
2. Fazer a pergunta de maior ganho.
3. Receber a resposta e atualizar as probabilidades.
4. Verificar as regras de parada.

## Divisão dos dados

A divisão principal usa a base ampla, gerada por `scripts/montar_base.py` (`data/processed/base_ampla.csv` e `base_ampla_meta.csv`).

1. **Teste.** Foram reservados 101 relatos reais cujos sintomas foram anotados à mão: 74 de questionários (survey) e 27 de fóruns (forums). Nenhum relato do teste aparece no treino, o que o código confere pelo identificador do FACTO.
2. **Treino.** Os outros 740 casos: 232 reais e 508 sintéticos. Em 39 deles os sintomas vêm da anotação manual, e em 701 vêm do detector por palavras.
3. **Parâmetros.** `alpha`, τ, Δ e n_max são escolhidos por validação cruzada estratificada só no treino. O teste entra apenas na medição final.
4. **Sintoma não citado.** Vale `0` no treino. Na entrevista simulada, vale **não** por padrão e **não sei** na análise de sensibilidade.
5. **Duplicatas.** Não são removidas. Os relatos são distintos, e o vazamento é controlado pelo identificador do relato. Padrões de sintomas iguais com a mesma falha no treino e no teste são esperados.

**Limitações da divisão.**

- Com 101 casos de teste (de 9 a 16 por falha), o intervalo de confiança da acurácia é largo.
- 10 dos 101 relatos de teste não citam nenhum dos 27 sintomas.
- O treino tem sintomas detectados por palavras, e o teste tem anotação manual. O modelo aprende o padrão do detector e é medido no padrão manual.

### Divisão anterior (40 casos de treino e 10 de teste)

Antes da base ampla, a equipe dividiu os 140 casos anotados. Os arquivos `divisao_treino.csv` e `divisao_teste.csv` continuam no repositório, e `docs/resultados/avaliacao_classificador.txt` usa essa divisão. Com apenas 10 casos de teste, ela fica como registro e não é mais a medição principal.

Essa divisão usa `data/processed/dataset_treino.csv`, a versão da base em que os campos vazios foram convertidos para `0`. A função `dividir_treino_teste`, em `src/dados.py`, faz a separação.

1. **Remoção de duplicatas.** Como 96,3% dos sintomas são desconhecidos e viram `0`, muitos relatos diferentes ficam com o mesmo padrão. Dos 140 casos, apenas 50 são únicos. As linhas repetidas são removidas antes da divisão, para que o teste não tenha cópias de casos do treino.
2. **Treino e teste.** Os 50 casos são divididos em 80% para treino (40 casos) e 20% para teste (10 casos), com estratificação pela coluna `falha`. Todas as falhas aparecem no teste pelo menos uma vez.
3. **Reprodutibilidade.** A divisão usa semente fixa (`42`) e fica salva em `data/processed/divisao_treino.csv` e `divisao_teste.csv`.
4. **Uso do teste.** O conjunto de teste é usado apenas na avaliação final. Ajustes de `alpha`, τ e Δ usam somente o treino, por validação cruzada estratificada.

**Limitações.**

- Com 10 casos de teste, cerca de um por falha, o resultado da avaliação pode mudar bastante com outra semente.
- Os casos únicos estão desbalanceados: `superaquecimento` tem 14 casos e `falha_audio` tem 3.
- Os 50 casos únicos têm apenas 36 padrões de sintomas diferentes. Alguns padrões iguais aparecem com falhas diferentes, e nenhum modelo consegue distinguir esses casos.
- 13 dos 140 casos originais têm todos os sintomas iguais a `0`, ou seja, não trazem nenhuma evidência.
- A remoção pode ser desligada com `remover_duplicatas=False`, mas então a avaliação fica otimista.

## Métodos

### Naive Bayes

O modelo calcula a probabilidade de cada falha dado o conjunto de respostas, pelo teorema de Bayes:

P(falha | respostas) ∝ P(falha) × ∏ P(resposta do sintoma | falha)

A suposição "ingênua" é que os sintomas são independentes entre si quando a falha é conhecida. Isso não é verdade na prática (lentidão e travamentos costumam vir juntos), mas simplifica o cálculo e costuma funcionar bem para classificação. Como cada sintoma é binário, o projeto usa o `BernoulliNB` do scikit-learn.

### Suavização de Laplace

Se um sintoma nunca aparece nos casos de treino de uma falha, a probabilidade dele para essa falha seria zero, e uma única resposta "sim" eliminaria a falha para sempre. A suavização de Laplace evita isso somando um valor α às contagens:

P(sintoma = 1 | falha) = (casos da falha com o sintoma + α) / (casos da falha + 2α)

O parâmetro `alpha` do `BernoulliNB` controla esse valor. Na validação cruzada da base ampla, valores de `alpha` entre 0,1 e 2 ficaram entre 58,0% e 58,8% de acurácia (ver [avaliacao_resultados.md](avaliacao_resultados.md)). O modelo do aplicativo e o simulador de entrevistas usam `alpha=1`.

### Atualização das probabilidades

A cada resposta, o motor recalcula as probabilidades de todas as falhas usando somente os sintomas já respondidos:

- **Sim:** multiplica pela probabilidade de o sintoma estar presente na falha.
- **Não:** multiplica pela probabilidade de o sintoma estar ausente.
- **Não sei:** a resposta fica no histórico, mas não altera as probabilidades. A pergunta conta para o limite e não é repetida.

Os cálculos são feitos em escala logarítmica para evitar números pequenos demais.

### Ganho de informação

A incerteza do agente é medida pela entropia da distribuição sobre as falhas, em bits. Para cada sintoma ainda não perguntado, o motor simula as respostas sim e não, calcula a entropia esperada depois de cada uma e compara com a entropia atual:

Ganho = entropia atual − entropia esperada após a resposta

O agente escolhe a pergunta de maior ganho, ou seja, a que deve reduzir mais a incerteza. Em caso de empate, vale a ordem das colunas do CSV.

### Estratégias de pergunta

O motor aceita três estratégias para escolher a próxima pergunta: **ganho de informação** (o agente), **aleatória** e **ordem fixa**. As duas últimas são linhas de base. A troca é feita no menu lateral da interface ou pelo argumento `estrategia` de `Entrevista`. O modelo, as regras de parada e os parâmetros são os mesmos nas três, então a comparação isola o efeito da escolha das perguntas (ver [comparacao_estrategias.md](comparacao_estrategias.md)).

### Regra de parada

Depois de cada resposta, o motor verifica, nesta ordem:

| Motivo              | Condição                                                                    | Resultado exibido              |
| ------------------- | --------------------------------------------------------------------------- | ------------------------------ |
| Confiança           | A falha líder tem probabilidade ≥ τ **e** supera a segunda em pelo menos Δ. | A falha líder.                 |
| Limite de perguntas | O número de respostas chegou a n_max.                                       | As três falhas mais prováveis. |
| Sem perguntas       | Todos os sintomas já foram perguntados.                                     | As três falhas mais prováveis. |

Os valores padrão são τ = 0,5, Δ = 0,1 e n_max = 20. Eles foram escolhidos por validação cruzada na base ampla (ver Resultados) e podem ser ajustados na interface.

## Resultados

Todos os números abaixo vêm de scripts do repositório. Os relatórios completos, com tabelas por falha e figuras, estão em `docs/`.

### Classificador

Fonte: [avaliacao_resultados.md](avaliacao_resultados.md), gerado por `scripts/avaliar_base_ampla.py`. O teste tem 101 relatos reais anotados à mão.

| Modo                                          | Casos |     Acurácia (IC 95%) | Top 3 |
| --------------------------------------------- | ----: | --------------------: | ----: |
| Baseline (falha mais frequente)               |   101 |                  8,9% |       |
| Ficha completa, todos os casos                |   101 | 60,4% (50,6% a 69,4%) | 79,2% |
| Ficha completa, casos que citam algum sintoma |    91 | 64,8% (54,6% a 73,9%) | 83,5% |
| Modo entrevista (só respostas conhecidas)     |   101 | 53,5% (43,8% a 62,9%) | 79,2% |

O F1 macro é 0,62. Os melhores resultados são de `falha_audio` (F1 1,00), `falha_rede` (0,86) e `falha_placa_video` (0,81). Os piores são `falha_ram` (revocação 0,14) e `superaquecimento` (0,25), que o modelo confunde com `falha_armazenamento` e `falha_placa_mae`.

### Entrevista

Fonte: [avaliacao_entrevistas.md](avaliacao_entrevistas.md), gerado por `scripts/simular_entrevistas.py`. O simulador responde uma pergunta por vez com os dados de cada relato de teste.

| Cenário                           | Acurácia | Top 3 | Média de perguntas |
| --------------------------------- | -------: | ----: | -----------------: |
| Sem _não sei_ adicional           |    55,4% | 78,2% |               14,2 |
| 10% de _não sei_ adicional        |    48,5% | 74,3% |               14,9 |
| 30% de _não sei_ adicional        |    42,6% | 66,3% |               15,6 |
| Sintoma não citado vira _não sei_ |    53,5% | 73,3% |               16,0 |

- **Parâmetros escolhidos:** τ = 0,5, Δ = 0,1 e n_max = 20, por validação cruzada no treino. A regra aceita até 1 ponto percentual a menos que a melhor acurácia e, dentro dessa margem, prefere menos perguntas. A combinação de maior acurácia faz 22 perguntas em média e ganha apenas 0,5 ponto percentual na validação.
- **Comparação com a ficha completa:** perguntar os 27 sintomas dá 60,4%, e o agente chega a 55,4% com cerca de 14 perguntas.

### Comparação de estratégias

Fonte: [comparacao_estrategias.md](comparacao_estrategias.md), gerado por `scripts/comparar_estrategias.py`. Mesmo modelo e mesmos 101 relatos de teste, mudando só a estratégia de pergunta (média de 20 sorteios para a aleatória).

| Estratégia          | Acerto com 10 perguntas | Acerto com os parâmetros padrão | Perguntas por entrevista |
| ------------------- | ----------------------: | ------------------------------: | -----------------------: |
| Ganho de informação |                   37,6% |                           55,4% |                     14,1 |
| Aleatória           |                   27,5% |                           45,1% |                     17,2 |
| Ordem fixa          |                   18,8% |                           46,5% |                     18,8 |

Com 8 ou mais perguntas, o ganho de informação fica à frente das duas linhas de base por mais do que o desvio entre sorteios. Com 3 a 5 perguntas elas ficam próximas. Nos parâmetros padrão, o agente acerta cerca de 9 a 10 pontos a mais e pergunta de 3 a 5 vezes menos.

### Detector de sintomas

Fonte: [precisao_detector.md](precisao_detector.md), gerado por `scripts/medir_detector.py`. Contra a anotação manual de 140 relatos, o detector por palavras tem precisão 0,83 e revocação 0,80. A medição foi feita antes de qualquer ajuste dos padrões.

## Limitações

- **Teste pequeno.** Com 101 casos, a acurácia do classificador tem intervalo de confiança de 50,6% a 69,4%. Diferenças de poucos pontos entre configurações não são conclusivas.
- **Casos sintéticos.** 508 dos 740 casos de treino são relatos sintéticos do FACTO, que podem não representar bem como as pessoas descrevem os problemas.
- **Sintomas detectados por palavras.** O detector erra (precisão 0,83 e revocação 0,80), e esses erros entram no treino. O teste usa anotação manual, então treino e teste têm critérios diferentes.
- **Sintoma não citado vale ausente.** Essa simplificação, já registrada no dicionário, pode enviesar o modelo. Na entrevista simulada, o usuário responde **não** ao que o relato não citou, o que é otimista. A tabela de sensibilidade mostra o outro extremo.
- **Relatos com poucos sintomas.** Dos 101 relatos de teste, 87 citam exatamente um sintoma, 4 citam dois e 10 não citam nenhum. Na prática, o agente procura qual sintoma o relato menciona entre 27 possíveis. Isso explica por que as entrevistas com perguntas bem escolhidas rendem tanto, e também limita o que o teste mede sobre combinações de sintomas.
- **Relatos sem sintomas.** 30,7% dos casos da base ampla e 10 dos 101 casos de teste não citam nenhum dos 27 sintomas. Para esses o modelo só tem as probabilidades iniciais.
- **Independência do Naive Bayes.** O modelo supõe sintomas independentes dada a falha, o que não vale na prática (por exemplo, lentidão e travamentos).
- **Uma falha por vez.** O agente não identifica problemas simultâneos.
- **Falhas parecidas.** `falha_ram` e `superaquecimento` têm revocação baixa porque compartilham sintomas com armazenamento e placa-mãe.
- **Idioma e usuários.** Os relatos do FACTO estão em inglês. A avaliação não inclui pessoas conversando em português com o agente.

## Sugestões de melhorias

Em ordem do que mais deve ajudar:

1. **Anotar mais relatos reais à mão.** Só 39 casos de treino têm sintomas anotados por pessoas. Nos relatos reais de treino, o detector por palavras acha em média 0,55 sintoma por caso, contra 0,94 na anotação manual do teste. Mais anotação aproxima treino e teste e reduz os casos sem nenhum sintoma.
2. **Melhorar o detector de sintomas.** Aumentar a revocação (hoje 0,80) com mais padrões de palavras ou com um modelo de linguagem para ler o relato, sempre medindo contra a anotação manual.
3. **Revisar o peso dos casos sintéticos.** Treinar só com os 232 relatos reais deu acerto parecido com o treino completo na verificação do grupo, então vale uma ablação formal antes de afirmar que os sintéticos ajudam.
4. **Testar prioris uniformes.** `falha_placa_mae` tem 211 casos de treino e `falha_ram` só 33, o que puxa as previsões para a placa-mãe. Com `fit_prior=False` a revocação de `falha_ram` subiu, ao custo de poucos pontos de acurácia. Vale discutir qual é a priori certa para usuários reais.
5. **Ampliar as perguntas.** Dez relatos de teste não citam nenhum dos 27 sintomas. Incluir sintomas que separem melhor `falha_ram`, `superaquecimento` e `falha_armazenamento`.
6. **Avaliar com pessoas e com relatos mais ricos.** Os relatos de teste citam quase sempre um só sintoma, então não medem bem o raciocínio com várias respostas. Pedir a 5 a 10 pessoas que descrevam um problema e usem o agente em português, comparando o resultado com a falha real.
7. **Representar dependências entre sintomas.** Trocar o Naive Bayes por uma rede bayesiana pequena, com poucas ligações escolhidas à mão, e medir se compensa o custo de estimar mais probabilidades.
8. **Mais de uma falha por vez.** Permitir mais de uma hipótese ativa na mesma sessão.

## Decisões da equipe

| Decisão                                                                                      | Motivo                                                                                                                                                                                                                                                                                                     |
| -------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Usar Naive Bayes em vez de rede bayesiana.                                                   | Com 27 sintomas binários e poucas centenas de casos, uma rede bayesiana exigiria estimar mais probabilidades condicionais do que os dados permitem. O Naive Bayes estima uma probabilidade por sintoma e falha, recalcula rápido a cada resposta e permite calcular o ganho de informação de forma direta. |
| Implementar tudo em Python, em uma aplicação única com Streamlit.                            | Python é obrigatório na disciplina. Streamlit permite montar a interface sem uma API separada.                                                                                                                                                                                                             |
| Usar o FACTO como fonte dos relatos.                                                         | É um conjunto público de relatos de problemas em computadores, com rótulo de falha e fontes reais (survey e fóruns). Permite treinar sem inventar casos e medir com relatos reais.                                                                                                                         |
| Tratar "não sei" como ausência de evidência.                                                 | Evita que uma resposta incerta mude o diagnóstico em qualquer direção.                                                                                                                                                                                                                                     |
| Exigir τ e Δ juntos para parar por confiança.                                                | Evita encerrar a entrevista quando duas falhas estão próximas, mesmo que a primeira tenha probabilidade alta.                                                                                                                                                                                              |
| Limitar o escopo a hardware e rede, sem classe de sistema operacional.                       | O FACTO não tem rótulo de sistema operacional, e as oito falhas correspondem aos oito rótulos do FACTO.                                                                                                                                                                                                    |
| Remover casos duplicados antes de dividir treino e teste.                                    | Evita que o teste tenha cópias de casos do treino, o que deixaria a avaliação otimista.                                                                                                                                                                                                                    |
| Treinar com a base ampla e testar só em casos reais anotados à mão.                          | A base anotada tem só 140 casos, e testar com relatos sintéticos deixaria a medição otimista. Os 101 relatos reais anotados dão um teste maior e mais confiável que a divisão 40/10, e os outros 740 relatos compõem o treino da avaliação.                                                                |
| Tratar o sintoma não citado como ausente (`0`) no treino.                                    | Os relatos são curtos e citam poucos sintomas, e o `BernoulliNB` só aceita 0 ou 1. A simplificação está registrada no dicionário e discutida nas limitações.                                                                                                                                               |
| Escolher τ, Δ e n_max por validação cruzada, com τ ≥ 0,5 e tolerância de 1 ponto percentual. | Maximizar só a acurácia leva a quase 22 perguntas por entrevista por um ganho de 0,5 ponto. Com τ ≥ 0,5, o diagnóstico apresentado é mais provável que todas as outras hipóteses somadas.                                                                                                                  |

## Referências

- RUSSELL, Stuart; NORVIG, Peter. _Artificial Intelligence: A Modern Approach_. 4. ed.
- UC Berkeley. CS188: Introduction to Artificial Intelligence.
- Documentação do scikit-learn: `BernoulliNB`.
- FACTO. Disponível em: https://github.com/malu-maia/FACTO
- MYCIN, sistema especialista de diagnóstico médico.
- DXplain, sistema de apoio ao diagnóstico médico.
