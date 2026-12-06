# Avaliação do classificador com casos reais

Gerado por `scripts/avaliar_base_ampla.py`. Os números mudam se a base ou os padrões de sintomas mudarem.

## Como foi feita a avaliação

- **Teste:** 101 relatos reais (survey e forums) com sintomas anotados à mão. Por falha: falha_armazenamento: 14, falha_audio: 10, falha_bateria: 12, falha_placa_mae: 9, falha_placa_video: 14, falha_ram: 14, falha_rede: 12, superaquecimento: 16.
- **Treino:** 740 casos da base ampla (508 sintetico_facto, 232 real). Os sintomas vêm de 701 automatico, 39 manual.
- **Sem vazamento:** nenhum relato de teste está no treino (conferido pelo `id_origem` da meta).
- **Parâmetro:** o `alpha` foi escolhido por validação cruzada estratificada de 5 dobras só no treino, e o teste só foi usado depois disso.
- **Baseline:** `DummyClassifier` que sempre responde a falha mais frequente do treino (falha_placa_mae).
- **Intervalos:** os valores entre parênteses são intervalos de confiança de 95% (Wilson). Com 101 casos, eles são largos.

### Escolha do alpha (validação cruzada no treino)

| alpha | Acurácia na validação |
| ---: | ---: |
| 0.1 | 58,5% |
| 0.5 | 58,8% (escolhido) |
| 1 | 58,0% |
| 2 | 58,2% |

## Resultados

Dois modos de usar o modelo:

- **Ficha completa:** cada sintoma não citado vale `0` (ausente), que é como o modelo foi treinado.
- **Modo entrevista:** só as respostas conhecidas entram (1 = sim, 0 = não), e o resto é **não sei**, como o agente faz na conversa.

| Modo | Casos | Acurácia (IC 95%) | Top 3 |
| --- | ---: | ---: | ---: |
| Baseline (falha mais frequente) | 101 | 8,9% | |
| Ficha completa, todos os casos | 101 | 60,4% (50,6% a 69,4%) | 79,2% |
| Ficha completa, casos que citam algum sintoma | 91 | 64,8% (54,6% a 73,9%) | 83,5% |
| Modo entrevista, todos os casos | 101 | 53,5% (43,8% a 62,9%) | 79,2% |
| Modo entrevista, casos que citam algum sintoma | 91 | 57,1% (46,9% a 66,8%) | 85,7% |

Quando um sintoma não é citado, a ficha completa o trata como ausente, informação que o modelo aprendeu a usar no treino, e o modo entrevista o trata como **não sei**. Por isso os dois modos podem dar resultados diferentes.

10 dos 101 relatos de teste não citam nenhum dos 27 sintomas. Para eles o modelo só tem a probabilidade inicial das falhas, e a acurácia deles é um limite do vocabulário de perguntas, não do classificador.

### Por fonte do relato (ficha completa)

| Fonte | Casos | Acurácia | Top 3 |
| --- | ---: | ---: | ---: |
| forums | 27 | 59,3% | 77,8% |
| survey | 74 | 60,8% | 79,7% |

### Por falha (ficha completa)

| Falha | Precisão | Revocação | F1 | Casos |
| --- | ---: | ---: | ---: | ---: |
| falha_armazenamento | 0.42 | 0.71 | 0.53 | 14 |
| falha_audio | 1.00 | 1.00 | 1.00 | 10 |
| falha_bateria | 1.00 | 0.50 | 0.67 | 12 |
| falha_placa_mae | 0.32 | 1.00 | 0.49 | 9 |
| falha_placa_video | 0.85 | 0.79 | 0.81 | 14 |
| falha_ram | 0.33 | 0.14 | 0.20 | 14 |
| falha_rede | 1.00 | 0.75 | 0.86 | 12 |
| superaquecimento | 0.80 | 0.25 | 0.38 | 16 |
| **Média macro** | 0.71 | 0.64 | 0.62 | 101 |

### Confusões mais frequentes

- falha_ram previsto como falha_armazenamento: 7 caso(s)
- falha_bateria previsto como falha_placa_mae: 5 caso(s)
- falha_ram previsto como falha_placa_mae: 5 caso(s)
- superaquecimento previsto como falha_armazenamento: 4 caso(s)
- superaquecimento previsto como falha_placa_mae: 4 caso(s)

A matriz de confusão completa está em `docs/figuras/matriz_confusao_real.png`.

## Limitações

- **Poucos casos de teste.** Uma falha tem entre 9 e 16 relatos, então a acurácia por falha varia bastante.
- **Sintomas do treino e do teste vêm de métodos diferentes.** O treino tem sintomas detectados por palavras (com erros), e o teste tem anotação manual. O modelo aprende o padrão do detector e é testado no padrão manual, o que pode distorcer a medição, em qualquer direção.
- **Sintomas não citados valem `0` no treino.** É uma simplificação já registrada no dicionário de dados e pode enviesar o modelo.
- **Relatos em inglês.** Os relatos de teste são do FACTO. A avaliação não inclui usuários conversando em português com o agente.
