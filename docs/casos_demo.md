# Casos para a demonstração ao vivo

Gerado por `scripts/casos_demo.py` a partir dos 101 relatos reais do teste, com o modelo treinado só no treino e os parâmetros padrão (τ = 0,5, Δ = 0,1, n_max = 20). Para cada caso, responda na interface exatamente o que está na tabela e compare com a falha real. As perguntas aparecem na ordem em que o agente as faz; se o modelo for treinado de novo com outros dados, rode o script outra vez.

## Caso 1: acerto direto

**Relato original (id 30 no FACTO):** My battery doesn't charge as it used to.

**Falha real:** Bateria  
**O agente concluiu:** Bateria com 74% (acertou), depois de 4 perguntas.

| # | Pergunta | Responder |
| ---: | --- | --- |
| 1 | A bateria do notebook descarrega muito rápido? | **Não** |
| 2 | O computador não dá nenhum sinal de vida quando você aperta o botão de ligar? | **Não** |
| 3 | A conexão com a rede cai repetidamente durante o uso? | **Não** |
| 4 | A bateria não carrega mesmo com o carregador ligado? | **Sim** |

## Caso 2: acerto em outra falha

**Relato original (id 48 no FACTO):** I'm experiencing overheating issues on my device, leading to constant freezes.

**Falha real:** Superaquecimento  
**O agente concluiu:** Superaquecimento com 72% (acertou), depois de 5 perguntas.

| # | Pergunta | Responder |
| ---: | --- | --- |
| 1 | A bateria do notebook descarrega muito rápido? | **Não** |
| 2 | O computador não dá nenhum sinal de vida quando você aperta o botão de ligar? | **Não** |
| 3 | A conexão com a rede cai repetidamente durante o uso? | **Não** |
| 4 | A bateria não carrega mesmo com o carregador ligado? | **Não** |
| 5 | O computador esquenta demais? | **Sim** |

## Caso 3: erro que o top 3 recupera

**Relato original (id 278 no FACTO):** There's a continuous beeping sound emitted by my system during power up.

**Falha real:** Memória RAM  
**O agente concluiu:** Placa-mãe com 55% (errou), depois de 17 perguntas.

| # | Pergunta | Responder |
| ---: | --- | --- |
| 1 | A bateria do notebook descarrega muito rápido? | **Não** |
| 2 | O computador não dá nenhum sinal de vida quando você aperta o botão de ligar? | **Não** |
| 3 | A conexão com a rede cai repetidamente durante o uso? | **Não** |
| 4 | A bateria não carrega mesmo com o carregador ligado? | **Não** |
| 5 | O computador esquenta demais? | **Não** |
| 6 | O computador não emite nenhum som? | **Não** |
| 7 | O computador está lento no uso do dia a dia? | **Não** |
| 8 | O microfone não funciona? | **Não** |
| 9 | O computador desliga sozinho mesmo em uso leve, como navegar na internet? | **Não** |
| 10 | O computador não consegue conectar ao Wi-Fi? | **Não** |
| 11 | A ventoinha do computador faz barulho alto? | **Não** |
| 12 | Aparecem manchas ou distorções estranhas na imagem? | **Não** |
| 13 | O computador diz que está conectado, mas nenhum site abre? | **Não** |
| 14 | Alguma porta USB não reconhece dispositivos? | **Não** |
| 15 | A tela do computador congela com frequência? | **Não** |
| 16 | Aparece tela azul de erro com frequência? | **Não** |
| 17 | O computador emite bipes incomuns ao ligar? | **Sim** |

Resumo do teste com estes parâmetros: 56 acertos em 101 relatos, 79 com a falha real entre as três primeiras hipóteses.
