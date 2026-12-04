# Avaliação das entrevistas

A base foi dividida por classe com semente `42`. Foram usados 84 casos para treino, 28 para validação e 28 para teste. A base mistura relatos reais e sintéticos. As métricas descrevem os casos desta divisão.

O modelo foi treinado com os campos vazios preenchidos com `0`, conforme o preparo da base do projeto. Nas entrevistas, os campos vazios viraram **Não sei**. Em cada conjunto, foi sorteada uma ordem fixa para as respostas conhecidas. Os cenários ocultaram 0%, 10% ou 30% dessas respostas, arredondando ao inteiro mais próximo. Cada combinação recebeu os mesmos casos e máscaras dentro de cada cenário.

A acurácia usa a primeira hipótese do ranking final, e o top 3 usa as três primeiras. As colunas de parada contam quantas entrevistas terminaram por cada motivo.

## Validação

Das 27 combinações, foi escolhida `tau=0.5`, `delta=0.1` e `n_max=15`. A escolha maximiza a acurácia média dos três cenários. Em caso de empate, prioriza menos perguntas, depois maior top 3 e, por fim, a ordem dos parâmetros.

![Curva de acurácia e média de perguntas por cenário na validação](figuras/curva_entrevistas.png)

A linha liga as combinações que aumentam a acurácia ao fazer mais perguntas. O losango marca a mesma combinação escolhida nos três cenários.

| Tau | Delta | Limite | Acurácia média | Top 3 médio | Média de perguntas |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5 | 0.1 | 5 | 34.5% | 59.5% | 4.81 |
| 0.5 | 0.1 | 10 | 40.5% | 63.1% | 9.57 |
| 0.5 | 0.1 | 15 | 59.5% | 73.8% | 14.19 |
| 0.5 | 0.2 | 5 | 34.5% | 59.5% | 4.81 |
| 0.5 | 0.2 | 10 | 40.5% | 63.1% | 9.57 |
| 0.5 | 0.2 | 15 | 59.5% | 73.8% | 14.19 |
| 0.5 | 0.3 | 5 | 34.5% | 59.5% | 4.81 |
| 0.5 | 0.3 | 10 | 40.5% | 63.1% | 9.57 |
| 0.5 | 0.3 | 15 | 59.5% | 73.8% | 14.19 |
| 0.65 | 0.1 | 5 | 34.5% | 59.5% | 5.00 |
| 0.65 | 0.1 | 10 | 40.5% | 63.1% | 10.00 |
| 0.65 | 0.1 | 15 | 59.5% | 73.8% | 14.86 |
| 0.65 | 0.2 | 5 | 34.5% | 59.5% | 5.00 |
| 0.65 | 0.2 | 10 | 40.5% | 63.1% | 10.00 |
| 0.65 | 0.2 | 15 | 59.5% | 73.8% | 14.86 |
| 0.65 | 0.3 | 5 | 34.5% | 59.5% | 5.00 |
| 0.65 | 0.3 | 10 | 40.5% | 63.1% | 10.00 |
| 0.65 | 0.3 | 15 | 59.5% | 73.8% | 14.86 |
| 0.8 | 0.1 | 5 | 34.5% | 59.5% | 5.00 |
| 0.8 | 0.1 | 10 | 40.5% | 63.1% | 10.00 |
| 0.8 | 0.1 | 15 | 59.5% | 73.8% | 15.00 |
| 0.8 | 0.2 | 5 | 34.5% | 59.5% | 5.00 |
| 0.8 | 0.2 | 10 | 40.5% | 63.1% | 10.00 |
| 0.8 | 0.2 | 15 | 59.5% | 73.8% | 15.00 |
| 0.8 | 0.3 | 5 | 34.5% | 59.5% | 5.00 |
| 0.8 | 0.3 | 10 | 40.5% | 63.1% | 10.00 |
| 0.8 | 0.3 | 15 | 59.5% | 73.8% | 15.00 |

### Resultados da combinação escolhida na validação

| Não sei adicional | Acurácia | Top 3 | Média de perguntas | Confiança | Limite | Sem perguntas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 64.3% | 78.6% | 13.79 | 4 | 24 | 0 |
| 10% | 60.7% | 75.0% | 14.29 | 3 | 25 | 0 |
| 30% | 53.6% | 67.9% | 14.50 | 1 | 27 | 0 |

## Teste final

O conjunto de teste foi avaliado com os limites definidos na validação.

| Não sei adicional | Acurácia | Top 3 | Média de perguntas | Confiança | Limite | Sem perguntas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 46.4% | 75.0% | 13.36 | 4 | 24 | 0 |
| 10% | 42.9% | 71.4% | 13.86 | 3 | 25 | 0 |
| 30% | 35.7% | 60.7% | 14.00 | 2 | 26 | 0 |

Para reproduzir, execute `python scripts/simular_entrevistas.py` na raiz do projeto. Use `--sem-relatorio` para consultar o resumo no terminal.
