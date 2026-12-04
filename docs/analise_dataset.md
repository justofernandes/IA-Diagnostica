# Análise da distribuição e qualidade do dataset

Análise realizada sobre `data/processed/dataset.csv`.

## Resumo

| Indicador           |     Resultado |
| ------------------- | ------------: |
| Casos               |           140 |
| Classes             |             8 |
| Sintomas            |            27 |
| Células de sintomas |         3.780 |
| Sim (1)             |           137 |
| Não (0)             |             4 |
| Desconhecidos       | 3.639 (96,3%) |

## Distribuição por classe

| Classe              |   Casos |
| ------------------- | ------: |
| falha_armazenamento |      16 |
| falha_audio         |      15 |
| falha_bateria       |      17 |
| falha_placa_mae     |      17 |
| falha_placa_video   |      17 |
| falha_ram           |      20 |
| falha_rede          |      18 |
| superaquecimento    |      20 |
| **Total**           | **140** |

Todas as classes possuem pelo menos 15 registros.

## Frequência dos sintomas

| Sintoma                   | Sim | Não | Desconhecido |
| ------------------------- | --: | --: | -----------: |
| nao_liga                  |  11 |   2 |          127 |
| bipes_ao_ligar            |   1 |   1 |          138 |
| desliga_sozinho           |   4 |   0 |          136 |
| desliga_em_tarefa_pesada  |   1 |   0 |          139 |
| trava_com_frequencia      |   8 |   0 |          132 |
| lento_geral               |  14 |   0 |          126 |
| tela_azul                 |   7 |   0 |          133 |
| aviso_pouca_memoria       |   1 |   0 |          139 |
| esquenta_muito            |   6 |   0 |          134 |
| ventoinha_barulhenta      |   4 |   0 |          136 |
| erro_ao_salvar            |   3 |   0 |          137 |
| copia_lenta               |   1 |   0 |          139 |
| disco_nao_aparece         |   2 |   0 |          138 |
| imagem_com_defeitos       |   9 |   0 |          131 |
| imagem_pisca              |   1 |   0 |          139 |
| jogos_fps_baixo           |   4 |   0 |          136 |
| bateria_descarrega_rapido |   6 |   0 |          134 |
| so_funciona_na_tomada     |   5 |   0 |          135 |
| bateria_nao_carrega       |   7 |   0 |          133 |
| sem_som                   |  13 |   0 |          127 |
| microfone_nao_funciona    |   3 |   0 |          137 |
| wifi_nao_conecta          |   7 |   0 |          133 |
| conexao_cai               |   6 |   0 |          134 |
| conectado_sem_internet    |   1 |   1 |          138 |
| usb_nao_reconhece         |   5 |   0 |          135 |
| data_hora_errada          |   1 |   0 |          139 |
| sistema_nao_carrega       |   6 |   0 |          134 |

## Problemas e limitações

1. 96,3% das células de sintomas são desconhecidas.
2. Existem apenas quatro respostas negativas confirmadas.
3. Vários sintomas possuem somente um a três registros positivos.
4. Os rótulos herdados do FACTO podem conter ruído.
5. A base mistura relatos reais e sintéticos.
6. O conjunto de 140 casos ainda é pequeno para avaliar a generalização do modelo.

## Conclusão

A distribuição por classe atende ao mínimo definido de 15 casos. Entretanto, a alta proporção de valores desconhecidos e a baixa quantidade de respostas negativas limitam a qualidade informacional da base.

Os dados podem ser utilizados no desenvolvimento inicial, mas os resultados do modelo devem ser interpretados com cautela. Recomenda-se ampliar os casos, registrar ausências confirmadas e revisar manualmente os rótulos.

## Reprodução

Na raiz do projeto:

```bash
python scripts/analisar_dados.py
```

## Figuras da base

Na raiz do projeto, execute `python scripts/gerar_graficos.py data/processed/dataset.csv`. Use o CSV com os campos em branco para preservar os sintomas desconhecidos. As cinco figuras ficam em [figuras](figuras/).

A frequência de um sintoma é a fração de respostas positivas entre as conhecidas. A especificidade usada aqui é log₂(frequência na classe / frequência geral do sintoma). Um valor 1 indica o dobro da frequência geral. Cinza indica falta de observações ou, na especificidade, uma razão sem logaritmo finito. Com poucas negativas confirmadas, frequências próximas de 100% podem representar poucos relatos.

O mapa de coocorrência usa apenas casos em que os dois sintomas têm resposta conhecida. Os denominadores estão em [conhecidos_por_classe.csv](figuras/conhecidos_por_classe.csv) e [pares_conhecidos.csv](figuras/pares_conhecidos.csv). O percentual de desconhecidos usa todos os casos.
