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


def test_app_abre_com_os_padroes_do_projeto():
    app = abrir_app()
    assert not app.exception
    assert [s.value for s in app.slider] == [TAU_PADRAO, DELTA_PADRAO, N_MAX_PADRAO]
    assert [b.label for b in app.button][:3] == ["Sim", "Não", "Não sei"]


def test_app_conduz_uma_entrevista_ate_o_fim():
    app = abrir_app()
    for _ in range(N_MAX_PADRAO + 1):
        botoes = [b for b in app.button if b.label == "Não"]
        if not botoes:
            break
        botoes[0].click()
        app.run()
        assert not app.exception
    assert not [b for b in app.button if b.label == "Não"], "A entrevista deveria ter terminado."
