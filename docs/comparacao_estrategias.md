# Comparação de estratégias de pergunta

Gerado por `scripts/comparar_estrategias.py`. Os números mudam se a base ou o modelo mudarem.

## O que foi comparado

O mesmo modelo (`BernoulliNB`, `alpha=1`, treinado só com o treino da base ampla) e os mesmos 101 relatos reais de teste, anotados à mão. A única diferença é **como o agente escolhe a próxima pergunta**:

- **Maior ganho de informação:** o agente do projeto. Escolhe a pergunta que mais reduz a entropia sobre as falhas.
- **Aleatória:** sorteia entre as perguntas que ainda não foram feitas. Média de 20 sorteios, com o desvio entre parênteses.
- **Ordem fixa:** segue a ordem das colunas do CSV, como um formulário comum.

Os dois cenários abaixo diferem só na resposta dada ao sintoma que o relato não cita.

## Sintoma não citado vale **não** (convenção do simulador principal)

### Com orçamento fixo de perguntas

A entrevista para depois de k perguntas, sem parar por confiança.

| Estratégia | 3 perguntas | 5 perguntas | 8 perguntas | 10 perguntas | 15 perguntas |
| --- | ---: | ---: | ---: | ---: | ---: |
| Maior ganho de informação | 14.9% | 20.8% | 32.7% | 37.6% | 46.5% |
| Aleatória | 14.6% (±3.0) | 17.7% (±3.8) | 22.1% (±3.1) | 27.5% (±4.0) | 36.4% (±3.2) |
| Ordem fixa | 12.9% | 12.9% | 15.8% | 18.8% | 31.7% |

### Com os parâmetros padrão (τ = 0,5, Δ = 0,1, n_max = 20)

| Estratégia | Acurácia | Top 3 | Perguntas por entrevista |
| --- | ---: | ---: | ---: |
| Maior ganho de informação | 55.4% | 78.2% | 14.1 |
| Aleatória | 45.1% (±3.2) | 67.9% (±3.8) | 17.2 |
| Ordem fixa | 46.5% | 78.2% | 18.8 |

## Sintoma não citado vale **não sei** (cenário mais difícil)

### Com orçamento fixo de perguntas

A entrevista para depois de k perguntas, sem parar por confiança.

| Estratégia | 3 perguntas | 5 perguntas | 8 perguntas | 10 perguntas | 15 perguntas |
| --- | ---: | ---: | ---: | ---: | ---: |
| Maior ganho de informação | 14.9% | 20.8% | 32.7% | 37.6% | 46.5% |
| Aleatória | 13.9% (±2.7) | 16.9% (±3.0) | 21.1% (±3.0) | 26.4% (±3.7) | 34.1% (±2.6) |
| Ordem fixa | 8.9% | 8.9% | 11.9% | 15.8% | 24.8% |

### Com os parâmetros padrão (τ = 0,5, Δ = 0,1, n_max = 20)

| Estratégia | Acurácia | Top 3 | Perguntas por entrevista |
| --- | ---: | ---: | ---: |
| Maior ganho de informação | 53.5% | 73.3% | 16.0 |
| Aleatória | 41.4% (±4.1) | 65.0% (±2.8) | 17.9 |
| Ordem fixa | 40.6% | 65.3% | 18.2 |

## Como ler

- A pergunta que importa é quanto cada estratégia acerta **com o mesmo número de perguntas**. Se o agente escolhe melhor, ele chega antes a uma acurácia alta.
- Com 101 casos, diferenças de 2 a 3 pontos entre estratégias são ruído (o IC 95% de uma acurácia de 55% com 101 casos vai de cerca de 45% a 64%). Só diferenças maiores devem ser lidas como efeito da estratégia.
- Todas as estratégias usam o mesmo modelo, então o teto de acerto é o mesmo. A estratégia muda o caminho, não o conhecimento do modelo (ver limitações em [relatorio.md](relatorio.md)).
- Na interface, a mesma troca está no menu lateral, em **Estratégia de perguntas**, e dá para demonstrar ao vivo.
