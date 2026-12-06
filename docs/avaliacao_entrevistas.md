# Avaliação das entrevistas

Gerado por `scripts/simular_entrevistas.py`. Os números mudam se a base ou os padrões de sintomas mudarem.

Foi usada a base ampla, com 740 casos de treino e 101 relatos reais anotados à mão no teste. O teste é o mesmo da [avaliação do classificador](avaliacao_resultados.md), e nenhum relato de teste aparece no treino.

## Como as respostas foram simuladas

Cada caso de teste vira um usuário simulado que responde uma pergunta por vez, sem ver as outras. Sintoma citado no relato vale **Sim**, sintoma marcado como ausente na anotação vale **Não**, e sintoma não citado vale **Não**. Essa última regra segue o treino, que trata o sintoma não citado como ausente, e representa um usuário que descreveu o problema e responde "não" ao que não mencionou. É uma suposição otimista, e a seção de sensibilidade mostra o outro extremo.

Em cada conjunto, foi sorteada uma ordem fixa para as respostas. Os cenários trocaram por **Não sei** 0%, 10% ou 30% delas, arredondando ao inteiro mais próximo. Cada combinação de parâmetros recebeu os mesmos casos e máscaras dentro de cada cenário.

A acurácia usa a primeira hipótese do ranking final, e o top 3 usa as três primeiras. As colunas de parada contam quantas entrevistas terminaram por cada motivo.

## Relação com a avaliação do classificador

Na avaliação do classificador, a **ficha completa** conhece os 27 sintomas de uma vez. O simulador faz uma pergunta por vez e mede também quantas perguntas o agente precisa até encerrar. Com limite de 27 perguntas e 0% de *não sei*, o agente pergunta tudo e chega ao mesmo resultado da ficha completa. Por isso o limite de perguntas (`n_max`) é o parâmetro que mais pesa: acertar mais custa mais perguntas, e `tau` e `delta` decidem se o agente pode parar antes.

## Validação

A validação cruzada estratificada usou 3 dobras do treino e semente `42`. Cada caso foi entrevistado uma vez por cenário, com um modelo ajustado nas outras dobras.

Das 18 combinações, foi escolhida `tau=0.35`, `delta=0.1` e `n_max=20`. A escolha aceita até 1 ponto percentual a menos que a maior acurácia média dos três cenários e, dentro dessa margem, prefere a combinação com menos perguntas. Um agente que pergunta quase todos os 27 sintomas não é prático, e a diferença de acerto é pequena.

A combinação de maior acurácia (`tau=0.8`, `delta=0.1`, `n_max=27`) tem 54.5% e faz 22.0 perguntas em média. A escolhida perde 1.0 pontos percentuais e economiza 10.3 perguntas por entrevista.

![Curva de acurácia e média de perguntas por cenário na validação](figuras/curva_entrevistas.png)

A linha liga as combinações que aumentam a acurácia ao fazer mais perguntas. O losango marca a combinação escolhida.

As 12 combinações de maior acurácia, mais a escolhida:

| Tau | Delta | Limite | Acurácia média | Top 3 médio | Média de perguntas | |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 0.8 | 0.1 | 27 | 54.5% | 74.0% | 22.03 |  |
| 0.8 | 0.2 | 27 | 54.5% | 74.0% | 22.03 |  |
| 0.5 | 0.1 | 27 | 54.3% | 73.6% | 16.81 |  |
| 0.5 | 0.2 | 27 | 54.3% | 73.6% | 16.81 |  |
| 0.8 | 0.1 | 20 | 54.1% | 74.1% | 16.60 |  |
| 0.8 | 0.2 | 20 | 54.1% | 74.1% | 16.60 |  |
| 0.5 | 0.1 | 20 | 54.0% | 73.6% | 13.04 |  |
| 0.5 | 0.2 | 20 | 54.0% | 73.6% | 13.04 |  |
| 0.35 | 0.2 | 27 | 53.9% | 73.4% | 15.06 |  |
| 0.35 | 0.1 | 27 | 53.8% | 73.4% | 14.66 |  |
| 0.35 | 0.2 | 20 | 53.6% | 73.2% | 11.98 |  |
| 0.35 | 0.1 | 20 | 53.5% | 73.2% | 11.74 | escolhida |

### Resultados da combinação escolhida na validação

| Não sei adicional | Acurácia | Top 3 | Média de perguntas | Confiança | Limite | Sem perguntas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 57.4% | 75.4% | 11.46 | 450 | 290 | 0 |
| 10% | 54.3% | 73.0% | 11.41 | 444 | 296 | 0 |
| 30% | 48.8% | 71.4% | 12.35 | 395 | 345 | 0 |

Um `tau` baixo permite encerrar quando a hipótese líder tem pelo menos essa probabilidade e a vantagem `delta` sobre a segunda. O painel mostra a probabilidade de cada hipótese, então a pessoa vê o grau de certeza do diagnóstico.

## Teste final

O modelo foi ajustado com todo o treino. O teste foi avaliado com os parâmetros definidos na validação.

| Não sei adicional | Acurácia | Top 3 | Média de perguntas | Confiança | Limite | Sem perguntas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 55.4% | 78.2% | 12.80 | 74 | 27 | 0 |
| 10% | 45.5% | 71.3% | 12.98 | 61 | 40 | 0 |
| 30% | 42.6% | 64.4% | 13.28 | 60 | 41 | 0 |

## Sensibilidade: sintoma não citado vira Não sei

Aqui o usuário simulado só responde o que o relato citou ou a anotação marcou como ausente, e diz **Não sei** ao resto. É um cenário pessimista, porque o relato quase nunca traz respostas negativas. Foram usados o mesmo modelo e os mesmos parâmetros escolhidos, sem ajuste para este cenário.

| Não sei adicional | Acurácia | Top 3 | Média de perguntas | Confiança | Limite | Sem perguntas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 53.5% | 73.3% | 14.13 | 51 | 50 | 0 |
| 10% | 47.5% | 67.3% | 14.71 | 45 | 56 | 0 |
| 30% | 39.6% | 62.4% | 16.08 | 34 | 67 | 0 |

Para reproduzir, execute `python -m scripts.simular_entrevistas` na raiz do projeto. Use `--sem-relatorio` para consultar o resumo no terminal.
