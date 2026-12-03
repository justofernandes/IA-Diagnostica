"""Mede a cobertura dos 27 sintomas de perguntas.csv no FACTO completo.

Para cada sintoma, conta quantos relatos o citam (no geral, nos reais e nos
sintéticos), em que classe ele é mais frequente e se isso bate com a matriz
`falha_sintoma_esperado.csv`. Grava `data/raw/facto_cobertura_sintomas.csv`.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.append(str(RAIZ))

from scripts.amostra_facto import FACTO_PADRAO, carregar_facto
from scripts.sintomas_facto import (
    FONTES_REAIS,
    ROTULO_PARA_FALHA,
    ler_nomes_dos_sintomas,
    marcar_sintomas,
)

MATRIZ = RAIZ / "data" / "processed" / "falha_sintoma_esperado.csv"
SAIDA = RAIZ / "data" / "raw" / "facto_cobertura_sintomas.csv"

# Abaixo disso o sintoma tem pouca base para o BernoulliNB estimar a frequência.
MINIMO_REAIS = 5
MINIMO_TOTAL = 15


def carregar_matriz_esperada(caminho: Path = MATRIZ) -> pd.DataFrame:
    """Matriz falha x sintoma esperado, só com as falhas dentro do escopo atual."""
    matriz = pd.read_csv(caminho, index_col="falha", encoding="utf-8")
    return matriz.loc[matriz.index.isin(ROTULO_PARA_FALHA.values())]


def calcular(facto: pd.DataFrame, marcas: pd.DataFrame, esperada: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por sintoma, com cobertura e comparação com a matriz esperada."""
    dentro = facto["rotulo_origem"].isin(ROTULO_PARA_FALHA)
    facto, marcas = facto[dentro], marcas[dentro]
    falha = facto["rotulo_origem"].map(ROTULO_PARA_FALHA)
    reais = facto["fonte"].isin(FONTES_REAIS)

    linhas = []
    for sintoma in marcas.columns:
        citou = marcas[sintoma]
        por_falha = citou.groupby(falha).mean()
        esperadas = esperada.index[esperada[sintoma] == 1].tolist()
        mais_associada = por_falha.idxmax() if citou.any() else ""
        em_esperadas = citou[falha.isin(esperadas)].mean() if esperadas else float("nan")
        fora = citou[~falha.isin(esperadas)].mean()
        linhas.append(
            {
                "sintoma": sintoma,
                "relatos_que_citam": int(citou.sum()),
                "pct_total": round(100 * citou.mean(), 1),
                "relatos_reais": int(citou[reais].sum()),
                "pct_reais": round(100 * citou[reais].mean(), 1),
                "pct_sinteticos": round(100 * citou[~reais].mean(), 1),
                "falha_mais_associada": mais_associada,
                "pct_na_falha": round(100 * por_falha.max(), 1) if citou.any() else 0.0,
                "falhas_esperadas": "|".join(esperadas),
                "pct_nas_esperadas": round(100 * em_esperadas, 1),
                "pct_fora_das_esperadas": round(100 * fora, 1),
                "mais_associada_e_esperada": mais_associada in esperadas,
            }
        )
    return pd.DataFrame(linhas).sort_values("relatos_que_citam", ascending=False)


def executar(caminho: Path) -> None:
    facto = carregar_facto(caminho)
    marcas = marcar_sintomas(facto["relato"], ler_nomes_dos_sintomas())
    esperada = carregar_matriz_esperada()
    cobertura = calcular(facto, marcas, esperada)

    dentro = facto["rotulo_origem"].isin(ROTULO_PARA_FALHA)
    reais = facto["fonte"].isin(FONTES_REAIS)
    por_relato = marcas.sum(axis=1)
    print(f"Relatos no escopo: {int(dentro.sum())} de {len(facto)} ({int((dentro & reais).sum())} reais)")
    print(f"Sintomas por relato (média): {por_relato.mean():.2f}")
    print(f"Relatos sem nenhum sintoma: {int((por_relato == 0).sum())} ({100 * (por_relato == 0).mean():.0f}%); "
          f"nos reais: {int((por_relato[reais] == 0).sum())} ({100 * (por_relato[reais] == 0).mean():.0f}%)")
    print("\n" + cobertura.to_string(index=False))

    sem_base = cobertura[
        (cobertura["relatos_reais"] < MINIMO_REAIS) | (cobertura["relatos_que_citam"] < MINIMO_TOTAL)
    ]
    print(f"\nSintomas com base pequena (menos de {MINIMO_REAIS} reais ou {MINIMO_TOTAL} no total):")
    print(", ".join(sem_base["sintoma"]) or "nenhum")

    desencontro = cobertura[~cobertura["mais_associada_e_esperada"] & (cobertura["relatos_que_citam"] > 0)]
    print("\nSintomas cuja falha mais associada NÃO está na matriz esperada:")
    print(desencontro[["sintoma", "falha_mais_associada", "falhas_esperadas"]].to_string(index=False) if len(desencontro) else "nenhum")

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    cobertura.to_csv(SAIDA, index=False, encoding="utf-8")
    print(f"\nCobertura salva em {SAIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Mede a cobertura dos 27 sintomas no FACTO.")
    parser.add_argument("caminho", nargs="?", default=FACTO_PADRAO, type=Path)
    executar(parser.parse_args().caminho)
