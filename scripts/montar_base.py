"""Monta a base ampla de treino a partir do FACTO completo.

A base manual (`montar_dataset.py`) tem só 140 casos, e 96,3% das células de
sintoma ficam desconhecidas. Esta base aproveita os 841 relatos úteis do FACTO:

- Relatos com anotação manual (`anotacoes_piloto.csv`): presentes = 1,
  ausentes = 0, o resto fica desconhecido.
- Demais relatos: o sintoma citado vira 1 (detector de `sintomas_facto.py`) e o
  que não é citado fica desconhecido, porque não citar não confirma ausência.
- Relatos de `descartes_piloto.csv` (ruído de rótulo) ficam de fora.
- Casos da equipe (`casos_equipe.csv`, opcional) entram com o formato de
  `montar_dataset.py`: `falha, presentes, ausentes, observacao, relato`.

Saídas (nenhuma contém o texto dos relatos):
    data/processed/base_ampla.csv         falha + 27 sintomas, vazio = desconhecido
    data/processed/base_ampla_treino.csv  igual, com vazio -> 0 (decisão do grupo)
    data/processed/base_ampla_meta.csv    uma linha por caso, na mesma ordem

A meta registra a origem de cada caso (`id_origem`, `fonte_facto`, `tipo`,
`origem_sintomas`) e permite avaliar só com casos reais anotados à mão sem
que o mesmo relato apareça no treino.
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

RAW = RAIZ / "data" / "raw"
PROCESSED = RAIZ / "data" / "processed"
ANOTACOES = RAW / "anotacoes_piloto.csv"
DESCARTES = RAW / "descartes_piloto.csv"
EQUIPE = RAW / "casos_equipe.csv"

COLUNAS_META = ["id_caso", "id_origem", "fonte_facto", "tipo", "origem_sintomas"]


def separar_lista(valor) -> list[str]:
    """Converte 'a|b|c' em ['a', 'b', 'c']; vazio vira lista vazia."""
    if pd.isna(valor) or not str(valor).strip():
        return []
    return [item.strip() for item in str(valor).split("|") if item.strip()]


def tipo_do_caso(fonte_facto: str) -> str:
    """Classifica o relato do FACTO em real (survey, forums) ou sintético."""
    return "real" if fonte_facto in FONTES_REAIS else "sintetico_facto"


def linha_manual(falha: str, presentes, ausentes, sintomas: list[str]) -> dict:
    """Linha de um caso anotado: presente = 1, ausente = 0, resto desconhecido."""
    lista_presentes = separar_lista(presentes)
    lista_ausentes = separar_lista(ausentes)

    conflito = set(lista_presentes) & set(lista_ausentes)
    if conflito:
        raise ValueError(f"Sintomas marcados como presentes e ausentes: {sorted(conflito)}.")
    desconhecidos = (set(lista_presentes) | set(lista_ausentes)) - set(sintomas)
    if desconhecidos:
        raise ValueError(f"Sintomas não cadastrados: {sorted(desconhecidos)}.")

    linha = {"falha": falha, **{s: pd.NA for s in sintomas}}
    for s in lista_ausentes:
        linha[s] = 0
    for s in lista_presentes:
        linha[s] = 1
    return linha


def montar(
    facto: pd.DataFrame,
    anotacoes: pd.DataFrame,
    descartes: set[int],
    sintomas: list[str],
    equipe: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Devolve (base com vazios, meta), com uma linha por caso e na mesma ordem."""
    rotulos_invalidos = set(facto["rotulo_origem"]) - set(ROTULO_PARA_FALHA)
    if rotulos_invalidos:
        raise ValueError(f"Rótulos do FACTO fora do escopo: {sorted(rotulos_invalidos)}.")

    manuais = anotacoes.set_index("id_origem")
    ausentes_no_facto = set(manuais.index) - set(facto.index)
    if ausentes_no_facto:
        raise ValueError(f"IDs anotados que não estão no FACTO: {sorted(ausentes_no_facto)}.")
    if manuais.index.duplicated().any():
        raise ValueError("As anotações têm identificadores duplicados.")

    uteis = facto.loc[~facto.index.isin(descartes)]
    automaticos = marcar_sintomas(uteis["relato"], sintomas)

    linhas, metas = [], []
    for id_origem, caso in uteis.iterrows():
        falha = ROTULO_PARA_FALHA[caso["rotulo_origem"]]
        if id_origem in manuais.index:
            anotacao = manuais.loc[id_origem]
            linha = linha_manual(falha, anotacao["presentes"], anotacao["ausentes"], sintomas)
            origem = "manual"
        else:
            linha = {"falha": falha}
            for s in sintomas:
                linha[s] = 1 if automaticos.at[id_origem, s] else pd.NA
            origem = "automatico"
        linhas.append(linha)
        metas.append(
            {
                "id_origem": id_origem,
                "fonte_facto": caso["fonte"],
                "tipo": tipo_do_caso(caso["fonte"]),
                "origem_sintomas": origem,
            }
        )

    if equipe is not None:
        faltando = {"falha", "presentes", "ausentes"} - set(equipe.columns)
        if faltando:
            raise ValueError(f"Colunas ausentes em casos_equipe.csv: {sorted(faltando)}.")
        for caso in equipe.itertuples(index=False):
            if caso.falha not in set(ROTULO_PARA_FALHA.values()):
                raise ValueError(f"Falha desconhecida em casos_equipe.csv: {caso.falha}.")
            linhas.append(linha_manual(caso.falha, caso.presentes, caso.ausentes, sintomas))
            metas.append(
                {
                    "id_origem": pd.NA,
                    "fonte_facto": "",
                    "tipo": "inventado_equipe",
                    "origem_sintomas": "equipe",
                }
            )

    base = pd.DataFrame(linhas, columns=["falha", *sintomas])
    for s in sintomas:
        base[s] = pd.to_numeric(base[s], errors="coerce").astype("Int64")
    meta = pd.DataFrame(metas)
    meta["id_origem"] = meta["id_origem"].astype("Int64")
    meta.insert(0, "id_caso", range(1, len(meta) + 1))
    return base, meta[COLUNAS_META]


def validar(base: pd.DataFrame, meta: pd.DataFrame) -> None:
    """Confere os critérios mínimos antes de gravar."""
    if len(base) != len(meta):
        raise ValueError("Base e meta têm quantidades diferentes de casos.")
    contagem = base["falha"].value_counts()
    ausentes = set(ROTULO_PARA_FALHA.values()) - set(contagem.index)
    if ausentes:
        raise ValueError(f"Classes ausentes: {sorted(ausentes)}.")
    sintomas = base.columns.drop("falha")
    vazias = [s for s in sintomas if base[s].isna().all()]
    if vazias:
        raise ValueError(f"Sintomas que nenhum caso cita: {vazias}.")
    ids = meta["id_origem"].dropna()
    if ids.duplicated().any():
        raise ValueError("Há relatos do FACTO repetidos na base.")


def resumir(base: pd.DataFrame, meta: pd.DataFrame) -> str:
    sintomas = base.columns.drop("falha")
    sem_sintoma = int(base[sintomas].isna().all(axis=1).sum())
    linhas = [
        f"Casos: {len(base)} ({', '.join(f'{k}: {v}' for k, v in meta['tipo'].value_counts().items())})",
        f"Sintomas por origem: {', '.join(f'{k}: {v}' for k, v in meta['origem_sintomas'].value_counts().items())}",
        f"Casos sem nenhum sintoma citado: {sem_sintoma} ({sem_sintoma / len(base):.1%})",
        "Casos por falha:",
        *[f"  {falha}: {n}" for falha, n in base["falha"].value_counts().sort_index().items()],
    ]
    return "\n".join(linhas)


def executar(facto_csv: Path, equipe_csv: Path | None, saida: Path = PROCESSED) -> None:
    sintomas = ler_nomes_dos_sintomas()
    facto = carregar_facto(facto_csv)
    anotacoes = pd.read_csv(ANOTACOES, encoding="utf-8-sig")
    descartes = set(pd.read_csv(DESCARTES, encoding="utf-8-sig")["id_origem"])
    equipe = pd.read_csv(equipe_csv, encoding="utf-8-sig") if equipe_csv and equipe_csv.exists() else None

    base, meta = montar(facto, anotacoes, descartes, sintomas, equipe)
    validar(base, meta)

    saida.mkdir(parents=True, exist_ok=True)
    base.to_csv(saida / "base_ampla.csv", index=False, encoding="utf-8")
    base.fillna(0).astype({s: int for s in sintomas}).to_csv(
        saida / "base_ampla_treino.csv", index=False, encoding="utf-8"
    )
    meta.to_csv(saida / "base_ampla_meta.csv", index=False, encoding="utf-8")
    print(resumir(base, meta))
    print(f"\nArquivos gravados em {saida}: base_ampla.csv, base_ampla_treino.csv, base_ampla_meta.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Monta a base ampla de treino a partir do FACTO.")
    parser.add_argument("--facto", type=Path, default=FACTO_PADRAO, help="FACTO.csv completo.")
    parser.add_argument(
        "--equipe", type=Path, nargs="?", const=EQUIPE, default=None,
        help="casos_equipe.csv (padrão ao usar a opção sem caminho: data/raw/casos_equipe.csv).",
    )
    args = parser.parse_args()
    executar(args.facto, args.equipe)
