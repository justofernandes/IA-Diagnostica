from pathlib import Path

import numpy as np
import pytest

from scripts.comparar_estrategias import pct, repetir, simular
from src.modelo import treinar_modelo


@pytest.fixture
def modelo():
    csv = Path(__file__).resolve().parents[1] / "data/processed/dataset_exemplo.csv"
    return treinar_modelo(csv, alpha=1, caminho_saida=None)


@pytest.fixture
def casos(modelo):
    respostas = {s: "nao" for s in modelo.feature_names_in_}
    respostas["desliga_em_tarefa_pesada"] = "sim"
    return [(respostas, "superaquecimento"), (respostas, "falha_ram")]


def test_simular_conta_acertos_top3_e_perguntas(modelo, casos):
    acertos, top3, perguntas = simular(modelo, casos, "ganho", tau=1.0, delta=0.0, n_max=2)

    assert acertos == 1  # o mesmo relato rotulado com duas falhas só acerta uma
    assert top3 == 2
    assert perguntas == 4  # duas perguntas por caso


def test_repetir_so_varia_para_estrategia_aleatoria(modelo, casos):
    assert repetir(modelo, casos, "ganho", 5).shape == (1, 3)
    assert repetir(modelo, casos, "fixa", 5).shape == (1, 3)
    assert repetir(modelo, casos, "aleatoria", 5).shape == (5, 3)


def test_repeticoes_sao_reprodutiveis(modelo, casos):
    a = repetir(modelo, casos, "aleatoria", 4)
    b = repetir(modelo, casos, "aleatoria", 4)

    assert np.array_equal(a, b)


def test_pct_mostra_desvio_so_com_varias_repeticoes():
    assert pct(np.array([0.5])) == "50.0%"
    assert pct(np.array([0.4, 0.6])) == "50.0% (±10.0)"
