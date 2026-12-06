import argparse
import sys
from collections import Counter
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from statistics import mean

import numpy as np
from sklearn.model_selection import StratifiedKFold

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from scripts.avaliar_base_ampla import carregar_base, conferir_sem_vazamento, mascara_teste
from src.dados import carregar_csv, separar_sintomas_e_falhas
from src.modelo import treinar_modelo
from src.motor import Entrevista


SEMENTE = 42
N_DOBRAS = 2
CENARIOS = (0.0, 0.1, 0.3)
CONFIGURACOES = tuple(product((0.5, 0.65, 0.8), (0.1, 0.2, 0.3), (5, 10, 15)))
# Na base ampla o limite vai até 27, o total de sintomas, para mostrar a troca entre acerto e perguntas.
N_DOBRAS_AMPLA = 3
# tau começa em 0,5: o diagnóstico apresentado deve ser mais provável do que todas as outras hipóteses juntas.
CONFIGURACOES_AMPLA = tuple(product((0.5, 0.65, 0.8), (0.1, 0.2), (10, 20, 27)))
# Na base ampla, aceita-se até 1 ponto percentual a menos de acurácia em troca de menos perguntas.
TOLERANCIA_AMPLA = 0.01
BASES = ("ampla", "oficial")
VAZIOS = ("nao", "nao_sei")
RESPOSTAS = {0: "nao", 1: "sim"}
MOTIVOS = ("confianca", "limite_perguntas", "sem_perguntas")


@dataclass(frozen=True)
class Metricas:
    acuracia: float
    top3: float
    media_perguntas: float
    paradas: Counter


def carregar_divisao_oficial(pasta):
    originais = carregar_csv(pasta / "dataset.csv")
    # A divisão oficial mantém a primeira ocorrência de cada linha binária.
    binarios = originais.fillna(0).drop_duplicates().rename_axis("linha_original").reset_index()
    colunas = originais.columns.tolist()
    conjuntos = []
    for nome in ("treino", "teste"):
        caminho = pasta / f"divisao_{nome}.csv"
        oficial = carregar_csv(caminho)
        if set(oficial.columns) != set(colunas):
            raise ValueError(f"As colunas de {caminho.name} não correspondem às de dataset.csv.")
        linhas = oficial.merge(binarios, on=colunas, how="left", validate="one_to_one")["linha_original"]
        if linhas.isna().any():
            raise ValueError(f"Há casos de {caminho.name} sem correspondência em dataset.csv.")
        conjuntos.append(originais.loc[linhas.astype(int)])

    treino, teste = conjuntos
    if not treino.index.intersection(teste.index).empty:
        raise ValueError("A divisão oficial tem casos em comum no treino e no teste.")
    return treino, teste


def carregar_base_ampla(pasta):
    """Treino e teste da base ampla: teste = casos reais anotados à mão, vazio = desconhecido."""
    base, _, meta = carregar_base(pasta)
    teste = mascara_teste(meta)
    conferir_sem_vazamento(meta, teste)
    return base[~teste].reset_index(drop=True), base[teste].reset_index(drop=True)


def preparar_validacao(treino, n_dobras=N_DOBRAS):
    if treino["falha"].value_counts().min() < n_dobras:
        raise ValueError(f"A validação precisa de pelo menos {n_dobras} casos de treino por falha.")
    particao = StratifiedKFold(n_splits=n_dobras, shuffle=True, random_state=SEMENTE)
    dobras = []
    for indices_ajuste, indices_validacao in particao.split(treino, treino["falha"]):
        modelo = treinar_modelo(treino.iloc[indices_ajuste].fillna(0), caminho_saida=None)
        cenarios = preparar_cenarios(treino.iloc[indices_validacao])
        dobras.append((modelo, cenarios))
    return dobras


def preparar_cenarios(dados):
    sintomas, falhas = separar_sintomas_e_falhas(dados)
    valores = sintomas.to_numpy(dtype=float, na_value=np.nan)
    conhecidos = np.flatnonzero(~np.isnan(valores))
    ordem = np.random.default_rng(SEMENTE).permutation(conhecidos)
    cenarios = {}
    for taxa in CENARIOS:
        respostas = valores.copy()
        tamanho = round(taxa * len(conhecidos))
        respostas.flat[ordem[:tamanho]] = np.nan
        casos = [dict(zip(sintomas.columns, linha)) for linha in respostas]
        cenarios[taxa] = list(zip(casos, falhas))
    return cenarios


def avaliar(sessoes, parametros):
    total = acertos = acertos_top3 = total_perguntas = 0
    paradas = Counter()
    for modelo, casos in sessoes:
        total += len(casos)
        for respostas, falha in casos:
            entrevista = Entrevista(modelo, *parametros)
            while (sintoma := entrevista.proxima_pergunta()) is not None:
                entrevista.responder(RESPOSTAS.get(respostas[sintoma], "nao_sei"))

            historico = entrevista.historico()
            primeiras = [nome for nome, _ in historico["hipoteses"][:3]]
            acertos += primeiras[0] == falha
            acertos_top3 += falha in primeiras
            total_perguntas += len(historico["rodadas"])
            paradas[historico["parada"]] += 1

    return Metricas(acertos / total, acertos_top3 / total, total_perguntas / total, paradas)


def media_dos_cenarios(resultados):
    return (
        mean(m.acuracia for m in resultados.values()),
        mean(m.media_perguntas for m in resultados.values()),
        mean(m.top3 for m in resultados.values()),
    )


def ordenar_parametros(validacao):
    """Da melhor para a pior combinação: acurácia, menos perguntas, top 3 e ordem dos parâmetros."""
    def prioridade(parametros):
        acuracia, perguntas, top3 = media_dos_cenarios(validacao[parametros])
        return -acuracia, perguntas, -top3, parametros

    return sorted(validacao, key=prioridade)


def escolher_parametros(validacao, tolerancia=0.0):
    """Escolhe a combinação com menos perguntas entre as que ficam na tolerância da melhor acurácia.

    Com tolerância 0, só empates exatos de acurácia são desempatados por menos perguntas.
    """
    ordenadas = ordenar_parametros(validacao)
    melhor = media_dos_cenarios(validacao[ordenadas[0]])[0]
    candidatas = [
        p for p in ordenadas if media_dos_cenarios(validacao[p])[0] >= melhor - tolerancia - 1e-9
    ]

    def prioridade(parametros):
        acuracia, perguntas, top3 = media_dos_cenarios(validacao[parametros])
        return perguntas, -acuracia, -top3, parametros

    return min(candidatas, key=prioridade)


def tabela_cenarios(resultados):
    linhas = [
        "| Não sei adicional | Acurácia | Top 3 | Média de perguntas | Confiança | Limite | Sem perguntas |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for taxa, m in resultados.items():
        contagens = " | ".join(str(m.paradas[motivo]) for motivo in MOTIVOS)
        linhas.append(f"| {taxa:.0%} | {m.acuracia:.1%} | {m.top3:.1%} | {m.media_perguntas:.2f} | {contagens} |")
    return "\n".join(linhas)


def tabela_parametros(validacao, limite=None, escolhidos=None):
    combinacoes = ordenar_parametros(validacao)[:limite]
    if escolhidos is not None and escolhidos not in combinacoes:
        combinacoes.append(escolhidos)
    linhas = [
        "| Tau | Delta | Limite | Acurácia média | Top 3 médio | Média de perguntas | |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for tau, delta, n_max in combinacoes:
        resultados = validacao[(tau, delta, n_max)]
        acuracia, perguntas, top3 = media_dos_cenarios(resultados)
        marca = "escolhida" if (tau, delta, n_max) == escolhidos else ""
        linhas.append(f"| {tau:g} | {delta:g} | {n_max} | {acuracia:.1%} | {top3:.1%} | {perguntas:.2f} | {marca} |")
    return "\n".join(linhas)


def salvar_curva(validacao, escolhidos, caminho):
    from matplotlib.figure import Figure
    from matplotlib.ticker import PercentFormatter

    fig = Figure(figsize=(11, 4), layout="constrained")
    eixos = fig.subplots(1, len(CENARIOS), sharex=True, sharey=True)
    for eixo, taxa in zip(eixos, CENARIOS):
        pontos = {(m[taxa].media_perguntas, m[taxa].acuracia) for m in validacao.values()}
        fronteira = []
        for perguntas, acuracia in sorted(pontos, key=lambda ponto: (ponto[0], -ponto[1])):
            if not fronteira or acuracia > fronteira[-1][1]:
                fronteira.append((perguntas, acuracia))

        eixo.scatter(*zip(*pontos), color="#24558a", alpha=0.65, label="Combinações")
        eixo.plot(*zip(*fronteira), color="#24558a", linewidth=1.5, marker=".")
        m = validacao[escolhidos][taxa]
        eixo.scatter(m.media_perguntas, m.acuracia, color="#ae4a19", marker="D", label="Escolhida", zorder=3)
        eixo.set(title=f"{taxa:.0%} de ‘Não sei’ adicional", xlabel="Média de perguntas")
        eixo.grid(axis="y", alpha=0.25)
    eixos[0].set_ylabel("Acurácia")
    eixos[0].yaxis.set_major_formatter(PercentFormatter(1))
    eixos[0].legend(loc="best")
    fig.suptitle("Acurácia e número de perguntas na validação")
    fig.savefig(caminho, dpi=150)


def comparar_com_maior_acuracia(validacao, escolhidos):
    """Texto que mostra o que a escolha custa em acurácia e economiza em perguntas."""
    melhor = ordenar_parametros(validacao)[0]
    if melhor == escolhidos:
        return "A combinação escolhida também é a de maior acurácia na validação."
    acuracia_m, perguntas_m, _ = media_dos_cenarios(validacao[melhor])
    acuracia_e, perguntas_e, _ = media_dos_cenarios(validacao[escolhidos])
    tau, delta, n_max = melhor
    return (
        f"A combinação de maior acurácia (`tau={tau}`, `delta={delta}`, `n_max={n_max}`) tem {acuracia_m:.1%} "
        f"e faz {perguntas_m:.1f} perguntas em média. A escolhida perde {(acuracia_m - acuracia_e) * 100:.1f} pontos percentuais "
        f"e economiza {perguntas_m - perguntas_e:.1f} perguntas por entrevista."
    )


def salvar_relatorio(destino, tamanhos, escolhidos, validacao, teste, teste_aberto=None, n_dobras=N_DOBRAS_AMPLA):
    figuras = destino / "figuras"
    figuras.mkdir(parents=True, exist_ok=True)
    salvar_curva(validacao, escolhidos, figuras / "curva_entrevistas.png")
    tau, delta, n_max = escolhidos
    total_treino, total_teste = tamanhos
    linhas = [
        "# Avaliação das entrevistas",
        "",
        "Gerado por `scripts/simular_entrevistas.py`. Os números mudam se a base ou os padrões de sintomas mudarem.",
        "",
        f"Foi usada a base ampla, com {total_treino} casos de treino e {total_teste} relatos reais anotados à mão no teste. "
        "O teste é o mesmo da [avaliação do classificador](avaliacao_resultados.md), e nenhum relato de teste aparece no treino.",
        "",
        "## Como as respostas foram simuladas",
        "",
        "Cada caso de teste vira um usuário simulado que responde uma pergunta por vez, sem ver as outras. "
        "Sintoma citado no relato vale **Sim**, sintoma marcado como ausente na anotação vale **Não**, "
        "e sintoma não citado vale **Não**. Essa última regra segue o treino, que trata o sintoma não citado como ausente, "
        "e representa um usuário que descreveu o problema e responde \"não\" ao que não mencionou. "
        "É uma suposição otimista, e a seção de sensibilidade mostra o outro extremo.",
        "",
        "Em cada conjunto, foi sorteada uma ordem fixa para as respostas. Os cenários trocaram por **Não sei** "
        "0%, 10% ou 30% delas, arredondando ao inteiro mais próximo. "
        "Cada combinação de parâmetros recebeu os mesmos casos e máscaras dentro de cada cenário.",
        "",
        "A acurácia usa a primeira hipótese do ranking final, e o top 3 usa as três primeiras. "
        "As colunas de parada contam quantas entrevistas terminaram por cada motivo.",
        "",
        "## Relação com a avaliação do classificador",
        "",
        "Na avaliação do classificador, a **ficha completa** conhece os 27 sintomas de uma vez. "
        "O simulador faz uma pergunta por vez e mede também quantas perguntas o agente precisa até encerrar. "
        "Com limite de 27 perguntas e 0% de *não sei*, o agente pergunta tudo e chega ao mesmo resultado da ficha completa. "
        "Por isso o limite de perguntas (`n_max`) é o parâmetro que mais pesa: acertar mais custa mais perguntas, "
        "e `tau` e `delta` decidem se o agente pode parar antes.",
        "",
        "## Validação",
        "",
        f"A validação cruzada estratificada usou {n_dobras} dobras do treino e semente `{SEMENTE}`. "
        "Cada caso foi entrevistado uma vez por cenário, com um modelo ajustado nas outras dobras.",
        "",
        f"Das {len(validacao)} combinações, foi escolhida `tau={tau}`, `delta={delta}` e `n_max={n_max}`. "
        "A escolha aceita até 1 ponto percentual a menos que a maior acurácia média dos três cenários e, "
        "dentro dessa margem, prefere a combinação com menos perguntas. "
        "Um agente que pergunta quase todos os 27 sintomas não é prático, e a diferença de acerto é pequena.",
        "",
        comparar_com_maior_acuracia(validacao, escolhidos),
        "",
        "![Curva de acurácia e média de perguntas por cenário na validação](figuras/curva_entrevistas.png)",
        "",
        "A linha liga as combinações que aumentam a acurácia ao fazer mais perguntas. "
        "O losango marca a combinação escolhida.",
        "",
        "As 12 combinações de maior acurácia, mais a escolhida:",
        "",
        tabela_parametros(validacao, limite=12, escolhidos=escolhidos),
        "",
        "### Resultados da combinação escolhida na validação",
        "",
        tabela_cenarios(validacao[escolhidos]),
        "",
        "A grade não inclui `tau` abaixo de 0,5. Um valor menor deixaria o agente encerrar a entrevista com uma hipótese "
        "menos provável do que todas as outras juntas, o que não é um diagnóstico confiável para apresentar.",
        "",
        "## Teste final",
        "",
        "O modelo foi ajustado com todo o treino. O teste foi avaliado com os parâmetros definidos na validação.",
        "",
        tabela_cenarios(teste),
    ]
    if teste_aberto is not None:
        linhas += [
            "",
            "## Sensibilidade: sintoma não citado vira Não sei",
            "",
            "Aqui o usuário simulado só responde o que o relato citou ou a anotação marcou como ausente, "
            "e diz **Não sei** ao resto. É um cenário pessimista, porque o relato quase nunca traz respostas negativas. "
            "Foram usados o mesmo modelo e os mesmos parâmetros escolhidos, sem ajuste para este cenário.",
            "",
            tabela_cenarios(teste_aberto),
        ]
    linhas += [
        "",
        "Para reproduzir, execute `python -m scripts.simular_entrevistas` na raiz do projeto. "
        "Use `--sem-relatorio` para consultar o resumo no terminal.",
        "",
    ]
    (destino / "avaliacao_entrevistas.md").write_text("\n".join(linhas), encoding="utf-8")


def rodar(base="ampla", vazio=None, pasta=None):
    """Valida os parâmetros no treino e avalia no teste. Devolve os resultados."""
    pasta = pasta or RAIZ / "data/processed"
    vazio = vazio or ("nao" if base == "ampla" else "nao_sei")
    if base == "ampla":
        treino, teste = carregar_base_ampla(pasta)
        n_dobras, configuracoes = N_DOBRAS_AMPLA, CONFIGURACOES_AMPLA
    else:
        treino, teste = carregar_divisao_oficial(pasta)
        n_dobras, configuracoes = N_DOBRAS, CONFIGURACOES
    treino_usado, teste_usado = (treino.fillna(0), teste.fillna(0)) if vazio == "nao" else (treino, teste)

    dobras = preparar_validacao(treino_usado, n_dobras)
    sessoes_validacao = {
        taxa: [(modelo, cenarios[taxa]) for modelo, cenarios in dobras] for taxa in CENARIOS
    }
    validacao = {
        parametros: {taxa: avaliar(sessoes, parametros) for taxa, sessoes in sessoes_validacao.items()}
        for parametros in configuracoes
    }
    escolhidos = escolher_parametros(validacao, TOLERANCIA_AMPLA if base == "ampla" else 0.0)
    modelo = treinar_modelo(treino.fillna(0), caminho_saida=None)
    resultados_teste = {
        taxa: avaliar([(modelo, casos)], escolhidos) for taxa, casos in preparar_cenarios(teste_usado).items()
    }
    resultados_abertos = None
    if base == "ampla" and vazio == "nao":
        resultados_abertos = {
            taxa: avaliar([(modelo, casos)], escolhidos) for taxa, casos in preparar_cenarios(teste).items()
        }
    return {
        "tamanhos": (len(treino), len(teste)),
        "n_dobras": n_dobras,
        "escolhidos": escolhidos,
        "validacao": validacao,
        "teste": resultados_teste,
        "teste_aberto": resultados_abertos,
    }


def main():
    parser = argparse.ArgumentParser(description="Simula entrevistas e avalia os limites de parada.")
    parser.add_argument("--base", choices=BASES, default="ampla",
                        help="ampla: base ampla com teste de casos reais (padrão). oficial: divisão 40/10 antiga.")
    parser.add_argument("--vazio", choices=VAZIOS, default=None,
                        help="Resposta ao sintoma não citado: nao (padrão na base ampla) ou nao_sei.")
    parser.add_argument("--sem-relatorio", action="store_true", help="Mostra o resumo no terminal sem gravar arquivos.")
    args = parser.parse_args()

    r = rodar(args.base, args.vazio)
    tau, delta, n_max = r["escolhidos"]
    treino, teste = r["tamanhos"]
    print(f"Treino: {treino} casos (validação em {r['n_dobras']} dobras) | Teste: {teste} casos")
    print(f"Parâmetros escolhidos na validação: tau={tau}, delta={delta}, n_max={n_max}")
    print("\nValidação com os parâmetros escolhidos")
    print(tabela_cenarios(r["validacao"][r["escolhidos"]]))
    print("\nTeste final")
    print(tabela_cenarios(r["teste"]))
    if r["teste_aberto"] is not None:
        print("\nSensibilidade: sintoma não citado vira Não sei")
        print(tabela_cenarios(r["teste_aberto"]))
    if not args.sem_relatorio:
        if args.base != "ampla":
            print("\nO relatório só é gravado para a base ampla.")
        else:
            salvar_relatorio(
                RAIZ / "docs", r["tamanhos"], r["escolhidos"], r["validacao"],
                r["teste"], r["teste_aberto"], r["n_dobras"],
            )
            print("\nRelatório salvo em docs/avaliacao_entrevistas.md.")


if __name__ == "__main__":
    main()
