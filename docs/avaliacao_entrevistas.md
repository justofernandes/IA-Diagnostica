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

Das 18 combinações, foi escolhida `tau=0.5`, `delta=0.1` e `n_max=20`. A escolha aceita até 1 ponto percentual a menos que a maior acurácia média dos três cenários e, dentro dessa margem, prefere a combinação com menos perguntas. Um agente que pergunta quase todos os 27 sintomas não é prático, e a diferença de acerto é pequena.

A combinação de maior acurácia (`tau=0.8`, `delta=0.1`, `n_max=27`) tem 54.5% e faz 22.0 perguntas em média. A escolhida perde 0.5 pontos percentuais e economiza 9.0 perguntas por entrevista.

![Curva de acurácia e média de perguntas por cenário na validação](figuras/curva_entrevistas.png)

A linha liga as combinações que aumentam a acurácia ao fazer mais perguntas. O losango marca a combinação escolhida.

As 12 combinações de maior acurácia, mais a escolhida:

| Tau | Delta | Limite | Acurácia média | Top 3 médio | Média de perguntas | |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 0.8 | 0.1 | 27 | 54.5% | 74.0% | 22.03 |  |
| 0.8 | 0.2 | 27 | 54.5% | 74.0% | 22.03 |  |
| 0.5 | 0.1 | 27 | 54.3% | 73.6% | 16.81 |  |
| 0.5 | 0.2 | 27 | 54.3% | 73.6% | 16.81 |  |
| 0.65 | 0.1 | 27 | 54.3% | 73.6% | 18.85 |  |
| 0.65 | 0.2 | 27 | 54.3% | 73.6% | 18.85 |  |
| 0.8 | 0.1 | 20 | 54.1% | 74.1% | 16.60 |  |
| 0.8 | 0.2 | 20 | 54.1% | 74.1% | 16.60 |  |
| 0.5 | 0.1 | 20 | 54.0% | 73.6% | 13.04 | escolhida |
| 0.5 | 0.2 | 20 | 54.0% | 73.6% | 13.04 |  |
| 0.65 | 0.1 | 20 | 54.0% | 73.6% | 14.24 |  |
| 0.65 | 0.2 | 20 | 54.0% | 73.6% | 14.24 |  |

### Resultados da combinação escolhida na validação

| Não sei adicional | Acurácia | Top 3 | Média de perguntas | Confiança | Limite | Sem perguntas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 57.4% | 75.4% | 11.96 | 396 | 344 | 0 |
| 10% | 54.9% | 73.5% | 12.64 | 361 | 379 | 0 |
| 30% | 49.6% | 71.9% | 14.53 | 262 | 478 | 0 |

A grade não inclui `tau` abaixo de 0,5. Um valor menor deixaria o agente encerrar a entrevista com uma hipótese menos provável do que todas as outras juntas, o que não é um diagnóstico confiável para apresentar.

## Teste final

O modelo foi ajustado com todo o treino. O teste foi avaliado com os parâmetros definidos na validação.

| Não sei adicional | Acurácia | Top 3 | Média de perguntas | Confiança | Limite | Sem perguntas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 55.4% | 78.2% | 14.15 | 50 | 51 | 0 |
| 10% | 48.5% | 74.3% | 14.92 | 42 | 59 | 0 |
| 30% | 42.6% | 66.3% | 15.61 | 36 | 65 | 0 |

## Sensibilidade: sintoma não citado vira Não sei

Aqui o usuário simulado só responde o que o relato citou ou a anotação marcou como ausente, e diz **Não sei** ao resto. É um cenário pessimista, porque o relato quase nunca traz respostas negativas. Foram usados o mesmo modelo e os mesmos parâmetros escolhidos, sem ajuste para este cenário.

| Não sei adicional | Acurácia | Top 3 | Média de perguntas | Confiança | Limite | Sem perguntas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 53.5% | 73.3% | 15.96 | 32 | 69 | 0 |
| 10% | 47.5% | 67.3% | 16.19 | 30 | 71 | 0 |
| 30% | 39.6% | 62.4% | 17.06 | 24 | 77 | 0 |

Para reproduzir, execute `python -m scripts.simular_entrevistas` na raiz do projeto. Use `--sem-relatorio` para consultar o resumo no terminal.
