# Análise piloto do FACTO

Este documento registra a amostra piloto da issue #7: o que o [FACTO Dataset](https://github.com/malu-maia/FACTO) tem, quanto dele serve ao agente e qual fonte a equipe vai usar. Os números vêm de `scripts/amostra_facto.py`, que pode ser executado de novo.

**Situação:** concluída. Escopo, licença, fonte e tratamento dos sintomas não citados foram decididos em 30/11/2026.

## Procedência

O FACTO reúne relatos de usuários sobre componentes de computador com defeito. Referência: Silva, M. L. M. et al. *FACTO Dataset: A Dataset of User Reports for Faulty Computer Components*. Dataset Showcase Workshop (DSW), SBC, 2024, p. 91-102.

| Fonte no FACTO | Relatos | Como foi obtida (segundo o artigo) |
| --- | ---: | --- |
| `survey` | 246 | Profissionais de TI escreveram relatos de falhas recorrentes. |
| `forums` | 95 | Coleta no fórum Adrenaline, filtrada manualmente por um profissional. |
| `synthetic` | 512 | Texto gerado por um LLM aberto (Yi-34B) a partir de registros não textuais de técnicos de um fabricante. |

O arquivo `FACTO.csv` usa `;` como separador, termina as linhas com CRLF e tem aspas soltas, então `pd.read_csv` com as opções padrão falha. A função `carregar_facto` trata isso. Os relatos estão em inglês e cada um tem um único rótulo de componente.

**Licença:** o repositório do FACTO não traz arquivo de licença, só o README, o CSV e o artigo, que o descreve como público. Como o trabalho é acadêmico, a equipe decidiu versionar apenas a amostra piloto de 96 relatos, que guarda a procedência de cada caso (`id_origem`, `fonte`, `rotulo_origem`). O `FACTO.csv` completo fica fora do repositório e é usado só localmente. A fonte deve ser citada em qualquer texto do projeto.

## Método

1. **Amostra.** Foram sorteados 4 relatos de cada combinação de rótulo e fonte (8 rótulos × 3 fontes × 4 = 96 relatos), com semente 42. A amostra é equilibrada de propósito: no FACTO, 60% dos relatos são sintéticos, e uma amostra proporcional deixaria os relatos reais quase sem peso.
2. **Sintomas candidatos.** Usamos 21 sintomas provisórios, só para medir cobertura. A lista definitiva de perguntas e colunas é a issue #8.
3. **Contagem.** Um relato "cita" o sintoma se contém alguma palavra do padrão correspondente (`SINTOMAS_CANDIDATOS` no script). Citar vale como evidência de presença (`1`).

**Limitação da contagem:** é uma busca por palavras, não uma leitura. Há falsos positivos (por exemplo, "tried restarting" conta como `desliga_sozinho`) e falsos negativos (sinônimos que os padrões não preveem). Os números servem para comparar sintomas e fontes, não como medida exata. A amostra piloto (`data/raw/facto_amostra_piloto.csv`) traz a coluna `sintomas_auto` para a equipe conferir à mão.

## Resultados

### Rótulos de origem

| Rótulo de origem | Total | Reais | Sintéticos | Observação |
| --- | ---: | ---: | ---: | --- |
| Motherboard | 221 | 47 | 174 | Rótulo amplo: mistura não liga, portas USB, periféricos e Wi-Fi. |
| Battery | 161 | 43 | 118 | Sintomas mais citados: descarga rápida (42% dos relatos) e não carrega (25%). |
| Audio | 91 | 41 | 50 | Sintomas mais citados: sem som (34%) e problema no microfone (19%). |
| Storage | 90 | 48 | 42 | Inclui relatos de login (`unknown_user`) e tela azul que não são claramente de disco. |
| CPU/FAN/Heatsink | 83 | 39 | 44 | Mistura ruído, superaquecimento e lentidão; há relatos com ruído vindo dos alto-falantes. |
| Video Card | 81 | 51 | 30 | Sintomas mais citados: artefatos na tela e queda de quadros (18,5% cada). |
| Network | 77 | 33 | 44 | Sintomas mais citados: rede cai (77%) e sem internet (57%); Bluetooth quase não aparece (3 relatos no FACTO). |
| Memory | 49 | 39 | 10 | Poucos casos (49), a maior parte de relatos reais (39). |

### Cobertura dos sintomas candidatos

| Sintoma candidato | Amostra (de 96) | FACTO (de 853) | % nos reais | % nos sintéticos | Classe mais associada |
| --- | ---: | ---: | ---: | ---: | --- |
| `desliga_sozinho` | 8 | 158 | 7,3 | 26,0 | Network (40,3%) |
| `nao_liga` | 8 | 112 | 3,2 | 19,7 | Motherboard (39,4%) |
| `bateria_descarrega_rapido` | 3 | 71 | 3,2 | 11,7 | Battery (42,2%) |
| `rede_cai` | 9 | 62 | 5,6 | 8,4 | Network (76,6%) |
| `ruido_estranho` | 7 | 55 | 1,8 | 9,6 | CPU/FAN/Heatsink (38,6%) |
| `lentidao` | 5 | 49 | 7,0 | 4,9 | Memory (26,5%) |
| `sem_som` | 3 | 49 | 3,8 | 7,0 | Audio (34,1%) |
| `sem_internet` | 1 | 46 | 4,7 | 5,9 | Network (57,1%) |
| `periferico_nao_reconhecido` | 3 | 45 | 7,0 | 4,1 | Motherboard (17,6%) |
| `bateria_nao_carrega` | 3 | 43 | 1,2 | 7,6 | Battery (24,8%) |
| `travamentos` | 5 | 41 | 6,2 | 3,9 | Memory (14,3%) |
| `superaquecimento` | 3 | 29 | 3,2 | 3,5 | CPU/FAN/Heatsink (28,9%) |
| `queda_de_quadros` | 4 | 28 | 7,0 | 0,8 | Video Card (18,5%) |
| `problema_disco` | 3 | 24 | 5,6 | 1,0 | Storage (23,3%) |
| `tela_artefatos` | 1 | 24 | 2,9 | 2,7 | Video Card (18,5%) |
| `tela_preta` | 4 | 23 | 2,1 | 3,1 | Motherboard (6,3%) |
| `microfone_falha` | 2 | 19 | 2,3 | 2,1 | Audio (18,7%) |
| `bipes_ao_ligar` | 1 | 17 | 1,2 | 2,5 | Memory (6,1%) |
| `tela_azul` | 4 | 16 | 3,8 | 0,6 | Memory (10,2%) |
| `erro_de_memoria` | 1 | 12 | 3,2 | 0,2 | Memory (20,4%) |
| `erro_de_login` | 2 | 11 | 0,0 | 2,1 | Storage (11,1%) |

A coluna "Classe mais associada" mostra a classe em que o sintoma aparece com mais frequência (percentual dos relatos daquela classe). Os arquivos completos estão em `data/raw/facto_cobertura_piloto.csv`.

### O que a amostra mostra

- **Cada relato responde poucas perguntas.** Na amostra, a média é de 0,83 sintoma candidato por relato, e 31 dos 96 relatos (32%) não citam nenhum. No FACTO completo, a média é 1,09 e 170 de 853 relatos (20%) não citam nenhum.
- **Relatos reais e sintéticos são bem diferentes.** O relato real tem mediana de 8 palavras; o sintético, 47. Entre os reais, 30% não citam nenhum sintoma candidato (13% entre os sintéticos). As frequências também mudam muito: `desliga_sozinho` aparece em 7,3% dos reais e em 26,0% dos sintéticos, e `nao_liga` em 3,2% e 19,7%.
- **Os sintéticos se repetem.** 55 dos 512 começam com o mesmo trecho de 60 caracteres. Como as estimativas de um `BernoulliNB` dependem dessas frequências, treinar só com sintéticos tende a ensinar ao modelo o estilo do gerador, e não o das pessoas.
- **Evidência de ausência é rara.** Só 12 dos 853 relatos (1,4%) trazem uma negação explícita de sintoma pelos padrões simples usados (por exemplo, "No beeps"), e nenhum na amostra. Relatos de falha descrevem o que acontece, não o que deixou de acontecer.
- **Alguns sintomas têm base pequena.** `bipes_ao_ligar`, `erro_de_login`, `microfone_falha`, `erro_de_memoria` e `tela_azul` aparecem em menos de 2,5% dos relatos do FACTO.

### Rótulos que merecem atenção

Alguns exemplos vistos na amostra: um relato de ruído elétrico vindo dos alto-falantes rotulado como CPU/FAN/Heatsink; relatos de login com `unknown_user` rotulados como Storage (4 casos); um relato de Wi-Fi sem funcionar rotulado como Motherboard. São poucos casos, mas indicam ruído de rótulo que a equipe deve considerar na avaliação. Motherboard (221 relatos) e CPU/FAN/Heatsink são rótulos amplos, que agrupam falhas com sintomas bem diferentes.

## Escopo

O README define o escopo como falhas de **hardware, sistema operacional e rede**, mas o FACTO não tem classe de sistema operacional. A equipe decidiu **reduzir, por enquanto, o escopo a hardware e rede**, que é o que o FACTO cobre. Os poucos relatos de sistema (login, tela azul) ficam espalhados em Storage e Memory e entram como sintomas dessas classes, não como uma classe própria.

O README, o dicionário de dados e o relatório foram ajustados para essa decisão: são oito falhas, uma por rótulo do FACTO, e 27 sintomas. A pergunta sobre atualização ou instalação de programa (`problema_apos_atualizacao`), que só indicava sistema operacional, saiu da lista.

## Associação dos rótulos às falhas do projeto

Com o escopo em hardware e rede, os 8 rótulos de origem do FACTO (Audio, Battery, CPU/FAN/Heatsink, Memory, Motherboard, Network, Storage e Video Card) ficam dentro do escopo. Os nomes das falhas no CSV do projeto e a decisão de manter, dividir ou unir rótulos amplos (Motherboard e CPU/FAN/Heatsink) pertencem à issue #8.

## Fonte adotada

A equipe adotou a opção de **adaptar o FACTO como base de partida e complementar com casos escritos pela equipe**, uma das três previstas no README (adaptar, complementar ou usar só como referência). Os motivos são os acima: o FACTO tem rótulos e relatos úteis, mas cobertura baixa por relato e poucos casos reais.

Regras adotadas:

- guardar a fonte de cada caso para poder avaliar o modelo **só com casos reais** e não inflar as métricas;
- usar os relatos como referência para definir as perguntas da issue #8, e não como linhas de treino diretas, já que cada relato responde poucas perguntas;
- definir como os sintomas não citados entram no treino (ver a seção seguinte).

## Valores desconhecidos

O [dicionário de dados](dicionario_dados.md) diz que campo vazio equivale a **Não sei**, e `src/modelo.py` recusa qualquer campo vazio no treino. A equipe propôs que o modelo ignore atributos desconhecidos: presença entra como presença, ausência como ausência, e o desconhecido sai do cálculo (marginalização). Isso separa dois momentos, e a conclusão é diferente em cada um.

**Na entrevista, a proposta está correta.** Com a independência condicional do Naive Bayes, marginalizar um sintoma desconhecido equivale a remover o seu fator da probabilidade. É o que o histórico da sessão já prevê: com `nao_sei`, `depois` é igual a `antes`.

**No treino, ela não funciona com relatos de texto.** Um relato só informa o que aconteceu, não o que deixou de acontecer: apenas 12 dos 853 relatos trazem uma negação explícita. Se "não citado" for tratado como desconhecido no treino, todas as observações conhecidas são presenças (`1`), e a probabilidade estimada de cada sintoma tende a 1 em todas as classes, o que apaga a diferença entre elas. Para conferir, `scripts/comparar_vazios_facto.py` compara três estratégias com validação cruzada de 5 dobras sobre os 853 relatos e os 21 sintomas candidatos:

| Estratégia | Acurácia | F1 macro | Acurácia nos reais | F1 macro nos reais |
| --- | ---: | ---: | ---: | ---: |
| A. Não citado = desconhecido no treino; inferência marginalizando | 0,29 | 0,09 | 0,15 | 0,06 |
| B. Não citado = 0 no treino; inferência com o vetor completo | 0,63 | 0,61 | 0,48 | 0,51 |
| C. Não citado = 0 no treino; inferência marginalizando | 0,63 | 0,60 | 0,48 | 0,51 |

Sempre prever a classe mais comum (Motherboard) dá 0,26 de acurácia, então a estratégia A fica praticamente no nível desse palpite. Os números são indicativos: os sintomas vêm de busca por palavras (ver *Método*), e as dobras misturam relatos reais e sintéticos.

**Regra adotada:** os significados dos valores dependem do contexto.

| Contexto | Representação | Significado |
| --- | --- | --- |
| Treino (CSV processado) | `1` | Sintoma citado no relato |
| Treino (CSV processado) | `0` | Sintoma não relatado (não é ausência confirmada) |
| Entrevista | `sim` (`1`) | Usuário confirma presença |
| Entrevista | `nao` (`0`) | Usuário confirma ausência |
| Entrevista | `nao_sei`, sem valor numérico | Sintoma fora do cálculo |

Consequências para a implementação:

- **O CSV processado tem só `0` e `1`**, como `src/modelo.py` e `validar_dados` exigem. Campos vazios existem apenas nas tabelas intermediárias, e a conversão para a base de treino transforma "não citado" em `0`.
- **O desconhecido não usa valor numérico.** Não pode ser `-1`: o `BernoulliNB` binariza a entrada com limiar 0, e um `-1` vira `0` sem aviso (verificado no código atual). Na entrevista, `nao_sei` é a ausência da chave no dicionário de respostas, como no [formato do histórico](formato_historico.md).
- **A marginalização é feita pelo motor.** Para cada classe, soma-se `class_log_prior_` mais, só para os sintomas respondidos, `feature_log_prob_` (se `sim`) ou `log(1 - exp(feature_log_prob_))` (se `nao`). Com tudo respondido, o resultado coincide com `predict_proba`; sem nenhuma resposta, sobra a probabilidade a priori. `prever_completo` continua útil para testes e lotes.

**Limitação:** como o `0` do treino significa "não relatado", a mesma probabilidade aprendida serve para dois sentidos na entrevista. **Sim** usa a taxa de citação, que subestima a taxa real de presença; **Não** usa 1 menos essa taxa, que superestima a ausência. O modelo fica mais cauteloso com respostas **Não**. A avaliação deve medir esse efeito.

## Como reproduzir

Coloque o `FACTO.csv` em `data/raw/` (ou passe o caminho) e rode, na raiz do projeto:

```powershell
.\.venv\Scripts\python.exe scripts/amostra_facto.py
.\.venv\Scripts\python.exe scripts/amostra_facto.py caminho/para/FACTO.csv --por-grupo 4 --semente 42
```

O script imprime os resumos e grava `data/raw/facto_amostra_piloto.csv` e `data/raw/facto_cobertura_piloto.csv`.

A comparação de estratégias para sintomas não citados roda com:

```powershell
.\.venv\Scripts\python.exe scripts/comparar_vazios_facto.py
```
