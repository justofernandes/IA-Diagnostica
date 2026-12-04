# Avaliação das entrevistas

Foi usada a divisão oficial do projeto, com 40 casos de treino e 10 de teste. A base mistura relatos reais e sintéticos. Cada caso de teste tem um peso considerável na acurácia.

As respostas foram recuperadas de `dataset.csv`, mantendo o primeiro registro quando várias linhas geram o mesmo caso binário da divisão. Os campos vazios foram preenchidos com `0` no treino do modelo e viraram **Não sei** nas entrevistas. Em cada conjunto, foi sorteada uma ordem fixa para as respostas conhecidas. Os cenários ocultaram 0%, 10% ou 30% dessas respostas, arredondando ao inteiro mais próximo. Cada combinação recebeu os mesmos casos e máscaras dentro de cada cenário.

A acurácia usa a primeira hipótese do ranking final, e o top 3 usa as três primeiras. As colunas de parada contam quantas entrevistas terminaram por cada motivo.

## Relação com a avaliação do classificador

Na avaliação do classificador (#4), o modo entrevista considera todos os sintomas presentes de uma vez e trata cada `0` do CSV binário como **Não sei**. O simulador (#18) usa a mesma divisão de treino e teste e responde uma pergunta por vez com os dados do relato original: `1` significa **Sim**, `0` explícito significa **Não** e campo vazio significa **Não sei**. Isso permite medir quantas perguntas o agente faz até encerrar a entrevista, além do acerto do diagnóstico.

## Validação

A validação cruzada estratificada usou 2 dobras do treino e semente `42`. Cada caso foi entrevistado uma vez por cenário, com um modelo ajustado na outra dobra.

Das 27 combinações, foi escolhida `tau=0.5`, `delta=0.1` e `n_max=15`. A escolha maximiza a acurácia média dos três cenários. Em caso de empate, prioriza menos perguntas, depois maior top 3 e, por fim, a ordem dos parâmetros.

![Curva de acurácia e média de perguntas por cenário na validação](figuras/curva_entrevistas.png)

A linha liga as combinações que aumentam a acurácia ao fazer mais perguntas. O losango marca a mesma combinação escolhida nos três cenários.

| Tau | Delta | Limite | Acurácia média | Top 3 médio | Média de perguntas |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5 | 0.1 | 5 | 19.2% | 63.3% | 5.00 |
| 0.5 | 0.1 | 10 | 19.2% | 63.3% | 10.00 |
| 0.5 | 0.1 | 15 | 21.7% | 60.8% | 15.00 |
| 0.5 | 0.2 | 5 | 19.2% | 63.3% | 5.00 |
| 0.5 | 0.2 | 10 | 19.2% | 63.3% | 10.00 |
| 0.5 | 0.2 | 15 | 21.7% | 60.8% | 15.00 |
| 0.5 | 0.3 | 5 | 19.2% | 63.3% | 5.00 |
| 0.5 | 0.3 | 10 | 19.2% | 63.3% | 10.00 |
| 0.5 | 0.3 | 15 | 21.7% | 60.8% | 15.00 |
| 0.65 | 0.1 | 5 | 19.2% | 63.3% | 5.00 |
| 0.65 | 0.1 | 10 | 19.2% | 63.3% | 10.00 |
| 0.65 | 0.1 | 15 | 21.7% | 60.8% | 15.00 |
| 0.65 | 0.2 | 5 | 19.2% | 63.3% | 5.00 |
| 0.65 | 0.2 | 10 | 19.2% | 63.3% | 10.00 |
| 0.65 | 0.2 | 15 | 21.7% | 60.8% | 15.00 |
| 0.65 | 0.3 | 5 | 19.2% | 63.3% | 5.00 |
| 0.65 | 0.3 | 10 | 19.2% | 63.3% | 10.00 |
| 0.65 | 0.3 | 15 | 21.7% | 60.8% | 15.00 |
| 0.8 | 0.1 | 5 | 19.2% | 63.3% | 5.00 |
| 0.8 | 0.1 | 10 | 19.2% | 63.3% | 10.00 |
| 0.8 | 0.1 | 15 | 21.7% | 60.8% | 15.00 |
| 0.8 | 0.2 | 5 | 19.2% | 63.3% | 5.00 |
| 0.8 | 0.2 | 10 | 19.2% | 63.3% | 10.00 |
| 0.8 | 0.2 | 15 | 21.7% | 60.8% | 15.00 |
| 0.8 | 0.3 | 5 | 19.2% | 63.3% | 5.00 |
| 0.8 | 0.3 | 10 | 19.2% | 63.3% | 10.00 |
| 0.8 | 0.3 | 15 | 21.7% | 60.8% | 15.00 |

### Resultados da combinação escolhida na validação

| Não sei adicional | Acurácia | Top 3 | Média de perguntas | Confiança | Limite | Sem perguntas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 20.0% | 62.5% | 15.00 | 0 | 40 | 0 |
| 10% | 22.5% | 62.5% | 15.00 | 0 | 40 | 0 |
| 30% | 22.5% | 57.5% | 15.00 | 0 | 40 | 0 |

## Teste final

O modelo foi ajustado com todo o treino oficial. O teste foi avaliado com os limites definidos na validação.

| Não sei adicional | Acurácia | Top 3 | Média de perguntas | Confiança | Limite | Sem perguntas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 30.0% | 70.0% | 15.00 | 0 | 10 | 0 |
| 10% | 30.0% | 70.0% | 15.00 | 0 | 10 | 0 |
| 30% | 20.0% | 60.0% | 15.00 | 0 | 10 | 0 |

Para reproduzir, execute `python scripts/simular_entrevistas.py` na raiz do projeto. Use `--sem-relatorio` para consultar o resumo no terminal.
