import argparse
import sys
from collections import Counter
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from statistics import mean

import numpy as np
from sklearn.model_selection import train_test_split

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from src.dados import carregar_csv, separar_sintomas_e_falhas
from src.modelo import treinar_modelo
from src.motor import Entrevista


SEMENTE = 42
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


def separar_casos(dados):
    treino, reserva = train_test_split(
        dados, test_size=0.4, stratify=dados["falha"], random_state=SEMENTE,
    )
    validacao, teste = train_test_split(
        reserva, test_size=0.5, stratify=reserva["falha"], random_state=SEMENTE,
    )
    return treino, validacao, teste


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


def avaliar(modelo, casos, parametros):
    acertos = acertos_top3 = total_perguntas = 0
    paradas = Counter()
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

    total = len(casos)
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
    treino, total_validacao, total_teste = tamanhos
    linhas = [
        "# Avaliação das entrevistas",
        "",
        f"A base foi dividida por classe com semente `{SEMENTE}`. Foram usados {treino} casos para treino, "
        f"{total_validacao} para validação e {total_teste} para teste. A base mistura relatos reais e sintéticos. "
        "As métricas descrevem os casos desta divisão.",
        "",
        "O modelo foi treinado com os campos vazios preenchidos com `0`, conforme o preparo da base do projeto. "
        "Nas entrevistas, os campos vazios viraram **Não sei**. Em cada conjunto, foi sorteada uma ordem fixa "
        "para as respostas conhecidas. Os cenários ocultaram 0%, 10% ou 30% dessas respostas, arredondando ao inteiro "
        "mais próximo. Cada combinação recebeu os mesmos casos e máscaras dentro de cada cenário.",
        "",
        "A acurácia usa a primeira hipótese do ranking final, e o top 3 usa as três primeiras. "
        "As colunas de parada contam quantas entrevistas terminaram por cada motivo.",
        "",
        "## Validação",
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
        "O conjunto de teste foi avaliado com os limites definidos na validação.",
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

    dados = carregar_csv(RAIZ / "data/processed/dataset.csv")
    treino, validacao, teste = separar_casos(dados)
    modelo = treinar_modelo(treino.fillna(0), caminho_saida=None)
    cenarios_validacao = preparar_cenarios(validacao)
    resultados_validacao = {
        parametros: {taxa: avaliar(modelo, casos, parametros) for taxa, casos in cenarios_validacao.items()}
        for parametros in CONFIGURACOES
    }
    escolhidos = escolher_parametros(resultados_validacao)
    resultados_teste = {
        taxa: avaliar(modelo, casos, escolhidos) for taxa, casos in preparar_cenarios(teste).items()
    }

    tau, delta, n_max = escolhidos
    print(f"Treino: {len(treino)} casos | Validação: {len(validacao)} | Teste: {len(teste)}")
    print(f"Parâmetros escolhidos na validação: tau={tau}, delta={delta}, n_max={n_max}")
    print("\nValidação com os parâmetros escolhidos")
    print(tabela_cenarios(resultados_validacao[escolhidos]))
    print("\nTeste final")
    print(tabela_cenarios(resultados_teste))
    if not args.sem_relatorio:
        salvar_relatorio(
            RAIZ / "docs", (len(treino), len(validacao), len(teste)),
            escolhidos, resultados_validacao, resultados_teste,
        )
        print("\nRelatório salvo em docs/avaliacao_entrevistas.md.")


if __name__ == "__main__":
    main()
