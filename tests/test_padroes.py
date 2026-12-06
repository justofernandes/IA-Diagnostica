"""Garante que os valores padrão do código e os textos da documentação continuam iguais."""

from pathlib import Path

import pandas as pd

from src.modelo import CSV_TREINO_PADRAO, treinar_modelo
from src.motor import DELTA_PADRAO, N_MAX_PADRAO, TAU_PADRAO, Entrevista

RAIZ = Path(__file__).resolve().parents[1]


def ler(caminho: str) -> str:
    return (RAIZ / caminho).read_text(encoding="utf-8")


def virgula(valor: float) -> str:
    return f"{valor:g}".replace(".", ",")


def test_entrevista_usa_os_padroes_do_projeto():
    modelo = treinar_modelo(RAIZ / CSV_TREINO_PADRAO, caminho_saida=None)
    parametros = Entrevista(modelo).historico()["parametros"]
    assert parametros == {"tau": TAU_PADRAO, "delta": DELTA_PADRAO, "n_max": N_MAX_PADRAO}


def test_padroes_batem_com_a_validacao_registrada_no_relatorio_de_entrevistas():
    texto = ler("docs/avaliacao_entrevistas.md")
    assert f"`tau={TAU_PADRAO}`, `delta={DELTA_PADRAO}` e `n_max={N_MAX_PADRAO}`" in texto


def test_padroes_aparecem_nos_textos_da_documentacao():
    frase = f"τ = {virgula(TAU_PADRAO)}, Δ = {virgula(DELTA_PADRAO)} e n_max = {N_MAX_PADRAO}"
    assert frase in ler("README.md")
    assert frase in ler("docs/relatorio.md")
    exemplo = f"Entrevista(modelo, tau={TAU_PADRAO}, delta={DELTA_PADRAO}, n_max={N_MAX_PADRAO})"
    assert exemplo in ler("docs/formato_historico.md")


def test_treino_padrao_usa_a_base_ampla_completa():
    dados = pd.read_csv(RAIZ / CSV_TREINO_PADRAO)
    assert len(dados) == 841
    assert dados["falha"].nunique() == 8
    assert set(dados.drop(columns="falha").stack().unique()) <= {0, 1}


def test_relatorio_nao_tem_pendencias():
    assert "[A PREENCHER]" not in ler("docs/relatorio.md")
