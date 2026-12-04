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

from src.dados import carregar_csv, separar_sintomas_e_falhas
from src.modelo import treinar_modelo
from src.motor import Entrevista


SEMENTE = 42
N_DOBRAS = 2
CENARIOS = (0.0, 0.1, 0.3)
CONFIGURACOES = tuple(product((0.5, 0.65, 0.8), (0.1, 0.2, 0.3), (5, 10, 15)))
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


def preparar_validacao(treino):
    if treino["falha"].value_counts().min() < N_DOBRAS:
        raise ValueError(f"A validação precisa de pelo menos {N_DOBRAS} casos de treino por falha.")
    particao = StratifiedKFold(n_splits=N_DOBRAS, shuffle=True, random_state=SEMENTE)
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


def escolher_parametros(validacao):
    def prioridade(parametros):
        acuracia, perguntas, top3 = media_dos_cenarios(validacao[parametros])
        return -acuracia, perguntas, -top3, parametros

    return min(validacao, key=prioridade)


def tabela_cenarios(resultados):
    linhas = [
        "| Não sei adicional | Acurácia | Top 3 | Média de perguntas | Confiança | Limite | Sem perguntas |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for taxa, m in resultados.items():
        contagens = " | ".join(str(m.paradas[motivo]) for motivo in MOTIVOS)
        linhas.append(f"| {taxa:.0%} | {m.acuracia:.1%} | {m.top3:.1%} | {m.media_perguntas:.2f} | {contagens} |")
    return "\n".join(linhas)


def tabela_parametros(validacao):
    linhas = [
        "| Tau | Delta | Limite | Acurácia média | Top 3 médio | Média de perguntas |",
        "| ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for (tau, delta, n_max), resultados in validacao.items():
        acuracia, perguntas, top3 = media_dos_cenarios(resultados)
        linhas.append(f"| {tau:g} | {delta:g} | {n_max} | {acuracia:.1%} | {top3:.1%} | {perguntas:.2f} |")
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


def salvar_relatorio(destino, tamanhos, escolhidos, validacao, teste):
    figuras = destino / "figuras"
    figuras.mkdir(parents=True, exist_ok=True)
    salvar_curva(validacao, escolhidos, figuras / "curva_entrevistas.png")
    tau, delta, n_max = escolhidos
    total_treino, total_teste = tamanhos
    linhas = [
        "# Avaliação das entrevistas",
        "",
        f"Foi usada a divisão oficial do projeto, com {total_treino} casos de treino e {total_teste} de teste. "
        "A base mistura relatos reais e sintéticos. Cada caso de teste tem um peso considerável na acurácia.",
        "",
        "As respostas foram recuperadas de `dataset.csv`, mantendo o primeiro registro quando várias linhas "
        "geram o mesmo caso binário da divisão. Os campos vazios foram preenchidos com `0` no treino do modelo "
        "e viraram **Não sei** nas entrevistas. Em cada conjunto, foi sorteada uma ordem fixa "
        "para as respostas conhecidas. Os cenários ocultaram 0%, 10% ou 30% dessas respostas, arredondando ao inteiro "
        "mais próximo. Cada combinação recebeu os mesmos casos e máscaras dentro de cada cenário.",
        "",
        "A acurácia usa a primeira hipótese do ranking final, e o top 3 usa as três primeiras. "
        "As colunas de parada contam quantas entrevistas terminaram por cada motivo.",
        "",
        "## Relação com a avaliação do classificador",
        "",
        "Na avaliação do classificador (#4), o modo entrevista considera todos os sintomas presentes de uma vez e trata cada `0` do CSV binário como **Não sei**. "
        "O simulador (#18) usa a mesma divisão de treino e teste e responde uma pergunta por vez com os dados do relato original: `1` significa **Sim**, `0` explícito significa **Não** e campo vazio significa **Não sei**. "
        "Isso permite medir quantas perguntas o agente faz até encerrar a entrevista, além do acerto do diagnóstico.",
        "",
        "## Validação",
        "",
        f"A validação cruzada estratificada usou {N_DOBRAS} dobras do treino e semente `{SEMENTE}`. "
        "Cada caso foi entrevistado uma vez por cenário, com um modelo ajustado na outra dobra.",
        "",
        f"Das {len(validacao)} combinações, foi escolhida `tau={tau}`, `delta={delta}` e `n_max={n_max}`. "
        "A escolha maximiza a acurácia média dos três cenários. Em caso de empate, prioriza menos perguntas, "
        "depois maior top 3 e, por fim, a ordem dos parâmetros.",
        "",
        "![Curva de acurácia e média de perguntas por cenário na validação](figuras/curva_entrevistas.png)",
        "",
        "A linha liga as combinações que aumentam a acurácia ao fazer mais perguntas. "
        "O losango marca a mesma combinação escolhida nos três cenários.",
        "",
        tabela_parametros(validacao),
        "",
        "### Resultados da combinação escolhida na validação",
        "",
        tabela_cenarios(validacao[escolhidos]),
        "",
        "## Teste final",
        "",
        "O modelo foi ajustado com todo o treino oficial. O teste foi avaliado com os limites definidos na validação.",
        "",
        tabela_cenarios(teste),
        "",
        "Para reproduzir, execute `python scripts/simular_entrevistas.py` na raiz do projeto. "
        "Use `--sem-relatorio` para consultar o resumo no terminal.",
        "",
    ]
    (destino / "avaliacao_entrevistas.md").write_text("\n".join(linhas), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Simula entrevistas e avalia os limites de parada.")
    parser.add_argument("--sem-relatorio", action="store_true", help="Mostra o resumo no terminal sem gravar arquivos.")
    args = parser.parse_args()

    treino, teste = carregar_divisao_oficial(RAIZ / "data/processed")
    dobras = preparar_validacao(treino)
    sessoes_validacao = {
        taxa: [(modelo, cenarios[taxa]) for modelo, cenarios in dobras] for taxa in CENARIOS
    }
    resultados_validacao = {
        parametros: {taxa: avaliar(sessoes, parametros) for taxa, sessoes in sessoes_validacao.items()}
        for parametros in CONFIGURACOES
    }
    escolhidos = escolher_parametros(resultados_validacao)
    modelo = treinar_modelo(treino.fillna(0), caminho_saida=None)
    resultados_teste = {
        taxa: avaliar([(modelo, casos)], escolhidos) for taxa, casos in preparar_cenarios(teste).items()
    }

    tau, delta, n_max = escolhidos
    print(f"Treino: {len(treino)} casos (validação em {N_DOBRAS} dobras) | Teste oficial: {len(teste)} casos")
    print(f"Parâmetros escolhidos na validação: tau={tau}, delta={delta}, n_max={n_max}")
    print("\nValidação com os parâmetros escolhidos")
    print(tabela_cenarios(resultados_validacao[escolhidos]))
    print("\nTeste final")
    print(tabela_cenarios(resultados_teste))
    if not args.sem_relatorio:
        salvar_relatorio(
            RAIZ / "docs", (len(treino), len(teste)),
            escolhidos, resultados_validacao, resultados_teste,
        )
        print("\nRelatório salvo em docs/avaliacao_entrevistas.md.")


if __name__ == "__main__":
    main()
