# Modelagem do agente

Este documento descreve o agente pela modelagem PEAS e classifica sua arquitetura. O funcionamento detalhado do motor está no [README](../README.md) e o formato das sessões está em [historico_entrevista.md](historico_entrevista.md).

## PEAS

| Componente | Descrição |
| --- | --- |
| **Medida de desempenho** | Acerto da primeira hipótese, acerto no top 3 e número médio de perguntas por sessão. Um bom agente acerta a falha fazendo poucas perguntas. |
| **Ambiente** | Um usuário com um computador que apresenta uma das nove falhas do projeto. O agente não vê o equipamento e conhece a situação apenas pelas respostas. |
| **Atuadores** | Fazer a próxima pergunta, apresentar o diagnóstico (a hipótese líder ou até três hipóteses) e exibir o histórico do raciocínio no painel. |
| **Sensores** | As respostas do usuário: sim, não ou não sei. |

As falhas e as 28 perguntas estão definidas no [dicionário de dados](dicionario_dados.md).

## Propriedades do ambiente

| Propriedade | Classificação | Motivo |
| --- | --- | --- |
| Observabilidade | Parcialmente observável | A falha real fica oculta. O agente só recebe as respostas. |
| Determinismo | Estocástico | Um mesmo sintoma aparece em várias falhas, e o usuário pode responder errado ou não saber. |
| Episódios | Sequencial | Cada resposta muda as probabilidades e influencia a escolha da próxima pergunta. |
| Dinâmica | Estático | A falha não muda durante a entrevista. |
| Estados e ações | Discreto | O número de perguntas, respostas e falhas é finito. |
| Agentes | Agente único | Só o agente decide. O usuário faz parte do ambiente. |

## Arquitetura

O agente é **baseado em modelo**: mantém um estado de crença, que é a distribuição de probabilidade sobre as falhas, e o atualiza a cada resposta com Naive Bayes (`BernoulliNB`). Uma resposta **não sei** fica no histórico, mas não altera esse estado.

Na escolha da pergunta, ele age como um agente **baseado em utilidade**. A utilidade de cada pergunta é o ganho de informação esperado, ou seja, quanto ela deve reduzir a incerteza sobre a falha, medido em bits.

O ciclo de cada rodada é:

1. Calcular o ganho de informação de cada sintoma ainda não perguntado.
2. Fazer a pergunta de maior ganho.
3. Receber a resposta e atualizar as probabilidades.
4. Verificar as condições de parada descritas em [historico_entrevista.md](historico_entrevista.md#quando-a-entrevista-termina).
