import csv
import sys
from pathlib import Path

import streamlit as st

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from src.modelo import CAMINHO_MODELO_PADRAO, carregar_modelo
from src.motor import DELTA_PADRAO, N_MAX_PADRAO, TAU_PADRAO, Entrevista
from app.painel import mostrar_painel


@st.cache_resource
def modelo_em_cache(caminho, modificado_em):
    # A data na chave atualiza o cache quando o modelo é treinado novamente.
    return carregar_modelo(caminho)


st.set_page_config(page_title="Diagnóstico de computador")
st.title("Diagnóstico de computador")
st.caption("O resultado é uma hipótese de um projeto acadêmico e não substitui um laudo técnico.")

caminho = RAIZ / CAMINHO_MODELO_PADRAO
if not caminho.is_file():
    st.warning("Modelo ainda não encontrado. Na raiz do projeto, execute o comando abaixo e atualize esta página.")
    st.code("python -m src.modelo")
    st.stop()

modelo = modelo_em_cache(caminho, caminho.stat().st_mtime_ns)
with st.sidebar:
    st.header("Nova entrevista")
    tau = st.slider("Probabilidade mínima (tau)", 0.0, 1.0, TAU_PADRAO)
    delta = st.slider("Vantagem sobre a segunda hipótese (delta)", 0.0, 1.0, DELTA_PADRAO)
    n_max = st.slider("Limite de perguntas (n_max)", 1, max(N_MAX_PADRAO, modelo.n_features_in_), N_MAX_PADRAO)
    sortear = st.checkbox("Sortear a primeira pergunta (experimental)")
    st.caption("Reinicie para aplicar os valores e limpar as respostas.")
    reiniciar = st.button("Reiniciar")

if reiniciar or "entrevista" not in st.session_state:
    st.session_state.entrevista = Entrevista(modelo, tau, delta, n_max, sortear_primeira=sortear)

entrevista = st.session_state.entrevista
sintoma = entrevista.proxima_pergunta()
historico = entrevista.historico()
arquivo = RAIZ / "data/processed/perguntas.csv"
perguntas = {}
if arquivo.is_file():
    with arquivo.open(encoding="utf-8-sig", newline="") as entrada:
        perguntas = {linha["sintoma"]: linha["pergunta"] for linha in csv.DictReader(entrada)}

if sintoma is not None:
    st.caption(f"Pergunta {len(historico['rodadas']) + 1}")
    st.subheader(perguntas.get(sintoma, sintoma))
    for coluna, (texto, valor) in zip(st.columns(3), [("Sim", "sim"), ("Não", "nao"), ("Não sei", "nao_sei")]):
        coluna.button(texto, key=f"{sintoma}_{valor}", on_click=entrevista.responder, args=(valor,))
    st.subheader("Hipóteses atuais")
    hipoteses = historico["hipoteses"]
else:
    st.subheader("Resultado final")
    motivos = {
        "confianca": "A hipótese líder atingiu a confiança e a vantagem mínimas.",
        "limite_perguntas": "A entrevista atingiu o limite de perguntas.",
        "sem_perguntas": "Todos os sintomas já foram perguntados.",
    }
    st.write(motivos[historico["parada"]])
    hipoteses = entrevista.resultado()

for falha, chance in hipoteses:
    st.progress(chance, text=f"{falha.replace('_', ' ')} · {chance:.1%}")

with st.expander("Ver trajetória da entrevista"):
    mostrar_painel(historico, perguntas)
