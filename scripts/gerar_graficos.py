import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from src.dados import carregar_csv, separar_sintomas_e_falhas


def gerar(caminho, destino):
    x, falhas = separar_sintomas_e_falhas(carregar_csv(caminho))
    x = x.astype(float)
    destino.mkdir(parents=True, exist_ok=True)

    def salvar(ax, nome, titulo, eixo_x, eixo_y):
        ax.set(title=titulo, xlabel=eixo_x, ylabel=eixo_y)
        ax.figure.savefig(destino / f"{nome}.png", dpi=145, bbox_inches="tight")
        plt.close(ax.figure)

    def mapa(valores, nome, titulo, escala, eixo_x):
        fig, ax = plt.subplots(figsize=(max(9, valores.shape[1] * .55), max(5, len(valores) * .38)))
        ax.set_facecolor("#dddddd")
        sns.heatmap(valores, ax=ax, cmap=escala, center=0 if nome == "especificidade" else None,
                    xticklabels=True, yticklabels=True, cbar_kws={"label": titulo})
        salvar(ax, nome, titulo, eixo_x, "Sintoma")

    casos = falhas.value_counts().sort_values()
    ax = casos.plot.barh(figsize=(9, max(4, len(casos) * .4)))
    ax.bar_label(ax.containers[0], padding=3)
    salvar(ax, "casos", "Casos por falha", "Número de casos", "Falha")

    desconhecidos = 100 * x.isna().mean().sort_values()
    ax = desconhecidos.plot.barh(figsize=(10, max(5, len(desconhecidos) * .34)))
    ax.bar_label(ax.containers[0], labels=[f"n={x[s].count()}" for s in desconhecidos.index])
    ax.set_xlim(0, 120)
    salvar(ax, "desconhecidos", f"Respostas desconhecidas em {len(x)} casos (n = conhecidos)", "Desconhecidos (%)", "Sintoma")

    grupos = x.groupby(falhas)
    frequencia = grupos.mean()
    mapa(100 * frequencia.T, "frequencia", "Presença entre respostas conhecidas (%)", "Blues", "Falha")
    mapa(np.log2(frequencia.div(x.mean()).where(lambda v: v > 0)).T,
         "especificidade", "Especificidade (log₂ da frequência relativa)", "vlag", "Falha")
    conhecidos = x.notna().astype(int)
    presentes = x.eq(1).astype(int)
    pares = conhecidos.T @ conhecidos
    mapa(100 * (presentes.T @ presentes) / pares.replace(0, np.nan),
         "coocorrencia", "Ambos presentes entre pares conhecidos (%)", "Blues", "Sintoma")
    grupos.count().T.to_csv(destino / "conhecidos_por_classe.csv")
    pares.to_csv(destino / "pares_conhecidos.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Gera as figuras da análise da base.")
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    gerar(args.csv, RAIZ / "docs/figuras")
