import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")


def call_api(method: str, path: str, **kwargs) -> dict | None:
    """Call the backend. Show an error and return None if it fails."""
    try:
        response = requests.request(method, f"{API_URL}{path}", timeout=300, **kwargs)
    except requests.RequestException:
        st.error("Cannot reach the backend. Is FastAPI running?")
        return None
    if not response.ok:
        try:
            message = response.json()["detail"]
        except (ValueError, KeyError):
            message = response.text
        st.error(f"Error {response.status_code}: {message}")
        return None
    return response.json()


st.set_page_config(page_title="RAG Document Scrapper", page_icon="📄")
st.title("📄 RAG Document Scrapper")

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("1. Add a PDF")
    uploaded = st.file_uploader("Choose a PDF", type="pdf")
    if st.button("Process PDF", disabled=uploaded is None):
        with st.spinner("Reading and indexing..."):
            files = {"file": (uploaded.name, uploaded.getvalue(), "application/pdf")}
            result = call_api("POST", "/upload", files=files)
        if result:
            st.success(f"Stored {result['chunks']} chunks")
            st.session_state.document = result["filename"]

    st.header("2. Choose a document")
    data = call_api("GET", "/documents")
    documents = data["documents"] if data else []
    document = st.selectbox("Ask questions about", documents, key="document")

    st.header("3. Settings")
    k = st.slider("K (chunks to retrieve)", 1, 20, 4)
    temperature = st.slider("Temperature", 0.0, 1.0, 0.0, 0.1)

    if st.button("Clear chat"):
        st.session_state.messages = []

# Streamlit reruns this file on every click, so redraw the earlier messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "caption" in message:
            st.caption(message["caption"])

if not document:
    st.info("Upload a PDF in the sidebar to begin.")

question = st.chat_input("Ask about your document", disabled=not document)
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            result = call_api(
                "POST",
                "/ask",
                json={
                    "question": question,
                    "k": k,
                    "temperature": temperature,
                    "source": document,
                },
            )
        if result:
            pages = sorted({source["page"] for source in result["sources"]})
            page_list = ", ".join(str(page) for page in pages)
            caption = f"{document} | pages searched: {page_list} | K={k} | temperature={temperature}"
            st.markdown(result["answer"])
            st.caption(caption)
            st.session_state.messages.append(
                {"role": "assistant", "content": result["answer"], "caption": caption}
            )