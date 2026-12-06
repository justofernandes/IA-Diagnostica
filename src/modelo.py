import argparse
from pathlib import Path

import joblib
import pandas as pd
from sklearn.naive_bayes import BernoulliNB
from sklearn.pipeline import Pipeline

from src.dados import (
    carregar_csv,
    normalizar_falhas,
    separar_sintomas_e_falhas,
    validar_dados,
)
from src.motor import calcular_ranking

CAMINHO_MODELO_PADRAO = Path("models/modelo_diagnostico.joblib")
CSV_TREINO_PADRAO = Path("data/processed/base_ampla_treino.csv")


def treinar_modelo(
    origem: str | Path | pd.DataFrame,
    alpha: float = 1.0,
    caminho_saida: str | Path | None = CAMINHO_MODELO_PADRAO,
) -> Pipeline:
    """Treina o classificador BernoulliNB a partir do CSV processado."""
    if isinstance(origem, pd.DataFrame):
        validar_dados(origem)
        dados = normalizar_falhas(origem)
    else:
        dados = carregar_csv(origem)

    x, y = separar_sintomas_e_falhas(dados)

    vazios = x.columns[x.isna().any()].tolist()
    if vazios:
        raise ValueError(
            f"Há campos vazios nas colunas: {', '.join(vazios)}. "
            "O treino aceita apenas 0 ou 1."
        )

    modelo = BernoulliNB(alpha=alpha)
    modelo.fit(x, y)

    if caminho_saida is not None:
        salvar_modelo(modelo, caminho_saida)

    return modelo


def salvar_modelo(
    modelo: Pipeline, caminho_saida: str | Path = CAMINHO_MODELO_PADRAO
) -> Path:
    """Serializa o pipeline treinado em disco."""
    destino = Path(caminho_saida)
    destino.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(modelo, destino)
    return destino


def carregar_modelo(caminho_modelo: str | Path = CAMINHO_MODELO_PADRAO) -> Pipeline:
    """Carrega um modelo treinado a partir do arquivo .joblib."""
    return joblib.load(caminho_modelo)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Treina o modelo de diagnóstico.")
    parser.add_argument(
        "csv", nargs="?", type=Path, default=CSV_TREINO_PADRAO,
        help=f"CSV de treino com sintomas em 0 ou 1 (padrão: {CSV_TREINO_PADRAO.as_posix()}).",
    )
    args = parser.parse_args()

    modelo = treinar_modelo(args.csv)
    print(f"Modelo treinado com: {args.csv}")
    print(f"Classes: {list(modelo.classes_)}")
    print(f"Modelo salvo em: {CAMINHO_MODELO_PADRAO}")

    exemplo = {coluna: 0 for coluna in modelo.feature_names_in_}
    resultado = calcular_ranking(modelo, exemplo)

    print("\n--- DIAGNÓSTICOS ---")
    for falha, probabilidade in resultado:
        print(f"{falha}: {probabilidade:.2%}")
