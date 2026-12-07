# Histórico da entrevista

Para acompanhar uma sessão, chame `entrevista.historico()`. Dá para consultar o histórico desde a primeira pergunta. Ele vem como um dicionário Python que pode ser salvo em JSON. O motor usa a versão 1. No Streamlit, a tela de resultado mostra o caminho percorrido como um grafo horizontal e, em **Detalhes técnicos da entrevista**, as probabilidades das falhas e a comparação das perguntas candidatas em cada rodada.

Uma forma de ler o histórico é pegar uma rodada e fazer duas perguntas. Por que o agente escolheu esse sintoma? Veja `ganhos`. O que mudou no diagnóstico com a resposta? Compare `antes` e `depois`. Há uma sessão completa, feita com o CSV de exemplo e `alpha=1`, em [sessao_exemplo.json](../data/processed/sessao_exemplo.json).

## O que fica registrado

Esses cinco campos aparecem em toda sessão.

| Campo | Conteúdo |
| --- | --- |
| `versao` | Número da versão do formato. A atual é `1`. |
| `parametros` | Limites usados na entrevista. `tau` é a probabilidade mínima da primeira hipótese e `delta` é a vantagem mínima sobre a segunda. Ambos vão de 0 a 1. `n_max` é o máximo de perguntas, um inteiro a partir de 1. |
| `rodadas` | Lista das perguntas respondidas, na ordem da entrevista. Começa vazia. |
| `parada` | Motivo do encerramento. Durante a entrevista, vale `None` em Python ou `null` em JSON. |
| `hipoteses` | Lista de pares `[falha, probabilidade]`, da maior chance para a menor. Inclui todas as falhas. Em caso de empate, segue a ordem de `modelo.classes_`. |

## Como ler uma rodada

Cada rodada tem um número (`n`, começando em 1), o nome da coluna do CSV que motivou a pergunta (`sintoma`) e a `resposta` recebida (`sim`, `nao` ou `nao_sei`).

Em `ganhos`, o motor guarda o ganho de informação esperado de cada pergunta disponível naquele momento, em bits. Ele escolhe a de maior ganho. Se duas empatam, vem primeiro a que aparece antes no CSV. Pequenos valores negativos por arredondamento ficam como zero.

Os campos `antes` e `depois` guardam a probabilidade de cada falha. Por exemplo, se a pessoa respondeu “não sei” quando o agente perguntou sobre os bipes, os dois campos ficam iguais. Essa pergunta conta para o limite da sessão e sai da lista de candidatas.

Na primeira rodada, `antes` traz as chances iniciais do modelo. A partir da segunda, dá para seguir a entrevista lendo o `depois` de uma rodada e o `antes` da seguinte, que têm os mesmos valores. O ranking em `hipoteses` reflete a rodada mais recente ou, se a entrevista acabou de começar, as chances iniciais.

Em cada distribuição, as probabilidades vão de 0 a 1 e somam 1. O motor entrega os valores sem arredondar. O JSON de exemplo usa seis casas decimais para facilitar a leitura. Ao comparar os dois, use uma tolerância de `0.00001`.

## Quando a entrevista termina

Depois de cada resposta, o motor verifica as condições abaixo, de cima para baixo. A primeira que se aplica fica registrada em `parada`.

| Motivo | Quando acontece | Retorno de `resultado()` |
| --- | --- | --- |
| `confianca` | A primeira hipótese alcançou `tau` e abriu uma vantagem de pelo menos `delta` sobre a segunda. | A hipótese líder. |
| `limite_perguntas` | A sessão chegou a `n_max` respostas. | Até três hipóteses. |
| `sem_perguntas` | Todos os sintomas já foram perguntados. | Até três hipóteses. |

Se a sessão começar sem sintomas para perguntar, ela já termina com `sem_perguntas` e a lista de rodadas vazia. Se o modelo conhece apenas uma falha, o motor usa zero como chance da segunda hipótese ao calcular a vantagem.

## Uso no projeto

Para iniciar uma sessão com os valores padrão, use `Entrevista(modelo, tau=0.5, delta=0.1, n_max=20)`. O método `proxima_pergunta()` devolve o sintoma e mantém a pergunta pendente até a chamada de `responder()`. Depois da resposta, `terminou()` indica se já dá para consultar o diagnóstico em `resultado()`.

O motor converte os valores do NumPy em tipos do Python para permitir a exportação em JSON. O painel pode usar as probabilidades do histórico diretamente nos gráficos. Para exibir a pergunta, deve buscar o texto em `perguntas.csv` pelo nome do sintoma. Enquanto esse arquivo estiver indisponível, pode mostrar o próprio nome.

Na avaliação, o tamanho de `rodadas` dá o número de perguntas feitas. O simulador conhece a falha real de cada caso e pode compará-la com a primeira hipótese para medir o acerto, ou com as três primeiras para medir o acerto no top 3. A falha real fica no simulador.

Se o formato mudar, atualize este documento e o JSON de exemplo no mesmo pull request para que quem cuida do motor, do painel e da avaliação possa revisar. Mudanças incompatíveis com a leitura da versão anterior precisam de um novo número em `versao`.

No modo experimental, o histórico inclui `sortear_primeira` com valor verdadeiro em `parametros`. Nesse caso, o motor sorteia a primeira pergunta entre os sintomas do modelo e registra os ganhos calculados. A partir da segunda pergunta, volta a escolher pelo maior ganho. Quando o campo está ausente, todas as perguntas seguem o maior ganho.
