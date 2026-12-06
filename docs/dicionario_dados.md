# Dicionário de dados

Cada linha do CSV representa um caso de diagnóstico. O arquivo tem cabeçalho, usa vírgulas como separador e é salvo em UTF-8. A coluna `falha` registra o rótulo do caso. Cada coluna de sintoma corresponde a uma pergunta que o agente pode fazer ao usuário.

## Campos do CSV de exemplo

| Coluna                     | Valores de exemplo                            | Significado                                                            |
| -------------------------- | --------------------------------------------- | ---------------------------------------------------------------------- |
| `falha`                    | `superaquecimento`, `falha_ram`, `falha_rede` | Falha associada ao caso. É a coluna-alvo do modelo.                    |
| `desliga_em_tarefa_pesada` | `0` ou `1`                                    | O computador costuma desligar durante jogos ou outras tarefas pesadas? |
| `bipes_ao_ligar`           | `0` ou `1`                                    | O computador emite bipes incomuns ao ligar?                            |
| `conexao_cai`              | `0` ou `1`                                    | A conexão com a rede cai repetidamente durante o uso?                  |

O [CSV de exemplo](../data/processed/dataset_exemplo.csv) contém seis casos fictícios e usa só três falhas e três sintomas, para demonstrar o formato. As falhas e os sintomas da base real estão definidos nas seções abaixo.

## Conversão de relatos e valores desconhecidos

| Registro na conversão | Significado                                  | Resposta equivalente na entrevista |
| --------------------- | -------------------------------------------- | ---------------------------------- |
| `1`                   | Há evidência de que o sintoma está presente. | **Sim**                            |
| `0`                   | Há evidência de que o sintoma está ausente.  | **Não**                            |
| Campo vazio           | O relato deixou o sintoma em aberto.         | **Não sei**                        |

Por exemplo, se o relato diz apenas que o computador desliga durante jogos, `desliga_em_tarefa_pesada` recebe `1` e `bipes_ao_ligar` fica vazio. Na amostra piloto, a equipe registrará quantas respostas são conhecidas para cada pergunta, a origem dos relatos e como os rótulos de origem foram associados às falhas do projeto.

Na base principal (`data/processed/dataset.csv`), os campos vazios representam sintomas desconhecidos ou não mencionados no relato. Esses valores são preservados para não confundir falta de informação com ausência do sintoma.

Para gerar as bases de treinamento (`data/processed/dataset_treino.csv` e `base_ampla_treino.csv`), os campos vazios são convertidos para `0`, conforme a implementação atual do script de preparação. Assim, durante o treinamento, informações desconhecidas são tratadas como sintomas ausentes. Essa é uma simplificação da preparação dos dados e pode introduzir viés no modelo.

A procedência de cada caso é registrada separadamente em `data/raw/procedencia.csv`, incluindo a origem do relato e a identificação de casos sintéticos. Os identificadores não são utilizados como características do modelo.

### Base ampla (FACTO completo)

A base de `dataset.csv` tem 140 casos, o que é pouco para estimar 27 frequências de sintoma por falha. O script `scripts/montar_base.py` gera uma base maior, com os relatos úteis do FACTO (841, depois de retirar os 12 descartes por ruído de rótulo):

| Arquivo | Conteúdo |
| --- | --- |
| `data/processed/base_ampla.csv` | `falha` e os 27 sintomas, com vazio para desconhecido. |
| `data/processed/base_ampla_treino.csv` | Mesma tabela com vazio convertido para `0`, o formato do treino. |
| `data/processed/base_ampla_meta.csv` | Uma linha por caso, na mesma ordem: `id_caso`, `id_origem`, `fonte_facto`, `tipo` e `origem_sintomas`. |

Os sintomas vêm de duas origens, registradas em `origem_sintomas`:

- **manual:** os 140 relatos de `anotacoes_piloto.csv`, com `presentes` = 1 e `ausentes` = 0.
- **automatico:** os demais relatos, pelos padrões de `scripts/sintomas_facto.py`. O sintoma citado vale 1 e o não citado fica desconhecido, porque não citar não confirma ausência. A busca por palavras tem falsos positivos e falsos negativos, e a anotação manual é a referência de qualidade.

Nenhum desses arquivos contém o texto dos relatos, só os identificadores (`id_origem`) do FACTO. A coluna `tipo` separa casos reais (`survey`, `forums`) de sintéticos do FACTO e de casos escritos pela equipe, para a avaliação usar só casos reais.

## Falhas do projeto

São oito falhas, todas de hardware ou rede (escopo decidido pelo grupo; ver [análise piloto](analise_piloto_facto.md)). O nome é o valor da coluna `falha` e usa `snake_case`, sem acentos. `falha_ram`, `falha_rede` e `superaquecimento` já apareciam no CSV de exemplo e foram mantidas.

| Falha                 | Descrição                                                                                 |
| --------------------- | ----------------------------------------------------------------------------------------- |
| `falha_ram`           | Módulo de memória RAM com defeito ou insuficiente para o uso.                             |
| `falha_armazenamento` | HD ou SSD com defeito, setores ruins ou desempenho de leitura e escrita degradado.        |
| `superaquecimento`    | Processador esquentando demais por ventoinha, dissipador ou pasta térmica com problema.   |
| `falha_placa_video`   | Placa de vídeo com defeito, gerando falhas de imagem ou travando em jogos e renderização. |
| `falha_bateria`       | Bateria do notebook que não carrega, descarrega rápido ou não sustenta o equipamento.     |
| `falha_audio`         | Saída de som ou microfone sem funcionar por defeito de hardware de áudio.                 |
| `falha_rede`          | Adaptador de rede ou Wi-Fi que não conecta, cai ou não dá acesso à internet.              |
| `falha_placa_mae`     | Placa-mãe com defeito, afetando energia, portas USB ou relógio da BIOS.                   |

## Sintomas e perguntas

São 27 sintomas, cada um com uma pergunta de sim ou não que o usuário consegue responder sem abrir o computador nem usar ferramentas, e com uma só ideia por pergunta. A lista fica em [`data/processed/perguntas.csv`](../data/processed/perguntas.csv), com as colunas `sintoma,pergunta`. **Os valores da coluna `sintoma` são os nomes das colunas da base de casos.** O modelo e a interface leem os nomes e os textos desse arquivo, então qualquer mudança passa por ele.

| Sintoma                     | Pergunta                                                                      |
| --------------------------- | ----------------------------------------------------------------------------- |
| `nao_liga`                  | O computador não dá nenhum sinal de vida quando você aperta o botão de ligar? |
| `bipes_ao_ligar`            | O computador emite bipes incomuns ao ligar?                                   |
| `desliga_sozinho`           | O computador desliga sozinho mesmo em uso leve, como navegar na internet?     |
| `desliga_em_tarefa_pesada`  | O computador desliga sozinho durante jogos ou programas pesados?              |
| `trava_com_frequencia`      | A tela do computador congela com frequência?                                  |
| `lento_geral`               | O computador está lento no uso do dia a dia?                                  |
| `tela_azul`                 | Aparece tela azul de erro com frequência?                                     |
| `aviso_pouca_memoria`       | Aparece aviso de pouca memória (RAM) disponível?                              |
| `esquenta_muito`            | O computador esquenta demais?                                                 |
| `ventoinha_barulhenta`      | A ventoinha do computador faz barulho alto?                                   |
| `erro_ao_salvar`            | Aparecem erros ao salvar arquivos?                                            |
| `copia_lenta`               | Copiar arquivos está muito mais lento que o normal?                           |
| `disco_nao_aparece`         | O HD ou SSD não aparece no computador?                                        |
| `imagem_com_defeitos`       | Aparecem manchas ou distorções estranhas na imagem?                           |
| `imagem_pisca`              | A imagem da tela pisca sozinha?                                               |
| `jogos_fps_baixo`           | Os jogos estão com FPS muito baixo?                                           |
| `bateria_descarrega_rapido` | A bateria do notebook descarrega muito rápido?                                |
| `so_funciona_na_tomada`     | O notebook só funciona ligado na tomada?                                      |
| `bateria_nao_carrega`       | A bateria não carrega mesmo com o carregador ligado?                          |
| `sem_som`                   | O computador não emite nenhum som?                                            |
| `microfone_nao_funciona`    | O microfone não funciona?                                                     |
| `wifi_nao_conecta`          | O computador não consegue conectar ao Wi-Fi?                                  |
| `conexao_cai`               | A conexão com a rede cai repetidamente durante o uso?                         |
| `conectado_sem_internet`    | O computador diz que está conectado, mas nenhum site abre?                    |
| `usb_nao_reconhece`         | Alguma porta USB não reconhece dispositivos?                                  |
| `data_hora_errada`          | A data e a hora ficam erradas depois que o computador é desligado?            |
| `sistema_nao_carrega`       | O sistema operacional não termina de carregar quando o computador liga?       |

## Falha × sintoma esperado

A matriz completa, com `1` para o sintoma que se espera encontrar na falha e `0` para o que não se espera, está em [`data/processed/falha_sintoma_esperado.csv`](../data/processed/falha_sintoma_esperado.csv). Ela vem do conhecimento de domínio e da frequência de termos nos relatos do FACTO, e **ainda não é medida na base final**. O resumo abaixo lista, para cada falha, os sintomas esperados.

| Falha                 | Sintomas esperados                                                                                                             |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| `falha_ram`           | `bipes_ao_ligar`, `trava_com_frequencia`, `lento_geral`, `tela_azul`, `aviso_pouca_memoria`                                    |
| `falha_armazenamento` | `trava_com_frequencia`, `lento_geral`, `erro_ao_salvar`, `copia_lenta`, `disco_nao_aparece`, `sistema_nao_carrega`             |
| `superaquecimento`    | `desliga_em_tarefa_pesada`, `trava_com_frequencia`, `lento_geral`, `esquenta_muito`, `ventoinha_barulhenta`, `jogos_fps_baixo` |
| `falha_placa_video`   | `desliga_em_tarefa_pesada`, `trava_com_frequencia`, `imagem_com_defeitos`, `imagem_pisca`, `jogos_fps_baixo`                   |
| `falha_bateria`       | `desliga_sozinho`, `bateria_descarrega_rapido`, `so_funciona_na_tomada`, `bateria_nao_carrega`                                 |
| `falha_audio`         | `sem_som`, `microfone_nao_funciona`                                                                                            |
| `falha_rede`          | `wifi_nao_conecta`, `conexao_cai`, `conectado_sem_internet`                                                                    |
| `falha_placa_mae`     | `nao_liga`, `desliga_sozinho`, `usb_nao_reconhece`, `data_hora_errada`                                                         |

Nenhum par de falhas tem o mesmo padrão. Os pares mais próximos são `falha_audio` e `falha_rede`, e `superaquecimento` e `falha_placa_video`, que diferem em 5 sintomas. Os pares seguintes diferem em 6 ou mais. Para repetir a conferência depois de qualquer mudança nos arquivos, rode `python scripts/verificar_falhas_sintomas.py`. O script também confirma que os nomes de `perguntas.csv` e da matriz são os mesmos.

`trava_com_frequencia` e `lento_geral` aparecem em várias falhas e sozinhos não separam nada. Eles só ajudam em combinação com sintomas mais específicos, como `esquenta_muito` ou `erro_ao_salvar`.

## Origem dos rótulos

Os relatos do [FACTO](https://github.com/malu-maia/FACTO) têm oito rótulos de componente. Cada um vira uma falha do projeto, conforme a tabela. Como o escopo é hardware e rede, as oito falhas correspondem aos oito rótulos, sem sobra.

| Rótulo no FACTO    | Falha do projeto      | Observação                                                                                                                                      |
| ------------------ | --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `Memory`           | `falha_ram`           | Muitos relatos falam só de lentidão.                                                                                                            |
| `Storage`          | `falha_armazenamento` | Inclui lentidão geral e erros ao salvar.                                                                                                        |
| `CPU/FAN/Heatsink` | `superaquecimento`    | Parte dos relatos fala só de lentidão e travamentos, sem citar calor.                                                                           |
| `Video Card`       | `falha_placa_video`   | Relatos de jogos aparecem com frequência.                                                                                                       |
| `Battery`          | `falha_bateria`       | Só faz sentido para notebooks.                                                                                                                  |
| `Audio`            | `falha_audio`         | Inclui relatos de microfone e de fone de ouvido.                                                                                                |
| `Network`          | `falha_rede`          | Relatos de Wi-Fi são a maioria.                                                                                                                 |
| `Motherboard`      | `falha_placa_mae`     | Mistura USB, relógio, falta de energia e periféricos. Relatos de teclado ou mouse e de módulo de RAM não reconhecido exigem revisão na amostra. |

O FACTO usa a coluna `label` para o rótulo e a coluna `source` (`survey`, `forums` ou `synthetic`) para a procedência. Ao preparar a base, `source` vai para `data/raw/` junto com o texto original do relato, para registrar a procedência de cada caso.
