import pandas as pd
import pytest

from scripts.amostra_facto import (
    calcular_cobertura,
    carregar_facto,
    contar_negacoes,
    marcar_sintomas,
    sortear_amostra,
)


def criar_facto(pasta, linhas):
    caminho = pasta / "FACTO.csv"
    texto = ";content;label;source\r\n" + "".join(f"{linha}\r\n" for linha in linhas)
    caminho.write_text(texto, encoding="utf-8")
    return caminho


def casos(rotulos_e_fontes, por_grupo):
    linhas = []
    for rotulo, fonte in rotulos_e_fontes:
        for n in range(por_grupo):
            linhas.append(
                {"id_origem": len(linhas), "relato": f"relato {n}", "rotulo_origem": rotulo, "fonte": fonte}
            )
    return pd.DataFrame(linhas)


def test_carrega_facto_com_ponto_e_virgula_e_aspas_soltas(tmp_path):
    caminho = criar_facto(
        tmp_path,
        [
            "0;My PC won't turn on;Motherboard;survey",
            "1;Error says 'unknown_user' and \"nothing else\";Storage;synthetic",
        ],
    )

    dados = carregar_facto(caminho)

    assert list(dados.columns) == ["id_origem", "relato", "rotulo_origem", "fonte"]
    assert list(dados["id_origem"]) == [0, 1]
    assert dados.loc[1, "rotulo_origem"] == "Storage"
    assert "unknown_user" in dados.loc[1, "relato"]


def test_recusa_facto_sem_coluna_esperada(tmp_path):
    caminho = tmp_path / "FACTO.csv"
    caminho.write_text(";content;label\r\n0;texto;Audio\r\n", encoding="utf-8")

    with pytest.raises(ValueError, match="source"):
        carregar_facto(caminho)


def test_recusa_relato_vazio(tmp_path):
    caminho = criar_facto(tmp_path, ["0; ;Audio;survey"])

    with pytest.raises(ValueError, match="vazios"):
        carregar_facto(caminho)


def test_amostra_tem_o_mesmo_numero_por_grupo():
    dados = casos([("Audio", "survey"), ("Audio", "forums"), ("Network", "survey")], 6)

    amostra = sortear_amostra(dados, por_grupo=2)

    assert len(amostra) == 6
    assert (amostra.groupby(["rotulo_origem", "fonte"]).size() == 2).all()


def test_amostra_e_reproduzivel_com_a_mesma_semente():
    dados = casos([("Audio", "survey"), ("Network", "forums")], 10)

    primeira = sortear_amostra(dados, por_grupo=3, semente=7)
    segunda = sortear_amostra(dados, por_grupo=3, semente=7)

    assert list(primeira["id_origem"]) == list(segunda["id_origem"])


def test_amostra_recusa_grupo_pequeno():
    dados = casos([("Audio", "survey")], 2)

    with pytest.raises(ValueError, match="Audio / survey"):
        sortear_amostra(dados, por_grupo=3)


def test_marca_sintomas_citados():
    relatos = pd.Series(["My laptop is overheating", "I can't hear any sound", "Mouse issue"])

    marcas = marcar_sintomas(relatos)

    assert marcas.loc[0, "superaquecimento"]
    assert marcas.loc[1, "sem_som"]
    assert not marcas.loc[2, "sem_som"]


def test_conta_negacoes_explicitas():
    relatos = pd.Series(["It beeps and shows an error", "No beeps at all", "It is slow"])

    assert contar_negacoes(relatos) == 1


def test_cobertura_separa_fontes_reais_e_sinteticas():
    dados = pd.DataFrame(
        {
            "id_origem": [0, 1, 2, 3],
            "relato": ["a", "b", "c", "d"],
            "rotulo_origem": ["Audio", "Audio", "Network", "Network"],
            "fonte": ["survey", "synthetic", "forums", "synthetic"],
        }
    )
    marcas = pd.DataFrame({"sem_som": [True, True, False, False]})

    cobertura = calcular_cobertura(dados, marcas).iloc[0]

    assert cobertura["relatos_que_citam"] == 2
    assert cobertura["pct_reais"] == 50.0
    assert cobertura["pct_sinteticos"] == 50.0
    assert cobertura["classe_mais_associada"] == "Audio"
    assert cobertura["pct_na_classe"] == 100.0
