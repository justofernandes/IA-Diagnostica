# Precisão do detector de sintomas

O detector de `scripts/sintomas_facto.py` procura os 27 sintomas nos relatos do FACTO por expressões regulares. Esta página compara o detector com a anotação manual (`data/raw/anotacoes_piloto.csv`) nos 140 relatos anotados. A tabela completa está em [`resultados/precisao_detector.csv`](resultados/precisao_detector.csv), gerada por `scripts/medir_detector.py`.

A medição foi feita **antes de qualquer ajuste dos padrões**. Ajustar os padrões com estes mesmos relatos e medir de novo daria um resultado otimista, então este é o valor de referência.

## Resultado geral

| Medida | Valor |
| --- | ---: |
| Precisão (todos os sintomas juntos) | 0,83 |
| Revocação (todos os sintomas juntos) | 0,80 |
| Relatos sem nenhum sintoma na anotação manual | 13 de 140 |
| Relatos sem nenhum sintoma no detector | 25 de 140 |

A anotação manual encontra mais sintomas por relato do que o detector.

## Sintomas mais fracos

| Sintoma | Anotados | Detectados | O que acontece |
| --- | ---: | ---: | --- |
| `wifi_nao_conecta` | 7 | 2 | Revocação 0,29: os relatos usam muitas formas de dizer que o Wi-Fi não funciona. |
| `sistema_nao_carrega` | 6 | 2 | Revocação 0,33. |
| `erro_ao_salvar` | 3 | 1 | Revocação 0,33. |
| `conectado_sem_internet` | 1 | 0 | O detector não encontrou o único caso. |
| `ventoinha_barulhenta` | 4 | 5 | Precisão 0,40: três falsos positivos, em relatos de "não liga". |

## Como ler

- A anotação manual marca o que está presente, e o que ela não marca fica **desconhecido**, não ausente. Um falso positivo do detector pode ser um sintoma que o anotador deixou passar.
- Sintomas com poucos casos anotados (um ou dois) têm taxas instáveis.
- Quem treina com a base ampla (`base_ampla.csv`) usa esses sintomas detectados em 701 dos 841 casos, então os erros acima entram no treino.
