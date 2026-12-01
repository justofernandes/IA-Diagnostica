import argparse
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold
from sklearn.naive_bayes import BernoulliNB

RAIZ = Path(__file__).resolve().parents[1]
sys.path.append(str(RAIZ))

from scripts.amostra_facto import FACTO_PADRAO, FONTES_REAIS, carregar_facto, marcar_sintomas

ALPHA = 1.0
DOBRAS = 5
SEMENTE = 0

ESTRATEGIAS = {
    "A": "Não citado = desconhecido no treino; inferência marginalizando",
    "B": "Não citado = 0 no treino; inferência com o vetor completo",
    "C": "Não citado = 0 no treino; inferência marginalizando (só usa o que foi citado)",
}


def treinar_desconhecido(x, y, classes):
    """Treino em que 'não citado' é desconhecido: só entram as observações conhecidas.

    Nos relatos, as únicas observações conhecidas são presenças (valor 1), então a
    probabilidade de cada sintoma em cada classe é estimada só com 1s.
    """
    theta = np.zeros((len(classes), x.shape[1]))
    for i, classe in enumerate(classes):
        presentes = x[y == classe].sum(axis=0)
        theta[i] = (presentes + ALPHA) / (presentes + 2 * ALPHA)
    prior = np.log([(y == classe).mean() for classe in classes])
    return prior, np.log(theta)


def prever_marginalizando(prior, log_theta, x):
    """Soma só os sintomas citados; os demais ficam fora do cálculo (marginalizados)."""
    pontos = prior[None, :] + (x[:, None, :] * log_theta[None, :, :]).sum(axis=2)
    return pontos.argmax(axis=1)


def comparar(caminho):
    facto = carregar_facto(caminho)
    x = marcar_sintomas(facto["relato"]).astype(int).to_numpy()
    y = facto["rotulo_origem"].to_numpy()
    reais = facto["fonte"].isin(FONTES_REAIS).to_numpy()
    classes = np.unique(y)

    previsoes = {nome: np.empty(len(y), dtype=y.dtype) for nome in ESTRATEGIAS}
    dobras = StratifiedKFold(DOBRAS, shuffle=True, random_state=SEMENTE)
    for treino, teste in dobras.split(x, y):
        prior, log_theta = treinar_desconhecido(x[treino], y[treino], classes)
        previsoes["A"][teste] = classes[prever_marginalizando(prior, log_theta, x[teste])]

        modelo = BernoulliNB(alpha=ALPHA).fit(x[treino], y[treino])
        previsoes["B"][teste] = modelo.predict(x[teste])
        indice = prever_marginalizando(
            modelo.class_log_prior_, modelo.feature_log_prob_, x[teste]
        )
        previsoes["C"][teste] = modelo.classes_[indice]

    print(f"Relatos: {len(y)} ({int(reais.sum())} reais) | validação cruzada com {DOBRAS} dobras")
    print(f"Referência (sempre a classe mais comum): {proporcao_maior_classe(y):.2f} de acurácia\n")
    print(f"{'Estratégia':<11}{'Acurácia':>9}{'F1 macro':>10}{'Acur. reais':>13}{'F1 reais':>10}")
    for nome, prev in previsoes.items():
        print(
            f"{nome:<11}"
            f"{accuracy_score(y, prev):>9.2f}"
            f"{f1_score(y, prev, average='macro'):>10.2f}"
            f"{accuracy_score(y[reais], prev[reais]):>13.2f}"
            f"{f1_score(y[reais], prev[reais], average='macro'):>10.2f}"
        )
    print()
    for nome, descricao in ESTRATEGIAS.items():
        print(f"{nome}: {descricao}")


def proporcao_maior_classe(y):
    _, contagens = np.unique(y, return_counts=True)
    return contagens.max() / len(y)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compara formas de tratar sintomas não citados no treino com o FACTO."
    )
    parser.add_argument("caminho", nargs="?", default=FACTO_PADRAO, type=Path)
    comparar(parser.parse_args().caminho)
