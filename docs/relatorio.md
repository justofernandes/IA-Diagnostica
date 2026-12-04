# Relatório do projeto

Este documento reúne o escopo, a modelagem e os métodos do agente de diagnóstico. O passo a passo de uso está no [README](../README.md). As falhas, os sintomas e o formato da base estão no [dicionário de dados](dicionario_dados.md). O formato das sessões está em [formato_historico.md](formato_historico.md).

**Situação da base de dados:** a base processada foi construída a partir dos relatos do FACTO e de anotações da equipe. Ela contém 140 casos distribuídos entre as oito classes de falha, com 27 características binárias. A procedência dos casos é mantida separadamente para permitir rastrear a origem dos registros. Os casos sintéticos são identificados na documentação de procedência.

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

A divisão usa `data/processed/dataset_treino.csv`, a versão da base em que os campos vazios foram convertidos para `0`. A função `dividir_treino_teste`, em `src/dados.py`, faz a separação.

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

O parâmetro `alpha` do `BernoulliNB` controla esse valor. O exemplo de sessão usa `alpha=1`.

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

### Regra de parada

Depois de cada resposta, o motor verifica, nesta ordem:

| Motivo              | Condição                                                                    | Resultado exibido              |
| ------------------- | --------------------------------------------------------------------------- | ------------------------------ |
| Confiança           | A falha líder tem probabilidade ≥ τ **e** supera a segunda em pelo menos Δ. | A falha líder.                 |
| Limite de perguntas | O número de respostas chegou a n_max.                                       | As três falhas mais prováveis. |
| Sem perguntas       | Todos os sintomas já foram perguntados.                                     | As três falhas mais prováveis. |

Os valores padrão são τ = 0,8, Δ = 0,2 e n_max = 10, e podem ser ajustados na interface.

## Decisões da equipe

| Decisão                                                                | Motivo                                                                                                        |
| ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| Usar Naive Bayes em vez de rede bayesiana.                             | [A PREENCHER]                                                                                                 |
| Implementar tudo em Python, em uma aplicação única com Streamlit.      | Python é obrigatório na disciplina. Streamlit permite montar a interface sem uma API separada.                |
| Usar o FACTO como fonte dos relatos.                                   | [A PREENCHER]                                                                                                 |
| Tratar "não sei" como ausência de evidência.                           | Evita que uma resposta incerta mude o diagnóstico em qualquer direção.                                        |
| Exigir τ e Δ juntos para parar por confiança.                          | Evita encerrar a entrevista quando duas falhas estão próximas, mesmo que a primeira tenha probabilidade alta. |
| Limitar o escopo a hardware e rede, sem classe de sistema operacional. | O FACTO não tem rótulo de sistema operacional, e as oito falhas correspondem aos oito rótulos do FACTO.       |
| Remover casos duplicados antes de dividir treino e teste. | Evita que o teste tenha cópias de casos do treino, o que deixaria a avaliação otimista. |

## Referências

- RUSSELL, Stuart; NORVIG, Peter. _Artificial Intelligence: A Modern Approach_. 4. ed.
- UC Berkeley. CS188: Introduction to Artificial Intelligence.
- Documentação do scikit-learn: `BernoulliNB`.
- FACTO. Disponível em: https://github.com/malu-maia/FACTO
- MYCIN, sistema especialista de diagnóstico médico.
- DXplain, sistema de apoio ao diagnóstico médico.
