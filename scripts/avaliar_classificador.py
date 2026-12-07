"""Avalia o classificador no conjunto de teste reservado (issue #4).

Treina o BernoulliNB com data/processed/divisao_treino.csv, avalia em
divisao_teste.csv e compara com um DummyClassifier que sempre responde a
falha mais frequente no treino. Salva o relatório e a matriz de confusão.

Uso: python -m scripts.avaliar_classificador
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # gera as figuras sem abrir janela
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
)

from src.dados import carregar_csv, separar_sintomas_e_falhas
from src.modelo import treinar_modelo
from src.motor import calcular_ranking

PASTA_DADOS = Path("data/processed")
PASTA_FIGURAS = Path("docs/figuras")
PASTA_RESULTADOS = Path("docs/resultados")


def avaliar(alpha: float = 1.0) -> dict:
    """Treina, avalia no teste e devolve as métricas principais."""
    treino = carregar_csv(PASTA_DADOS / "divisao_treino.csv")
    teste = carregar_csv(PASTA_DADOS / "divisao_teste.csv")
    x_treino, y_treino = separar_sintomas_e_falhas(treino)
    x_teste, y_teste = separar_sintomas_e_falhas(teste)

    # caminho_saida=None: a avaliação não substitui o modelo salvo do projeto
    modelo = treinar_modelo(treino, alpha=alpha, caminho_saida=None)
    baseline = DummyClassifier(strategy="most_frequent").fit(x_treino, y_treino)

    previsto = modelo.predict(x_teste)
    previsto_baseline = baseline.predict(x_teste)
    classes = list(modelo.classes_)

    # Métricas por classe e agregadas (macro e ponderada)
    relatorio = classification_report(
        y_teste, previsto, labels=classes, digits=3, zero_division=0
    )
    relatorio_baseline = classification_report(
        y_teste, previsto_baseline, labels=classes, digits=3, zero_division=0
    )
    metricas = classification_report(
        y_teste, previsto, labels=classes, zero_division=0, output_dict=True
    )
    metricas_baseline = classification_report(
        y_teste, previsto_baseline, labels=classes, zero_division=0, output_dict=True
    )

    # Modo entrevista: só os sintomas presentes (1) entram como evidência, e os
    # zeros viram "não sei" (None), como o motor trata respostas desconhecidas.
    # Isso importa porque na base os zeros vieram de campos vazios.
    acertos_top1 = acertos_top3 = 0
    for (_, sintomas), falha_real in zip(x_teste.iterrows(), y_teste):
        respostas = {s: 1 for s, valor in sintomas.items() if valor == 1}
        top3 = [falha for falha, _ in calcular_ranking(modelo, respostas)[:3]]
        acertos_top1 += top3[0] == falha_real
        acertos_top3 += falha_real in top3

    resumo = {
        "acuracia_treino": accuracy_score(y_treino, modelo.predict(x_treino)),
        "acuracia_teste": accuracy_score(y_teste, previsto),
        "acuracia_baseline": accuracy_score(y_teste, previsto_baseline),
        "f1_macro": metricas["macro avg"]["f1-score"],
        "f1_macro_baseline": metricas_baseline["macro avg"]["f1-score"],
        "entrevista_top1": acertos_top1 / len(teste),
        "entrevista_top3": acertos_top3 / len(teste),
    }

    # Matriz de confusão: linhas são a falha real, colunas a falha prevista
    PASTA_FIGURAS.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 8))
    ConfusionMatrixDisplay.from_predictions(
        y_teste, previsto, labels=classes, cmap="Blues", ax=ax, colorbar=False
    )
    ax.set(
        title="Matriz de confusão (teste)", xlabel="Falha prevista", ylabel="Falha real"
    )
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    fig.tight_layout()
    fig.savefig(PASTA_FIGURAS / "matriz_confusao.png", dpi=150)
    plt.close(fig)

    # Erros, para a análise de erros no relatório
    erros = teste.loc[y_teste != previsto, ["falha"]].assign(
        prevista=previsto[y_teste != previsto]
    )

    PASTA_RESULTADOS.mkdir(parents=True, exist_ok=True)
    texto = (
        "Avaliação histórica da divisão 40/10. Para os resultados da base ampla, consulte docs/avaliacao_resultados.md.\n\n"
        f"Casos: {len(treino)} de treino e {len(teste)} de teste\n\n"
        f"Acurácia no treino: {resumo['acuracia_treino']:.2%}\n"
        f"Acurácia no teste:  {resumo['acuracia_teste']:.2%}\n"
        f"Linha de base:      {resumo['acuracia_baseline']:.2%}\n"
        f"Modo entrevista (só sintomas presentes): top 1 = "
        f"{resumo['entrevista_top1']:.2%}, top 3 = {resumo['entrevista_top3']:.2%}\n\n"
        f"== BernoulliNB (alpha={alpha}) ==\n{relatorio}\n"
        f"== DummyClassifier (mais frequente) ==\n{relatorio_baseline}\n"
        f"== Erros no teste ==\n{erros.to_string() if len(erros) else 'Nenhum'}\n"
    )
    (PASTA_RESULTADOS / "avaliacao_classificador.txt").write_text(
        texto, encoding="utf-8"
    )
    print(texto)
    return resumo


if __name__ == "__main__":
    avaliar()
