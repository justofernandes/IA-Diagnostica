"""Mede o detector de sintomas por palavras contra a anotação manual.

Compara `scripts/sintomas_facto.py` com `data/raw/anotacoes_piloto.csv` nos
relatos anotados. Os padrões não foram ajustados com estes relatos antes da
medição, então os números valem como medida de referência: qualquer ajuste dos
padrões feito com os mesmos relatos daria um resultado otimista.

Ler a tabela: a anotação manual marca o que está presente, e o que ela não marca
fica desconhecido, não ausente. Por isso um "falso positivo" pode ser um sintoma
que o anotador deixou passar.

Precisa do FACTO.csv completo (fica só local, ver README). Grava
`docs/resultados/precisao_detector.csv`, sem o texto dos relatos.

Uso: python -m scripts.medir_detector
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from scripts.amostra_facto import FACTO_PADRAO, carregar_facto
from scripts.montar_base import ANOTACOES, separar_lista
from scripts.sintomas_facto import ler_nomes_dos_sintomas, marcar_sintomas

SAIDA = RAIZ / "docs" / "resultados" / "precisao_detector.csv"


def anotados_como_matriz(anotacoes: pd.DataFrame, sintomas: list[str]) -> pd.DataFrame:
    """Matriz booleana (relato x sintoma) com o que a anotação manual marcou como presente."""
    linhas = {}
    for caso in anotacoes.itertuples(index=False):
        presentes = set(separar_lista(caso.presentes))
        desconhecidos = presentes - set(sintomas)
        if desconhecidos:
            raise ValueError(f"Sintomas não cadastrados na anotação {caso.id_origem}: {sorted(desconhecidos)}.")
        linhas[caso.id_origem] = {s: s in presentes for s in sintomas}
    return pd.DataFrame.from_dict(linhas, orient="index")[sintomas]


def comparar(manual: pd.DataFrame, detectado: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por sintoma, com acertos, falsos positivos, falsos negativos e as taxas."""
    detectado = detectado.loc[manual.index, manual.columns]
    linhas = []
    for sintoma in manual.columns:
        m, d = manual[sintoma], detectado[sintoma]
        vp, fp, fn = int((m & d).sum()), int((~m & d).sum()), int((m & ~d).sum())
        linhas.append(
            {
                "sintoma": sintoma,
                "anotados": int(m.sum()),
                "detectados": int(d.sum()),
                "acertos": vp,
                "falsos_positivos": fp,
                "falsos_negativos": fn,
                "precisao": vp / (vp + fp) if vp + fp else float("nan"),
                "revocacao": vp / (vp + fn) if vp + fn else float("nan"),
            }
        )
    tabela = pd.DataFrame(linhas)
    vp, fp, fn = tabela["acertos"].sum(), tabela["falsos_positivos"].sum(), tabela["falsos_negativos"].sum()
    total = {
        "sintoma": "TOTAL",
        "anotados": tabela["anotados"].sum(),
        "detectados": tabela["detectados"].sum(),
        "acertos": vp,
        "falsos_positivos": fp,
        "falsos_negativos": fn,
        "precisao": vp / (vp + fp) if vp + fp else float("nan"),
        "revocacao": vp / (vp + fn) if vp + fn else float("nan"),
    }
    return pd.concat([tabela, pd.DataFrame([total])], ignore_index=True)


def executar(facto_csv: Path = FACTO_PADRAO, saida: Path = SAIDA) -> pd.DataFrame:
    sintomas = ler_nomes_dos_sintomas()
    facto = carregar_facto(facto_csv)
    anotacoes = pd.read_csv(ANOTACOES, encoding="utf-8-sig")
    manual = anotados_como_matriz(anotacoes, sintomas)
    detectado = marcar_sintomas(facto.loc[manual.index, "relato"], sintomas)

    tabela = comparar(manual, detectado)
    saida.parent.mkdir(parents=True, exist_ok=True)
    tabela.round(3).to_csv(saida, index=False, encoding="utf-8")

    sem_manual = int((~manual.any(axis=1)).sum())
    sem_detector = int((~detectado.loc[manual.index].any(axis=1)).sum())
    total = tabela.iloc[-1]
    print(tabela.round(2).to_string(index=False))
    print(f"\nRelatos comparados: {len(manual)}")
    print(f"Precisão {total['precisao']:.2f} e revocação {total['revocacao']:.2f} (todos os sintomas juntos).")
    print(f"Relatos sem nenhum sintoma: {sem_manual} na anotação manual e {sem_detector} no detector.")
    print(f"Tabela gravada em {saida}")
    return tabela


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Mede o detector de sintomas contra a anotação manual.")
    parser.add_argument("--facto", type=Path, default=FACTO_PADRAO, help="FACTO.csv completo.")
    args = parser.parse_args()
    executar(args.facto)
