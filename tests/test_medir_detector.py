import pandas as pd
import pytest

from scripts.medir_detector import anotados_como_matriz, comparar

SINTOMAS = ["nao_liga", "sem_som"]


def anotacoes(linhas):
    return pd.DataFrame(linhas, columns=["id_origem", "presentes", "ausentes", "observacao"])


def test_anotados_como_matriz_marca_so_presentes():
    matriz = anotados_como_matriz(anotacoes([(1, "nao_liga", "sem_som", ""), (2, "", "", "")]), SINTOMAS)
    assert matriz.loc[1].tolist() == [True, False]
    assert matriz.loc[2].tolist() == [False, False]


def test_anotados_como_matriz_rejeita_sintoma_desconhecido():
    with pytest.raises(ValueError, match="não cadastrados"):
        anotados_como_matriz(anotacoes([(1, "inventado", "", "")]), SINTOMAS)


def test_comparar_conta_acertos_e_erros():
    manual = pd.DataFrame({"nao_liga": [True, True, False, False], "sem_som": [False, False, True, False]}, index=[1, 2, 3, 4])
    detectado = pd.DataFrame({"nao_liga": [True, False, True, False], "sem_som": [False, False, True, False]}, index=[1, 2, 3, 4])
    tabela = comparar(manual, detectado).set_index("sintoma")
    assert tabela.loc["nao_liga", ["acertos", "falsos_positivos", "falsos_negativos"]].tolist() == [1, 1, 1]
    assert tabela.loc["nao_liga", "precisao"] == 0.5
    assert tabela.loc["sem_som", "revocacao"] == 1.0
    assert tabela.loc["TOTAL", "acertos"] == 2
    assert tabela.loc["TOTAL", "precisao"] == pytest.approx(2 / 3)


def test_comparar_sintoma_nunca_detectado_tem_precisao_indefinida():
    manual = pd.DataFrame({"nao_liga": [True, False]}, index=[1, 2])
    detectado = pd.DataFrame({"nao_liga": [False, False]}, index=[1, 2])
    tabela = comparar(manual, detectado).set_index("sintoma")
    assert pd.isna(tabela.loc["nao_liga", "precisao"])
    assert tabela.loc["nao_liga", "revocacao"] == 0.0
