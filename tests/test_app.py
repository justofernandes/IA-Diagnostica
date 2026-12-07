from pathlib import Path

import pytest

from src.modelo import CAMINHO_MODELO_PADRAO
from src.motor import DELTA_PADRAO, N_MAX_PADRAO, TAU_PADRAO

RAIZ = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(
    not (RAIZ / CAMINHO_MODELO_PADRAO).is_file(),
    reason="Treine o modelo antes: python -m src.modelo",
)


def abrir_app():
    from streamlit.testing.v1 import AppTest

    return AppTest.from_file(str(RAIZ / "app" / "app.py"), default_timeout=60).run()


def texto(app) -> str:
    return " ".join(m.value for m in app.markdown)


def tem_botao(app, chave: str) -> bool:
    return any(b.key == chave for b in app.button)


def clicar(app, chave: str):
    next(b for b in app.button if b.key == chave).click()
    return app.run()


def responder_ate_o_fim(app, resposta: str, limite: int = 40):
    for _ in range(limite):
        if not tem_botao(app, f"btn_{resposta}"):
            break
        clicar(app, f"btn_{resposta}")
        assert not app.exception
    return app


def test_app_abre_na_tela_de_boas_vindas_com_os_padroes_do_projeto():
    app = abrir_app()
    assert not app.exception
    assert "O que será que está errado" in texto(app)
    assert tem_botao(app, "btn_iniciar") and not tem_botao(app, "btn_sim")
    assert [s.value for s in app.slider] == [TAU_PADRAO, DELTA_PADRAO, N_MAX_PADRAO]


def test_app_mostra_a_primeira_pergunta_com_tres_respostas():
    app = abrir_app()
    clicar(app, "btn_iniciar")
    assert not app.exception
    assert all(tem_botao(app, f"btn_{r}") for r in ("sim", "nao", "nao_sei"))
    assert "Pergunta 1" in texto(app)
    assert "Ponto de partida" in texto(app)


def test_app_conduz_uma_entrevista_ate_o_resultado_e_destaca_a_causa():
    app = abrir_app()
    clicar(app, "btn_iniciar")
    responder_ate_o_fim(app, "sim")
    conteudo = texto(app)
    assert "Possível causa" in conteudo or "Hipótese mais provável" in conteudo
    assert "O caminho até aqui" in texto(app)
    assert tem_botao(app, "btn_novo") and not tem_botao(app, "btn_sim")


def test_app_mostra_aviso_quando_o_limite_de_perguntas_encerra_sem_hipotese_clara():
    app = abrir_app()
    clicar(app, "btn_iniciar")
    responder_ate_o_fim(app, "nao_sei")
    conteudo = texto(app)
    assert "limite de perguntas" in conteudo
    assert "Hipótese mais provável" in conteudo


def test_app_volta_para_a_tela_inicial_ao_fazer_novo_diagnostico():
    app = abrir_app()
    clicar(app, "btn_iniciar")
    responder_ate_o_fim(app, "sim")
    clicar(app, "btn_novo")
    assert not app.exception
    assert tem_botao(app, "btn_iniciar")
    assert "O que será que está errado" in texto(app)
