import numpy as np
import pandas as pd
import pytest

from scripts.avaliar_base_ampla import (
    acertos_top,
    avaliar,
    carregar_base,
    conferir_sem_vazamento,
    escolher_alpha,
    gerar_relatorio,
    intervalo_wilson,
    mascara_teste,
    ranking_entrevista,
    ranking_ficha_completa,
    resumir_modo,
)
from src.modelo import treinar_modelo


def meta_exemplo():
    return pd.DataFrame(
        {
            "id_caso": [1, 2, 3, 4],
            "id_origem": [10, 11, 12, 13],
            "tipo": ["real", "real", "sintetico_facto", "real"],
            "origem_sintomas": ["manual", "automatico", "manual", "manual"],
        }
    )


def test_mascara_teste_so_pega_reais_anotados_a_mao():
    assert mascara_teste(meta_exemplo()).tolist() == [True, False, False, True]


def test_conferir_sem_vazamento_detecta_relato_nos_dois_lados():
    meta = meta_exemplo()
    meta.loc[1, "id_origem"] = 10  # o mesmo relato do teste aparece no treino
    with pytest.raises(ValueError, match="treino e no teste"):
        conferir_sem_vazamento(meta, mascara_teste(meta))


def test_conferir_sem_vazamento_rejeita_teste_vazio():
    meta = meta_exemplo()
    with pytest.raises(ValueError, match="vazio"):
        conferir_sem_vazamento(meta, pd.Series([False] * 4))


def test_intervalo_wilson():
    baixo, alto = intervalo_wilson(50, 100)
    assert baixo < 0.5 < alto
    assert 0.40 < baixo < 0.41 and 0.59 < alto < 0.60
    assert intervalo_wilson(0, 10)[0] == 0.0
    assert intervalo_wilson(10, 10)[1] == 1.0
    assert intervalo_wilson(0, 0) == (0.0, 0.0)


def test_escolher_alpha_devolve_um_dos_candidatos_e_as_notas():
    rng = np.random.default_rng(0)
    y = pd.Series(["a", "b"] * 30)
    x = pd.DataFrame({"s1": (y == "a").astype(int), "s2": rng.integers(0, 2, 60)})
    melhor, notas = escolher_alpha(x, y, alphas=(0.5, 1.0), n_dobras=3)
    assert melhor in (0.5, 1.0)
    assert set(notas) == {0.5, 1.0}
    assert all(0 <= n <= 1 for n in notas.values())


def modelo_pequeno():
    dados = pd.DataFrame(
        {
            "falha": ["f1"] * 5 + ["f2"] * 5 + ["f3"] * 5,
            "a": [1] * 5 + [0] * 10,
            "b": [0] * 5 + [1] * 5 + [0] * 5,
            "c": [0] * 10 + [1] * 5,
        }
    )
    return treinar_modelo(dados, caminho_saida=None)


def test_ranking_entrevista_ignora_vazios_e_usa_respostas_conhecidas():
    modelo = modelo_pequeno()
    x = pd.DataFrame({"a": [1, pd.NA], "b": [pd.NA, 1], "c": [pd.NA, pd.NA]}, dtype="Int64")
    ranking = ranking_entrevista(modelo, x)
    assert ranking[0][0] == "f1"
    assert ranking[1][0] == "f2"
    assert all(len(r) == 3 for r in ranking)


def test_ranking_ficha_completa_e_acertos_top():
    modelo = modelo_pequeno()
    x = pd.DataFrame({"a": [0, 1], "b": [0, 0], "c": [1, 0]})
    ranking = ranking_ficha_completa(modelo, x)
    assert [r[0] for r in ranking] == ["f3", "f1"]
    y = pd.Series(["f3", "f2"])
    assert acertos_top(ranking, y, 1).tolist() == [True, False]
    assert acertos_top(ranking, y, 3).tolist() == [True, True]
    resumo = resumir_modo(ranking, y)
    assert resumo["n"] == 2 and resumo["top1"] == 0.5 and resumo["top3"] == 1.0


def test_resumir_modo_com_filtro():
    ranking = [["a", "b"], ["b", "a"], ["a", "b"]]
    y = pd.Series(["a", "a", "b"])
    resumo = resumir_modo(ranking, y, np.array([True, True, False]))
    assert resumo["n"] == 2 and resumo["top1"] == 0.5


# Testes com os arquivos versionados da base ampla.
def test_base_ampla_versionada_tem_teste_real_sem_vazamento():
    _, binaria, meta = carregar_base()
    teste = mascara_teste(meta)
    conferir_sem_vazamento(meta, teste)
    assert teste.sum() > 0
    assert set(meta.loc[teste, "tipo"]) == {"real"}
    assert set(meta.loc[teste, "origem_sintomas"]) == {"manual"}
    assert set(binaria.drop(columns="falha").stack().unique()) <= {0, 1}


def test_avaliar_gera_metricas_coerentes():
    resultado = avaliar()
    assert resultado["n_teste"] + resultado["n_treino"] == 841
    for modo in ("ficha", "entrevista"):
        for grupo in ("todos", "citam"):
            r = resultado[modo][grupo]
            assert 0 <= r["top1"] <= r["top3"] <= 1
            assert r["ic"][0] <= r["top1"] <= r["ic"][1]
    assert resultado["ficha"]["todos"]["top1"] > resultado["baseline"]


def test_relatorio_tem_as_secoes_principais():
    texto = gerar_relatorio(avaliar())
    for trecho in ("Como foi feita a avaliação", "Escolha do alpha", "Por falha", "Limitações", "Baseline"):
        assert trecho in texto
