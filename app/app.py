import csv
import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from app import componentes as ui
from app.conteudo import AVISO, DESCRICOES, DESCRICOES_ESTRATEGIAS, MOTIVOS_PARADA, ROTULOS_ESTRATEGIAS, nome_falha
from app.grafo import ALTURA_IFRAME, html_grafo
from app.painel import mostrar_painel
from app.tema import CSS
from src.modelo import CAMINHO_MODELO_PADRAO, carregar_modelo
from src.motor import DELTA_PADRAO, ESTRATEGIAS, N_MAX_PADRAO, TAU_PADRAO, Entrevista


@st.cache_resource
def modelo_em_cache(caminho, modificado_em):
    # A data na chave atualiza o cache quando o modelo é treinado novamente.
    return carregar_modelo(caminho)


@st.cache_data
def carregar_perguntas(arquivo):
    caminho = Path(arquivo)
    if not caminho.is_file():
        return {}
    with caminho.open(encoding="utf-8-sig", newline="") as entrada:
        return {linha["sintoma"]: linha["pergunta"] for linha in csv.DictReader(entrada)}


st.set_page_config(page_title="Diagnóstico de computador", page_icon="🖥️", initial_sidebar_state="collapsed")
st.markdown(CSS, unsafe_allow_html=True)
st.markdown(ui.cabecalho(), unsafe_allow_html=True)

caminho = RAIZ / CAMINHO_MODELO_PADRAO
if not caminho.is_file():
    st.warning("Modelo ainda não encontrado. Na raiz do projeto, execute o comando abaixo e atualize esta página.")
    st.code("python -m src.modelo")
    st.stop()

modelo = modelo_em_cache(caminho, caminho.stat().st_mtime_ns)
perguntas = carregar_perguntas(str(RAIZ / "data/processed/perguntas.csv"))


def iniciar():
    st.session_state.entrevista = Entrevista(
        modelo, st.session_state.tau, st.session_state.delta, st.session_state.n_max,
        sortear_primeira=st.session_state.sortear,
        estrategia=st.session_state.estrategia,
    )


def reiniciar():
    st.session_state.pop("entrevista", None)


def responder(valor):
    st.session_state.entrevista.responder(valor)


with st.sidebar:
    st.header("Ajustes do agente")
    st.caption("Para quem quer testar o comportamento do agente. Os valores valem a partir da próxima entrevista.")
    st.slider("Confiança mínima para concluir (tau)", 0.0, 1.0, TAU_PADRAO, key="tau",
              help="O agente só conclui quando a hipótese líder chega a essa probabilidade.")
    st.slider("Vantagem sobre a segunda hipótese (delta)", 0.0, 1.0, DELTA_PADRAO, key="delta",
              help="A hipótese líder também precisa estar tantos pontos à frente da segunda.")
    st.slider("Limite de perguntas (n_max)", 1, max(N_MAX_PADRAO, modelo.n_features_in_), N_MAX_PADRAO, key="n_max",
              help="A entrevista termina ao chegar a esse número de perguntas.")
    st.selectbox(
        "Estratégia de perguntas", ESTRATEGIAS, key="estrategia", format_func=ROTULOS_ESTRATEGIAS.get,
        help="Troque o algoritmo que escolhe a próxima pergunta para comparar o agente com as linhas de base.",
    )
    st.caption(DESCRICOES_ESTRATEGIAS[st.session_state.estrategia])
    st.checkbox("Sortear a primeira pergunta (experimental)", key="sortear",
                disabled=st.session_state.estrategia != "ganho")
    st.button("Nova entrevista", key="btn_reiniciar", on_click=reiniciar)

entrevista = st.session_state.get("entrevista")

if entrevista is None:
    # Tela inicial
    st.markdown(ui.boas_vindas(), unsafe_allow_html=True)
    st.button("Começar diagnóstico", key="btn_iniciar", on_click=iniciar)
    st.markdown(f'<div class="aviso-final">{AVISO}</div>', unsafe_allow_html=True)

elif not entrevista.terminou():
    # Entrevista em andamento
    sintoma = entrevista.proxima_pergunta()
    historico = entrevista.historico()
    rodadas = historico["rodadas"]

    st.markdown(ui.progresso(len(rodadas) + 1, historico["parametros"]["n_max"]), unsafe_allow_html=True)
    st.markdown(
        f'<div class="cartao"><div class="rotulo">Responda com base no que está acontecendo agora</div>'
        f'<div class="pergunta">{ui.escape(perguntas.get(sintoma, sintoma))}</div>'
        '<div class="ajuda">Se não tiver certeza, escolha “Não sei”. Isso não atrapalha o diagnóstico.</div></div>',
        unsafe_allow_html=True,
    )
    colunas = st.columns(3)
    colunas[0].button("✓  Sim", key="btn_sim", on_click=responder, args=("sim",), use_container_width=True)
    colunas[1].button("✕  Não", key="btn_nao", on_click=responder, args=("nao",), use_container_width=True)
    colunas[2].button("?  Não sei", key="btn_nao_sei", on_click=responder, args=("nao_sei",), use_container_width=True)

    titulo = "Ponto de partida" if not rodadas else "O que eu penso até agora"
    nota = (
        "Ainda não sei nada sobre o seu caso. Estas são as causas mais comuns."
        if not rodadas else "Os percentuais mudam a cada resposta."
    )
    st.markdown(
        f'<div class="cartao"><div class="rotulo">{titulo}</div>{ui.barras_hipoteses(historico["hipoteses"])}'
        f'<div class="nota">{nota}</div></div>',
        unsafe_allow_html=True,
    )
    if rodadas:
        st.markdown(
            f'<div class="cartao"><div class="rotulo">Suas respostas</div>{ui.chips_respostas(rodadas)}</div>',
            unsafe_allow_html=True,
        )
    with st.expander("Por que o agente fez essa pergunta?"):
        st.write(
            "A cada rodada, o agente escolhe a pergunta que mais ajuda a separar as hipóteses que ainda "
            "estão em jogo. Responder “Não sei” é aceito: a pergunta é descartada e o agente segue em frente."
        )

else:
    # Resultado
    historico = entrevista.historico()
    rodadas = historico["rodadas"]
    parada = historico["parada"]
    falha, probabilidade = historico["hipoteses"][0]
    clara = parada == "confianca"

    if not clara:
        st.markdown(ui.aviso_parada(MOTIVOS_PARADA[parada]), unsafe_allow_html=True)
    st.markdown(
        ui.cartao_resultado(falha, probabilidade, DESCRICOES.get(falha, ""), conclusivo=clara),
        unsafe_allow_html=True,
    )

    confirmados = ui.chips_confirmados(rodadas)
    explicacao = (
        f'<div class="rotulo">O que sustenta esta hipótese</div>{confirmados}'
        if confirmados else
        '<div class="rotulo">O que sustenta esta hipótese</div>'
        '<p>Você não confirmou nenhum sintoma, então a hipótese vem do que é mais comum entre os casos conhecidos.</p>'
    )
    outras = historico["hipoteses"][1:3]
    st.markdown(f'<div class="cartao">{explicacao}</div>', unsafe_allow_html=True)
    if outras:
        st.markdown(
            '<div class="cartao"><div class="rotulo">Outras possibilidades, menos prováveis</div>'
            f"{ui.barras_hipoteses(outras, limite=2, destacar_primeira=False)}</div>",
            unsafe_allow_html=True,
        )

    st.markdown('<div class="secao-titulo">O caminho até aqui</div>', unsafe_allow_html=True)
    leitura = "Cada caixa é uma pergunta, e a borda amarela marca a resposta que mudou a hipótese líder."
    motivo = f"{ui.escape(MOTIVOS_PARADA[parada])} " if clara else ""
    st.markdown(f'<div class="secao-sub">{motivo}{leitura}</div>', unsafe_allow_html=True)
    components.html(html_grafo(historico), height=ALTURA_IFRAME, scrolling=False)

    st.button("Fazer um novo diagnóstico", key="btn_novo", on_click=reiniciar)
    with st.expander("Detalhes técnicos da entrevista"):
        mostrar_painel(historico, perguntas)
    st.markdown(f'<div class="aviso-final">{AVISO}</div>', unsafe_allow_html=True)
