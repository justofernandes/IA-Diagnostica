import json
from itertools import product
from pathlib import Path

import pandas as pd
import pytest

from src.modelo import treinar_modelo
from src.motor import Entrevista, calcular_ranking, escolher_proxima_pergunta, probabilidades


@pytest.fixture
def modelo():
    csv = Path(__file__).resolve().parents[1] / "data/processed/dataset_exemplo.csv"
    return treinar_modelo(csv, alpha=1, caminho_saida=None)


@pytest.mark.parametrize("respostas", [{}, {"desliga_em_tarefa_pesada": None}])
def test_sem_respostas_conhecidas_usa_probabilidades_iniciais(modelo, respostas):
    assert probabilidades(modelo, respostas) == pytest.approx([1 / 3] * 3)


def test_sim_para_desligamento_favorece_superaquecimento(modelo):
    ranking = calcular_ranking(modelo, {"desliga_em_tarefa_pesada": 1})

    assert ranking[0][0] == "superaquecimento"
    assert dict(ranking) == pytest.approx(
        {"superaquecimento": 3 / 7, "falha_ram": 2 / 7, "falha_rede": 2 / 7}
    )


def test_resposta_parcial_reproduz_exemplo_e_ignora_nao_sei(modelo):
    ranking = calcular_ranking(modelo, {"bipes_ao_ligar": 1})

    assert dict(ranking) == pytest.approx(
        {"falha_ram": 0.6, "falha_rede": 0.2, "superaquecimento": 0.2}
    )
    assert ranking == calcular_ranking(
        modelo, {"bipes_ao_ligar": 1, "conexao_cai": None}
    )


def test_todas_as_combinacoes_completas_concordam_com_predict_proba(modelo):
    colunas = modelo.feature_names_in_
    for valores in product((0, 1), repeat=len(colunas)):
        respostas = dict(zip(colunas, valores))
        esperado = modelo.predict_proba(pd.DataFrame([respostas]))[0]

        assert probabilidades(modelo, respostas) == pytest.approx(esperado)
        ordem_inversa = dict(reversed(respostas.items()))
        assert probabilidades(modelo, ordem_inversa).tolist() == probabilidades(
            modelo, respostas
        ).tolist()


@pytest.mark.parametrize("valor", [2, "sim", float("nan")])
def test_recusa_respostas_invalidas(modelo, valor):
    with pytest.raises(ValueError, match="deve ser 0, 1 ou None"):
        probabilidades(modelo, {"desliga_em_tarefa_pesada": valor})


def test_escolhe_primeira_pergunta_pelo_ganho_de_informacao(modelo):
    pergunta, ganhos = escolher_proxima_pergunta(modelo, {})

    assert pergunta == "bipes_ao_ligar"
    assert ganhos == pytest.approx(
        {"bipes_ao_ligar": 0.168591, "conexao_cai": 0.125815, "desliga_em_tarefa_pesada": 0.042776},
        abs=1e-6,
    )


def test_recalcula_ganhos_e_exclui_perguntas_ja_feitas(modelo):
    pergunta, ganhos = escolher_proxima_pergunta(modelo, {"bipes_ao_ligar": 1})
    assert pergunta == "conexao_cai"
    assert ganhos == pytest.approx(
        {"conexao_cai": 0.121928, "desliga_em_tarefa_pesada": 0.030519}, abs=1e-6
    )

    respondidas = {"bipes_ao_ligar": 1, "conexao_cai": None}
    pergunta, ganhos_restantes = escolher_proxima_pergunta(modelo, respondidas)
    assert pergunta == "desliga_em_tarefa_pesada"
    assert ganhos_restantes == {pergunta: ganhos[pergunta]}


def test_sem_perguntas_disponiveis_retorna_none(modelo):
    respostas = dict.fromkeys(modelo.feature_names_in_)

    assert escolher_proxima_pergunta(modelo, respostas) == (None, {})


def test_resolve_empate_pela_ordem_das_colunas():
    dados = pd.DataFrame({"falha": ["a", "b"], "z": [1, 0], "a": [1, 0]})
    modelo = treinar_modelo(dados, caminho_saida=None)

    pergunta, ganhos = escolher_proxima_pergunta(modelo, {})

    assert ganhos["z"] == ganhos["a"]
    assert pergunta == "z"


def test_entrevista_para_por_confianca_antes_do_limite(modelo):
    entrevista = Entrevista(modelo, tau=0.55, delta=0.3, n_max=1)

    assert entrevista.proxima_pergunta() == "bipes_ao_ligar"
    entrevista.responder("sim")

    assert entrevista.terminou()
    assert entrevista.proxima_pergunta() is None
    assert entrevista.historico()["parada"] == "confianca"
    assert len(entrevista.historico()["hipoteses"]) == 3
    resultado = entrevista.resultado()
    assert len(resultado) == 1
    assert dict(resultado) == pytest.approx({"falha_ram": 0.6})


def test_entrevista_conta_nao_sei_e_respeita_margem(modelo):
    entrevista = Entrevista(modelo, tau=0.55, delta=0.5, n_max=2)

    assert entrevista.proxima_pergunta() == "bipes_ao_ligar"
    entrevista.responder("sim")
    assert not entrevista.terminou()
    assert entrevista.proxima_pergunta() == "conexao_cai"
    entrevista.responder("nao_sei")

    historico = entrevista.historico()
    assert historico["parada"] == "limite_perguntas"
    assert len(historico["rodadas"]) == 2
    ultima = historico["rodadas"][-1]
    assert ultima["antes"] == ultima["depois"]
    assert len(entrevista.resultado()) == 3


def test_entrevista_completa_reproduz_historico_de_exemplo(modelo):
    caminho = Path(__file__).resolve().parents[1] / "data/processed/sessao_exemplo.json"
    exemplo = json.loads(caminho.read_text(encoding="utf-8"))
    entrevista = Entrevista(modelo, **exemplo["parametros"])

    assert entrevista.resultado() is None
    assert entrevista.historico()["rodadas"] == []
    for rodada in exemplo["rodadas"]:
        assert entrevista.proxima_pergunta() == rodada["sintoma"]
        assert entrevista.proxima_pergunta() == rodada["sintoma"]
        entrevista.responder(rodada["resposta"])

    historico = entrevista.historico()
    assert json.loads(json.dumps(historico)) == historico
    assert historico.keys() == exemplo.keys()
    assert historico["versao"] == exemplo["versao"]
    assert historico["parametros"] == exemplo["parametros"]
    assert historico["parada"] == exemplo["parada"] == "sem_perguntas"
    assert entrevista.terminou()
    assert entrevista.proxima_pergunta() is None
    assert [falha for falha, _ in historico["hipoteses"]] == [
        falha for falha, _ in exemplo["hipoteses"]
    ]
    assert dict(historico["hipoteses"]) == pytest.approx(dict(exemplo["hipoteses"]), abs=1e-5)
    for atual, esperado in zip(historico["rodadas"], exemplo["rodadas"], strict=True):
        assert atual.keys() == esperado.keys()
        for campo in ("n", "sintoma", "resposta"):
            assert atual[campo] == esperado[campo]
        for campo in ("antes", "depois", "ganhos"):
            assert atual[campo] == pytest.approx(esperado[campo], abs=1e-5)


def test_resposta_invalida_preserva_pergunta_pendente(modelo):
    entrevista = Entrevista(modelo)
    with pytest.raises(ValueError, match="Solicite uma pergunta"):
        entrevista.responder("sim")

    pergunta = entrevista.proxima_pergunta()
    with pytest.raises(ValueError, match="A resposta deve ser"):
        entrevista.responder("talvez")

    assert entrevista.historico()["rodadas"] == []
    assert entrevista.proxima_pergunta() == pergunta


def test_sorteio_apenas_na_primeira_pergunta(modelo, monkeypatch):
    sorteios = []

    def sortear(opcoes):
        sorteios.append(opcoes)
        return "desliga_em_tarefa_pesada"

    monkeypatch.setattr("src.motor.choice", sortear)
    entrevista = Entrevista(modelo, sortear_primeira=True)
    assert entrevista.proxima_pergunta() == entrevista.proxima_pergunta() == "desliga_em_tarefa_pesada"
    entrevista.responder("nao_sei")
    assert entrevista.proxima_pergunta() == "bipes_ao_ligar"
    assert sorteios == [list(modelo.feature_names_in_)]
    assert entrevista.historico()["parametros"]["sortear_primeira"] is True


def test_estrategia_fixa_segue_a_ordem_das_colunas(modelo):
    entrevista = Entrevista(modelo, estrategia="fixa")
    colunas = list(modelo.feature_names_in_)

    assert entrevista.proxima_pergunta() == colunas[0]
    entrevista.responder("nao")
    assert entrevista.proxima_pergunta() == colunas[1]
    assert entrevista.historico()["parametros"]["estrategia"] == "fixa"


def test_estrategia_aleatoria_sorteia_entre_as_perguntas_restantes(modelo, monkeypatch):
    sorteios = []

    def sortear(opcoes):
        sorteios.append(opcoes)
        return opcoes[-1]

    monkeypatch.setattr("src.motor.choice", sortear)
    entrevista = Entrevista(modelo, estrategia="aleatoria")
    colunas = list(modelo.feature_names_in_)

    assert entrevista.proxima_pergunta() == colunas[-1]
    entrevista.responder("nao_sei")
    assert entrevista.proxima_pergunta() == colunas[-2]
    assert sorteios[1] == colunas[:-1]
    assert entrevista.historico()["parametros"]["estrategia"] == "aleatoria"


def test_estrategia_padrao_e_ganho_e_nao_aparece_no_historico(modelo):
    entrevista = Entrevista(modelo)
    pergunta, _ = escolher_proxima_pergunta(modelo, {})

    assert entrevista.proxima_pergunta() == pergunta
    assert "estrategia" not in entrevista.historico()["parametros"]


def test_estrategia_invalida_e_recusada(modelo):
    with pytest.raises(ValueError, match="estratégia"):
        Entrevista(modelo, estrategia="chute")
