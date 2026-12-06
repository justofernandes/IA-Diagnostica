from collections import Counter

import pytest

from scripts import simular_entrevistas as sim
from scripts.avaliar_base_ampla import carregar_base, mascara_teste
from src.modelo import treinar_modelo


def metricas(acuracia, perguntas, top3=0.8):
    return sim.Metricas(acuracia, top3, perguntas, Counter())


def validacao_exemplo():
    """Três combinações: a de maior acurácia pergunta mais, e a barata fica a 0,5 ponto dela."""
    def cenarios(acuracia, perguntas):
        return {taxa: metricas(acuracia, perguntas) for taxa in sim.CENARIOS}

    return {
        (0.8, 0.1, 27): cenarios(0.545, 22.0),
        (0.5, 0.1, 20): cenarios(0.540, 13.0),
        (0.5, 0.1, 10): cenarios(0.500, 7.0),
    }


def test_ordenar_parametros_vai_da_maior_acuracia_para_a_menor():
    assert sim.ordenar_parametros(validacao_exemplo()) == [(0.8, 0.1, 27), (0.5, 0.1, 20), (0.5, 0.1, 10)]


def test_escolher_parametros_sem_tolerancia_mantem_a_maior_acuracia():
    assert sim.escolher_parametros(validacao_exemplo()) == (0.8, 0.1, 27)


def test_escolher_parametros_com_tolerancia_prefere_menos_perguntas():
    assert sim.escolher_parametros(validacao_exemplo(), tolerancia=0.01) == (0.5, 0.1, 20)
    # A combinação de 7 perguntas perde 4,5 pontos e continua fora da margem.
    assert sim.escolher_parametros(validacao_exemplo(), tolerancia=0.05) == (0.5, 0.1, 10)


def test_escolher_parametros_desempata_empate_exato_por_menos_perguntas():
    validacao = {
        (0.8, 0.1, 27): {taxa: metricas(0.5, 20.0) for taxa in sim.CENARIOS},
        (0.5, 0.1, 27): {taxa: metricas(0.5, 15.0) for taxa in sim.CENARIOS},
    }
    assert sim.escolher_parametros(validacao) == (0.5, 0.1, 27)


def test_tabela_parametros_marca_a_escolhida_mesmo_fora_do_limite():
    escolhida = (0.5, 0.1, 10)
    tabela = sim.tabela_parametros(validacao_exemplo(), limite=1, escolhidos=escolhida)
    linhas = tabela.splitlines()
    assert len(linhas) == 2 + 2  # cabeçalho + a melhor + a escolhida
    assert "escolhida" in linhas[-1] and "| 10 |" in linhas[-1]


def test_comparar_com_maior_acuracia():
    validacao = validacao_exemplo()
    assert "também é a de maior acurácia" in sim.comparar_com_maior_acuracia(validacao, (0.8, 0.1, 27))
    texto = sim.comparar_com_maior_acuracia(validacao, (0.5, 0.1, 20))
    assert "0.5 pontos percentuais" in texto and "9.0 perguntas" in texto


def test_carregar_base_ampla_separa_treino_e_teste_reais():
    treino, teste = sim.carregar_base_ampla(sim.RAIZ / "data/processed")
    assert len(treino) + len(teste) == 841
    assert "falha" in teste.columns and teste.drop(columns="falha").isna().any().any()
    _, _, meta = carregar_base()
    assert len(teste) == int(mascara_teste(meta).sum())


def test_sem_limite_de_confianca_o_simulador_reproduz_a_ficha_completa(monkeypatch):
    """Com tau = 1 a entrevista pergunta os 27 sintomas, como a ficha completa do classificador."""
    monkeypatch.setattr(sim, "CENARIOS", (0.0,))
    monkeypatch.setattr(sim, "CONFIGURACOES_AMPLA", ((1.0, 0.0, 27),))
    r = sim.rodar("ampla")

    treino, teste = sim.carregar_base_ampla(sim.RAIZ / "data/processed")
    modelo = treinar_modelo(treino.fillna(0), caminho_saida=None)
    x, y = teste.fillna(0).drop(columns="falha"), teste["falha"]
    esperado = float((modelo.predict(x) == y).mean())

    resultado = r["teste"][0.0]
    assert resultado.acuracia == pytest.approx(esperado)
    assert resultado.media_perguntas == pytest.approx(27.0)
    assert r["escolhidos"] == (1.0, 0.0, 27)
    assert r["tamanhos"] == (len(treino), len(teste))
    assert r["teste_aberto"] is not None

