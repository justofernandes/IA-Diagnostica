import pandas as pd
import pytest

from scripts.cobertura_sintomas import calcular, carregar_matriz_esperada
from scripts.sintomas_facto import (
    ROTULO_PARA_FALHA,
    SINTOMAS,
    cita_sintoma,
    ler_nomes_dos_sintomas,
    marcar_sintomas,
)

# (sintoma, relato que deve citar, relato parecido que não deve citar)
CASOS = [
    ("nao_liga", "My computer won't turn on at all", "My computer turns on but the screen is black"),
    ("bipes_ao_ligar", "There is a continuous beeping sound at power up", "No sound comes from my speakers"),
    ("desliga_sozinho", "My computer randomly shuts down", "I tried restarting my router"),
    ("desliga_sozinho", "My computer is restarting", "I pressed the button to shut down"),
    ("desliga_em_tarefa_pesada", "My computer shuts down when I'm playing a game", "My computer shuts down on its own"),
    ("trava_com_frequencia", "My screen freezes all the time", "My computer is dead"),
    ("lento_geral", "My PC is running slow", "Transfering files is really slow"),
    ("tela_azul", "I'm getting a blue screen", "The screen is black"),
    ("aviso_pouca_memoria", "I'm getting out of memory messages", "I want to add more memory"),
    ("esquenta_muito", "My CPU is always overheating", "The room is cold"),
    ("ventoinha_barulhenta", "The fan is making a loud noise", "The speakers make a loud noise"),
    ("erro_ao_salvar", "I'm getting errors when saving a file", "I saved the file on my desktop"),
    ("copia_lenta", "Transfering files is really slow", "My computer is running slow"),
    ("disco_nao_aparece", "My hard drive is not detected", "My USB stick is not detected"),
    ("imagem_com_defeitos", "Monitor artifacting", "The text on my screen is too large"),
    ("imagem_pisca", "The image sometimes flickers", "PC stops at a black screen with a blinking cursor"),
    ("jogos_fps_baixo", "Games run at a very low fps", "I use the computer for office work"),
    ("bateria_descarrega_rapido", "The battery drains very fast", "The battery is at 100%"),
    ("bateria_descarrega_rapido", "My laptop is not holding a charge", "The battery is at 100%"),
    ("so_funciona_na_tomada", "My laptop only works when plugged in", "My laptop works fine"),
    ("bateria_nao_carrega", "The battery is not charging", "My laptop is not holding a charge"),
    ("sem_som", "No sound is coming out", "Others can't hear me"),
    ("microfone_nao_funciona", "Others can't hear me", "No sound is coming out"),
    ("wifi_nao_conecta", "The Wi-Fi on my computer is not working", "The Wi-Fi keeps disconnecting"),
    ("conexao_cai", "My connection keeps dropping", "My devices keep disconnecting"),
    ("conectado_sem_internet", "My computer has no internet connection", "The computer is running slow"),
    ("usb_nao_reconhece", "One of my USB ports stopped working", "My keyboard works fine"),
    ("data_hora_errada", "My computer clock keeps resetting", "It takes a long time to start"),
    ("sistema_nao_carrega", "PC stops at a black screen with a blinking cursor", "The image flickers"),
]


@pytest.mark.parametrize("sintoma,positivo,negativo", CASOS)
def test_padrao_detecta_o_sintoma_e_ignora_caso_parecido(sintoma, positivo, negativo):
    assert cita_sintoma(positivo, sintoma)
    assert not cita_sintoma(negativo, sintoma)


def test_todo_sintoma_de_perguntas_tem_padrao_e_vice_versa():
    assert set(ler_nomes_dos_sintomas()) == set(SINTOMAS)


def test_todo_sintoma_tem_um_caso_de_teste():
    assert {caso[0] for caso in CASOS} == set(SINTOMAS)


def test_marcar_sintomas_segue_a_ordem_de_perguntas_csv():
    relatos = pd.Series(["No sound is coming out", "My PC is running slow"])
    marcas = marcar_sintomas(relatos)

    assert list(marcas.columns) == ler_nomes_dos_sintomas()
    assert marcas.loc[0, "sem_som"] and not marcas.loc[1, "sem_som"]
    assert marcas.loc[1, "lento_geral"] and not marcas.loc[0, "lento_geral"]


def test_marcar_sintomas_recusa_sintoma_sem_padrao():
    with pytest.raises(ValueError, match="sem padrão"):
        marcar_sintomas(pd.Series(["x"]), ["sem_som", "sintoma_inventado"])


def test_rotulos_do_facto_viram_as_oito_falhas_do_escopo():
    esperada = carregar_matriz_esperada()
    assert set(ROTULO_PARA_FALHA.values()) == set(esperada.index)
    assert len(esperada) == 8


def test_calcular_cobertura_separa_reais_e_sinteticos():
    facto = pd.DataFrame(
        {
            "relato": ["No sound", "No sound", "The battery is not charging", "Nothing"],
            "rotulo_origem": ["Audio", "Audio", "Battery", "Network"],
            "fonte": ["survey", "synthetic", "forums", "synthetic"],
        }
    )
    esperada = carregar_matriz_esperada()
    marcas = marcar_sintomas(facto["relato"])

    cobertura = calcular(facto, marcas, esperada).set_index("sintoma")

    assert cobertura.loc["sem_som", "relatos_que_citam"] == 2
    assert cobertura.loc["sem_som", "relatos_reais"] == 1
    assert cobertura.loc["sem_som", "falha_mais_associada"] == "falha_audio"
    assert cobertura.loc["sem_som", "mais_associada_e_esperada"]
    assert cobertura.loc["bateria_nao_carrega", "pct_reais"] == pytest.approx(50.0)
