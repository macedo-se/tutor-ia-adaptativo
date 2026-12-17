import streamlit as st

st.set_page_config(
    page_title="Tutor IA Adaptativo",
    page_icon="🧠",
    layout="wide"
)

st.title("🧠 Tutor IA Adaptativo")
st.caption("Sistema Inteligente de Aprendizagem e Aprovação")

st.divider()

st.subheader("Selecione sua modalidade de estudo")

if "modo" not in st.session_state:
    st.session_state.modo = None

col1, col2 = st.columns(2)

with col1:
    if st.button("📘 Aula guiada", use_container_width=True):
        st.session_state.modo = "Aula guiada"

    if st.button("🎯 Diagnóstico", use_container_width=True):
        st.session_state.modo = "Diagnóstico"

with col2:
    if st.button("⚡ Treino rápido", use_container_width=True):
        st.session_state.modo = "Treino rápido"

    if st.button("📝 Simulado", use_container_width=True):
        st.session_state.modo = "Simulado"

st.divider()

if st.session_state.modo:
    st.subheader(st.session_state.modo)
    st.info("Módulo aguardando integração com o motor pedagógico.")

with st.sidebar:
    st.header("Painel do candidato")

    st.text_input("Nome do candidato")
    st.text_input("Concurso")
    st.text_input("Cargo")
    st.text_input("Banca examinadora")

    st.divider()
    st.subheader("📊 Desempenho")
    st.metric("Questões respondidas", 0)
    st.metric("Taxa de acertos", "—")

    st.divider()
    st.caption("Versão 0.1.0 — Desenvolvimento")
