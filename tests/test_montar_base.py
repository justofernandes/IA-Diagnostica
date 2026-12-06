import pandas as pd
import pytest

from scripts.montar_base import (
    linha_manual,
    montar,
    resumir,
    separar_lista,
    tipo_do_caso,
    validar,
)
from scripts.sintomas_facto import ROTULO_PARA_FALHA

SINTOMAS = ["nao_liga", "sem_som", "wifi_nao_conecta"]


def criar_facto():
    """Um relato por rótulo do escopo; o primeiro cita 'sem_som'."""
    relatos = {
        "Audio": ("I get no sound from my speakers", "survey"),
        "Network": ("The wifi is fine", "forums"),
        "Memory": ("Everything is fine", "synthetic"),
        "Battery": ("Everything is fine", "survey"),
        "CPU/FAN/Heatsink": ("Everything is fine", "survey"),
        "Motherboard": ("My computer won't turn on at all", "forums"),
        "Storage": ("Everything is fine", "synthetic"),
        "Video Card": ("Everything is fine", "survey"),
    }
    linhas = [
        {"relato": texto, "rotulo_origem": rotulo, "fonte": fonte}
        for rotulo, (texto, fonte) in relatos.items()
    ]
    return pd.DataFrame(linhas, index=range(100, 100 + len(linhas)))


def anotacoes(linhas=()):
    return pd.DataFrame(
        list(linhas), columns=["id_origem", "presentes", "ausentes", "observacao"]
    )


def test_separar_lista():
    assert separar_lista("a|b | c") == ["a", "b", "c"]
    assert separar_lista(None) == []
    assert separar_lista("") == []
    assert separar_lista(float("nan")) == []


def test_tipo_do_caso():
    assert tipo_do_caso("survey") == "real"
    assert tipo_do_caso("forums") == "real"
    assert tipo_do_caso("synthetic") == "sintetico_facto"


def test_linha_manual_marca_presentes_e_ausentes():
    linha = linha_manual("falha_audio", "sem_som", "nao_liga", SINTOMAS)
    assert linha["sem_som"] == 1
    assert linha["nao_liga"] == 0
    assert pd.isna(linha["wifi_nao_conecta"])


def test_linha_manual_rejeita_conflito_e_sintoma_desconhecido():
    with pytest.raises(ValueError, match="presentes e ausentes"):
        linha_manual("falha_audio", "sem_som", "sem_som", SINTOMAS)
    with pytest.raises(ValueError, match="não cadastrados"):
        linha_manual("falha_audio", "inventado", None, SINTOMAS)


def test_montar_usa_detector_para_casos_sem_anotacao():
    base, meta = montar(criar_facto(), anotacoes(), set(), SINTOMAS)
    assert len(base) == 8
    audio = base.loc[base["falha"] == "falha_audio"].iloc[0]
    assert audio["sem_som"] == 1
    assert pd.isna(audio["nao_liga"])
    assert set(meta["origem_sintomas"]) == {"automatico"}


def test_montar_prefere_anotacao_manual_ao_detector():
    manual = anotacoes([(100, "nao_liga", "sem_som", "")])
    base, meta = montar(criar_facto(), manual, set(), SINTOMAS)
    audio = base.loc[base["falha"] == "falha_audio"].iloc[0]
    assert audio["nao_liga"] == 1
    assert audio["sem_som"] == 0
    assert meta.loc[meta["id_origem"] == 100, "origem_sintomas"].item() == "manual"


def test_montar_exclui_descartes():
    base, meta = montar(criar_facto(), anotacoes(), {100, 101}, SINTOMAS)
    assert len(base) == 6
    assert not meta["id_origem"].isin([100, 101]).any()


def test_montar_rejeita_id_anotado_fora_do_facto():
    with pytest.raises(ValueError, match="não estão no FACTO"):
        montar(criar_facto(), anotacoes([(999, "sem_som", "", "")]), set(), SINTOMAS)


def test_montar_rejeita_rotulo_fora_do_escopo():
    facto = criar_facto()
    facto.loc[100, "rotulo_origem"] = "Operating System"
    with pytest.raises(ValueError, match="fora do escopo"):
        montar(facto, anotacoes(), set(), SINTOMAS)


def test_montar_registra_tipo_e_ordem_do_facto():
    base, meta = montar(criar_facto(), anotacoes(), set(), SINTOMAS)
    assert meta["id_origem"].tolist() == list(range(100, 108))
    assert meta["id_caso"].tolist() == list(range(1, 9))
    assert meta.loc[meta["id_origem"] == 102, "tipo"].item() == "sintetico_facto"
    assert meta.loc[meta["id_origem"] == 100, "tipo"].item() == "real"


def test_montar_acrescenta_casos_da_equipe_ao_final():
    equipe = pd.DataFrame(
        [{"falha": "falha_rede", "presentes": "wifi_nao_conecta", "ausentes": "", "observacao": "", "relato": "x"}]
    )
    base, meta = montar(criar_facto(), anotacoes(), set(), SINTOMAS, equipe)
    assert len(base) == 9
    assert meta.iloc[-1]["tipo"] == "inventado_equipe"
    assert pd.isna(meta.iloc[-1]["id_origem"])
    assert base.iloc[-1]["wifi_nao_conecta"] == 1


def test_montar_rejeita_falha_desconhecida_da_equipe():
    equipe = pd.DataFrame(
        [{"falha": "falha_xyz", "presentes": "", "ausentes": "", "observacao": "", "relato": ""}]
    )
    with pytest.raises(ValueError, match="Falha desconhecida"):
        montar(criar_facto(), anotacoes(), set(), SINTOMAS, equipe)


def test_nunca_grava_texto_do_relato_na_base_nem_na_meta():
    base, meta = montar(criar_facto(), anotacoes(), set(), SINTOMAS)
    assert "relato" not in base.columns
    assert "relato" not in meta.columns


def test_validar_aceita_base_completa_e_resumir_funciona():
    base, meta = montar(criar_facto(), anotacoes([(103, "wifi_nao_conecta|nao_liga", "", "")]), set(), SINTOMAS)
    validar(base, meta)
    assert "Casos: 8" in resumir(base, meta)


def test_validar_rejeita_classe_ausente():
    base, meta = montar(criar_facto(), anotacoes([(103, "wifi_nao_conecta|nao_liga", "", "")]), set(), SINTOMAS)
    with pytest.raises(ValueError, match="Classes ausentes"):
        validar(base.iloc[:7], meta.iloc[:7])


def test_validar_rejeita_sintoma_que_ninguem_cita():
    base, meta = montar(criar_facto(), anotacoes(), set(), SINTOMAS)
    with pytest.raises(ValueError, match="nenhum caso cita"):
        validar(base, meta)


def test_escopo_cobre_as_oito_falhas():
    assert len(set(ROTULO_PARA_FALHA.values())) == 8
