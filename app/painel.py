import pandas as pd
import streamlit as st


def mostrar_painel(historico, perguntas):
    """Exibe as medidas registradas pelo motor durante a entrevista."""
    st.subheader("Como o agente chegou a esse resultado?")
    rodadas = historico["rodadas"]
    if rodadas:
        evolucao = pd.DataFrame([rodadas[0]["antes"], *(r["depois"] for r in rodadas)])
        classes = st.multiselect("Falhas no gráfico", evolucao.columns,
                                 default=[nome for nome, _ in historico["hipoteses"][:4]])
        if classes:
            st.line_chart(evolucao[classes], x_label="Rodada (0 = início)",
                          y_label="Probabilidade")

        respostas = {"sim": "Sim", "nao": "Não", "nao_sei": "Não sei"}
        tabela = []
        for r in rodadas:
            tabela.append({"Rodada": r["n"], "Pergunta": perguntas.get(r["sintoma"], r["sintoma"]),
                           "Resposta": respostas[r["resposta"]],
                           "Líder antes": max(r["antes"], key=r["antes"].get),
                           "Líder depois": max(r["depois"], key=r["depois"].get)})
        st.dataframe(tabela, hide_index=True)
        numero = st.selectbox("Comparar perguntas candidatas na rodada", range(1, len(rodadas) + 1))
        rodada = rodadas[numero - 1]
        ganhos = pd.DataFrame([{"Sintoma": s, "Ganho (bits)": g,
                                "Pergunta": "Escolhida" if s == rodada["sintoma"] else "Candidata"}
                               for s, g in rodada["ganhos"].items()])
        sintoma = rodada["sintoma"]
        st.caption(f"Pergunta escolhida: {perguntas.get(sintoma, sintoma)}")
        st.bar_chart(ganhos, x="Sintoma", y="Ganho (bits)", color="Pergunta",
                     horizontal=True, height=max(220, 23 * len(ganhos)))
    elif historico["parada"] is None:
        st.info("Responda à primeira pergunta para ver a evolução das hipóteses.")
        return
    motivos = {None: "Entrevista em andamento.", "sem_perguntas": "Todos os sintomas foram perguntados.",
               "limite_perguntas": "A entrevista atingiu o limite de perguntas.",
               "confianca": "A hipótese líder atingiu a probabilidade mínima e a margem exigida sobre a segunda."}
    st.write(motivos[historico["parada"]])

