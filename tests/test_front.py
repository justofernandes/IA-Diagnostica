import csv
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from app import componentes as ui
from app.conteudo import (
    DESCRICOES, MOTIVOS_PARADA, NOMES_FALHAS, ROTULOS_SINTOMAS, nivel_confianca, nome_falha, rotulo_sintoma,
)
from app.grafo import ALT_NO, construir_svg, html_grafo, quebrar_texto
from app.tema import AMBAR, ARDOSIA, PETROLEO, TURQUESA

RAIZ = Path(__file__).resolve().parents[1]


def rodada(n, sintoma, resposta, antes, depois):
    return {"n": n, "sintoma": sintoma, "ganhos": {}, "resposta": resposta, "antes": antes, "depois": depois}


def historico_exemplo():
    inicial = {"falha_placa_mae": 0.5, "falha_rede": 0.3, "falha_audio": 0.2}
    meio = {"falha_placa_mae": 0.55, "falha_rede": 0.25, "falha_audio": 0.2}
    final = {"falha_rede": 0.84, "falha_placa_mae": 0.1, "falha_audio": 0.06}
    return {
        "versao": 1,
        "parametros": {"tau": 0.5, "delta": 0.1, "n_max": 20},
        "rodadas": [
            rodada(1, "nao_liga", "nao", inicial, meio),
            rodada(2, "conexao_cai", "sim", meio, final),
            rodada(3, "sem_som", "nao_sei", final, final),
        ],
        "parada": "confianca",
        "hipoteses": [[falha, p] for falha, p in final.items()],
    }


# Conteúdo
def test_todas_as_falhas_do_projeto_tem_nome_e_descricao():
    falhas = {linha["falha"] for linha in csv.DictReader((RAIZ / "data/processed/falha_sintoma_esperado.csv").open(encoding="utf-8-sig"))}
    assert falhas == set(NOMES_FALHAS) == set(DESCRICOES)
    assert all(texto.strip() for texto in DESCRICOES.values())


def test_todos_os_sintomas_do_csv_de_perguntas_tem_rotulo():
    with (RAIZ / "data/processed/perguntas.csv").open(encoding="utf-8-sig") as arquivo:
        sintomas = {linha["sintoma"] for linha in csv.DictReader(arquivo)}
    assert sintomas == set(ROTULOS_SINTOMAS)


def test_descricoes_nao_dao_instrucoes_de_conserto():
    # O escopo do projeto diz que o agente aponta a causa provável e não o reparo.
    proibidas = ("reinstale", "troque", "limpe", "atualize o driver", "desmonte")
    for texto in DESCRICOES.values():
        assert not any(palavra in texto.lower() for palavra in proibidas)


def test_nomes_de_codigos_desconhecidos_tem_alternativa_legivel():
    assert nome_falha("falha_xyz") == "Falha xyz"
    assert rotulo_sintoma("coisa_nova") == "Coisa nova"


def test_nivel_de_confianca():
    assert nivel_confianca(0.9) == "alta"
    assert nivel_confianca(0.75) == "alta"
    assert nivel_confianca(0.6) == "moderada"
    assert nivel_confianca(0.2) == "baixa"


def test_motivos_de_parada_cobrem_todos_os_motivos_do_motor():
    assert set(MOTIVOS_PARADA) == {"confianca", "limite_perguntas", "sem_perguntas"}


# Componentes
def test_cartao_resultado_destaca_a_causa_e_o_percentual():
    html = ui.cartao_resultado("falha_rede", 0.84, DESCRICOES["falha_rede"])
    assert "Possível causa" in html and "Rede e conexão" in html and "84%" in html and "confiança alta" in html


def test_cartao_resultado_inconclusivo_nao_chama_de_causa():
    html = ui.cartao_resultado("falha_bateria", 0.22, "x", conclusivo=False)
    assert "Hipótese mais provável" in html and "Possível causa" not in html and "confiança baixa" in html


def test_componentes_escapam_texto_dinamico():
    html = ui.cartao_resultado("<script>alert(1)</script>", 0.5, "<b>x</b>")
    assert "<script>" not in html and "&lt;script&gt;" in html and "&lt;b&gt;" in html
    chips = ui.chips_respostas([rodada(1, "<img>", "sim", {}, {})])
    assert "<img>" not in chips


def test_barras_destacam_so_a_primeira_quando_pedido():
    hipoteses = [["falha_rede", 0.6], ["falha_audio", 0.3], ["falha_ram", 0.1]]
    assert ui.barras_hipoteses(hipoteses).count("lider") == 1
    assert "lider" not in ui.barras_hipoteses(hipoteses, destacar_primeira=False)
    assert ui.barras_hipoteses(hipoteses, limite=2).count("barra-linha") == 2


def test_chips_confirmados_so_trazem_respostas_sim():
    rodadas = historico_exemplo()["rodadas"]
    html = ui.chips_confirmados(rodadas)
    assert "Conexão cai" in html and "Não liga" not in html and "Sem som" not in html
    assert ui.chips_confirmados([rodadas[0]]) == ""
    assert ui.chips_respostas([]) == ""


def test_progresso_nunca_passa_de_cem_por_cento():
    assert 'style="width:0%"' in ui.progresso(1, 20)
    assert "width:100%" in ui.progresso(50, 20)


# Grafo
def test_quebrar_texto():
    assert quebrar_texto("Bateria descarrega rápido", 17, 3) == ["Bateria", "descarrega rápido"]
    assert quebrar_texto("palavra", 3, 2) == ["palavra"]
    linhas = quebrar_texto("um dois três quatro cinco seis sete oito", 8, 2)
    assert len(linhas) == 2 and linhas[-1].endswith("…")


def test_svg_e_xml_valido_com_um_no_por_etapa():
    svg = construir_svg(historico_exemplo())
    raiz = ET.fromstring(svg)
    assert raiz.tag.endswith("svg")
    assert raiz.attrib["role"] == "img"
    # início + 3 perguntas + possível causa
    titulos = [t.text for t in raiz.iter("{http://www.w3.org/2000/svg}title")]
    assert len(titulos) == 4
    assert titulos[-1].startswith("Possível causa: Rede e conexão, 84%")


def test_svg_mostra_perguntas_respostas_e_resultado_final():
    svg = construir_svg(historico_exemplo())
    for texto in ("Não liga", "Conexão cai", "Sem som", "PERGUNTA 3", "POSSÍVEL CAUSA", "Rede e conexão", "84%", "Sim", "Não sei"):
        assert texto in svg
    assert PETROLEO in svg and AMBAR in svg and ARDOSIA in svg and TURQUESA in svg


def test_svg_marca_so_a_resposta_que_mudou_o_lider():
    svg = construir_svg(historico_exemplo())
    # A rodada 2 troca o líder de placa-mãe para rede; as outras não trocam.
    assert svg.count(f'stroke="{AMBAR}" stroke-width="3.5"') == 1
    assert "Esta resposta mudou a hipótese líder" in svg


def test_svg_e_horizontal_nos_nos_crescem_para_a_direita():
    svg = construir_svg(historico_exemplo())
    raiz = ET.fromstring(svg)
    larg, alt = float(raiz.attrib["width"]), float(raiz.attrib["height"])
    assert larg > alt * 3
    xs = [float(r.attrib["x"]) for r in raiz.iter("{http://www.w3.org/2000/svg}rect") if r.attrib.get("height") == str(ALT_NO)]
    assert xs == sorted(xs) and len(xs) == 5


def test_svg_sem_perguntas_tem_inicio_e_resultado():
    historico = historico_exemplo() | {"rodadas": [], "parada": "sem_perguntas"}
    raiz = ET.fromstring(construir_svg(historico))
    assert len(list(raiz.iter("{http://www.w3.org/2000/svg}title"))) == 1


def test_svg_escapa_nomes_de_sintomas_inesperados():
    historico = historico_exemplo()
    historico["rodadas"][0]["sintoma"] = "<script>x</script>"
    svg = construir_svg(historico)
    assert "<script>" not in svg
    ET.fromstring(svg)


def test_html_do_grafo_tem_legenda_rolagem_e_respeita_movimento_reduzido():
    html = html_grafo(historico_exemplo())
    assert "Respondeu Sim" in html and "Respondeu Não sei" in html and "overflow-x: auto" in html
    assert "prefers-reduced-motion" in html and "<svg" in html


@pytest.mark.parametrize("n", [1, 12])
def test_grafo_funciona_com_muitas_perguntas(n):
    base = historico_exemplo()
    dist = {"falha_rede": 0.4, "falha_audio": 0.6}
    base["rodadas"] = [rodada(i + 1, "nao_liga", "nao", dist, dist) for i in range(n)]
    base["hipoteses"] = [["falha_audio", 0.6], ["falha_rede", 0.4]]
    ET.fromstring(construir_svg(base))
