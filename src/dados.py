import math
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split


def carregar_csv(caminho: str | Path) -> pd.DataFrame:
    """Lê os casos de diagnóstico e preserva os campos em branco como valores desconhecidos."""
    dados = pd.read_csv(
        caminho, encoding="utf-8", keep_default_na=False, na_values=[""]
    )
    validar_dados(dados)
    return normalizar_falhas(dados)


def validar_dados(dados: pd.DataFrame) -> None:
    """Verifica se os casos têm diagnóstico e se os sintomas são binários ou desconhecidos."""
    if "falha" not in dados.columns:
        raise ValueError("O CSV precisa conter a coluna 'falha'.")

    if dados.empty:
        raise ValueError("O CSV precisa conter pelo menos um caso de diagnóstico.")

    if dados.drop(columns="falha").shape[1] == 0:
        raise ValueError("O CSV precisa ter sintomas")

    falhas = dados["falha"].astype("string").fillna("").str.strip()
    if falhas.eq("").any():
        raise ValueError("Todos os casos precisam ter a coluna 'falha' preenchida.")

    for coluna, sintomas in dados.drop(columns="falha").items():
        invalidos = sintomas.notna() & ~sintomas.isin([0, 1, "0", "1"])
        if invalidos.any():
            valor = sintomas[invalidos].iloc[0]
            raise ValueError(
                f"A coluna '{coluna}' contém o valor inválido '{valor}'. "
                "Use 0, 1 ou deixe o campo em branco."
            )


def normalizar_falhas(dados: pd.DataFrame) -> pd.DataFrame:
    """Devolve uma cópia sem espaços sobrando nos nomes das falhas."""
    copia = dados.copy()
    copia["falha"] = copia["falha"].astype(str).str.strip()
    return copia


def separar_sintomas_e_falhas(dados: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Separa os sintomas (X) dos diagnósticos conhecidos (y) de uma tabela validada.

    O diagnóstico é o que o modelo vai aprender a prever. Mantê-lo fora de X
    evita entregar a resposta ao modelo junto com os sintomas.
    """
    X = dados.drop(columns="falha")
    y = dados["falha"]
    return X, y

def dividir_treino_teste(
    dados: pd.DataFrame,
    proporcao_teste: float = 0.2,
    semente: int = 42,
    remover_duplicatas: bool = True,
    pasta_saida: str | Path | None = Path("data/processed"),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separa os casos em treino e teste, mantendo a proporção de cada falha.

    O conjunto de teste fica reservado para a avaliação final. Ajustes como
    alpha, tau e delta devem usar apenas o treino (por validação cruzada).
    A mesma semente sempre gera a mesma divisão.

    Com remover_duplicatas=True, linhas idênticas (mesma falha e mesmos
    sintomas) são removidas antes da divisão, para que o teste não tenha
    cópias de casos do treino. Os arquivos originais não são alterados.
    """
    if remover_duplicatas:
        dados = dados.drop_duplicates().reset_index(drop=True)

    if not 0 < proporcao_teste < 1:
        raise ValueError("proporcao_teste precisa estar entre 0 e 1.")

    contagem = dados["falha"].value_counts()
    poucas = contagem[contagem < 2]
    if not poucas.empty:
        raise ValueError(
            "Cada falha precisa de pelo menos 2 casos para a estratificação. "
            f"Falhas com casos insuficientes: {', '.join(poucas.index)}."
        )

    n_classes = len(contagem)
    n_teste = math.ceil(len(dados) * proporcao_teste)
    n_treino = len(dados) - n_teste
    if n_teste < n_classes or n_treino < n_classes:
        raise ValueError(
            f"Com {len(dados)} casos e proporção {proporcao_teste}, o teste teria "
            f"{n_teste} casos e o treino {n_treino}, mas cada um precisa de pelo "
            f"menos {n_classes} (um por falha)."
        )

    treino, teste = train_test_split(
        dados,
        test_size=proporcao_teste,
        stratify=dados["falha"],
        random_state=semente,
    )

    if pasta_saida is not None:
        pasta = Path(pasta_saida)
        pasta.mkdir(parents=True, exist_ok=True)
        treino.to_csv(pasta / "divisao_treino.csv", index=False, encoding="utf-8")
        teste.to_csv(pasta / "divisao_teste.csv", index=False, encoding="utf-8")

    return treino, teste