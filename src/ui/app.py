import streamlit as st
import requests
import json
import pandas as pd
import time
import os
from datetime import datetime
import sys

# Adiciona o diretório raiz ao path para importação de módulos
sys.path.append(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

# Configuração da página
st.set_page_config(
    page_title="Assistente Jurídico",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Endereço da API
API_URL = os.environ.get("API_URL", "http://localhost:8000")

# Estilo personalizado
st.markdown(
    """
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1E3A8A;
        margin-bottom: 1rem;
    }
    .document-box {
        background-color: #F3F4F6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 0.5rem;
    }
    .document-title {
        font-weight: bold;
        color: #1E3A8A;
    }
    .document-content {
        font-size: 0.9rem;
        color: #4B5563;
    }
    .document-source {
        font-size: 0.8rem;
        color: #6B7280;
        font-style: italic;
    }
    .confidence-high {
        color: #047857;
        font-weight: bold;
    }
    .confidence-medium {
        color: #B45309;
        font-weight: bold;
    }
    .confidence-low {
        color: #DC2626;
        font-weight: bold;
    }
</style>
""",
    unsafe_allow_html=True,
)

# Título da aplicação
st.markdown(
    "<h1 class='main-header'>⚖️ Assistente Jurídico</h1>", unsafe_allow_html=True
)
st.markdown(
    "Um assistente jurídico baseado em IA para responder suas dúvidas sobre leis, regulamentos e jurisprudência."
)

# Barra lateral com filtros
with st.sidebar:
    st.header("Filtros")

    st.subheader("Tipo de Documento")
    doc_types = st.multiselect(
        "Selecione os tipos de documento",
        ["Lei", "Decreto", "Resolução", "Jurisprudência", "Doutrina"],
        default=["Lei", "Jurisprudência"],
    )

    st.subheader("Período")
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("De", datetime(2000, 1, 1))
    with col2:
        end_date = st.date_input("Até", datetime.now())

    st.subheader("Jurisdição")
    jurisdiction = st.selectbox(
        "Selecione a jurisdição", ["Todas", "Federal", "Estadual", "Municipal"]
    )

    st.divider()

    st.subheader("Sobre")
    st.info(
        """
    Este assistente utiliza tecnologia de IA para recuperar e interpretar documentos jurídicos.
    As respostas são baseadas em leis, regulamentos e jurisprudência disponíveis em nossa base de dados.
    """
    )

    st.warning(
        "As informações fornecidas têm caráter informativo e não substituem a consulta a um advogado."
    )

# Área principal para consulta e resposta
query = st.text_area("Digite sua consulta jurídica:", height=100, max_chars=1000)

# Botões
col1, col2 = st.columns([1, 6])
with col1:
    submit_button = st.button("Consultar", type="primary", use_container_width=True)
with col2:
    clear_button = st.button("Limpar", use_container_width=False)

# Processamento da consulta
if submit_button and query:
    # Preparação do contexto com base nos filtros
    context = {
        "doc_type": doc_types if doc_types else None,
        "date_range": {
            "start": start_date.strftime("%Y-%m-%d"),
            "end": end_date.strftime("%Y-%m-%d"),
        },
        "jurisdiction": None if jurisdiction == "Todas" else jurisdiction,
    }

    # Montagem do payload
    payload = {
        "text": query,
        "user_id": "user-" + str(int(time.time())),
        "context": context,
    }

    # Mostra mensagem de carregamento
    with st.spinner("Processando sua consulta..."):
        try:
            # Chamada à API
            response = requests.post(f"{API_URL}/query", json=payload, timeout=30)

            if response.status_code == 200:
                data = response.json()

                # Exibe a resposta
                st.subheader("Resposta:")
                st.write(data["answer"])

                # Exibe metadados da resposta
                col1, col2, col3 = st.columns(3)

                # Exibe confiança
                with col1:
                    confidence = data["confidence"]
                    if confidence >= 0.7:
                        confidence_class = "confidence-high"
                        confidence_text = "Alta"
                    elif confidence >= 0.4:
                        confidence_class = "confidence-medium"
                        confidence_text = "Média"
                    else:
                        confidence_class = "confidence-low"
                        confidence_text = "Baixa"

                    st.markdown(
                        f"**Confiança:** <span class='{confidence_class}'>{confidence_text} ({confidence:.2f})</span>",
                        unsafe_allow_html=True,
                    )

                # Exibe tempo de processamento
                with col2:
                    st.markdown(
                        f"**Tempo de processamento:** {data['processing_time']:.2f}s"
                    )

                # Exibe número de documentos
                with col3:
                    st.markdown(f"**Documentos consultados:** {len(data['documents'])}")

                # Exibe os documentos usados
                if data["documents"]:
                    with st.expander("Ver documentos consultados", expanded=False):
                        for i, doc in enumerate(data["documents"]):
                            st.markdown(
                                f"<div class='document-box'>", unsafe_allow_html=True
                            )
                            st.markdown(
                                f"<span class='document-title'>{doc['title'] or f'Documento {i+1}'}</span>",
                                unsafe_allow_html=True,
                            )
                            st.markdown(
                                f"<div class='document-content'>{doc['content']}</div>",
                                unsafe_allow_html=True,
                            )
                            st.markdown(
                                f"<div class='document-source'>Fonte: {doc['source']}</div>",
                                unsafe_allow_html=True,
                            )
                            st.markdown(f"</div>", unsafe_allow_html=True)
                else:
                    st.info("Nenhum documento relevante encontrado para esta consulta.")

            else:
                st.error(f"Erro na API: {response.status_code} - {response.text}")

        except Exception as e:
            st.error(f"Erro ao processar a consulta: {str(e)}")

# Limpa a consulta quando o botão Limpar é pressionado
if clear_button:
    query = ""
    st.experimental_rerun()

# Rodapé
st.divider()
st.caption("© 2023 Assistente Jurídico - Desenvolvido com Streamlit e IA")

# Inicialização
if __name__ == "__main__":
    import os

    # Porta para o Streamlit
    port = int(os.environ.get("PORT", 8501))

    # Inicia o servidor Streamlit
    # Nota: Esta parte só é executada quando o script é executado diretamente, não quando importado pelo Streamlit
