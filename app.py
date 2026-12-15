"""Entry point antarmuka Streamlit untuk chatbot LEGALIA."""

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage

from src.config import CHROMA_DB_DIR, GEMINI_API_KEY
from src.document_utils import build_docx_bytes, extract_text_from_upload
from src.rag import generate_response

st.set_page_config(
    page_title="LEGALIA — Bantuan Hukum Awal UMKM & Startup",
    page_icon="⚖️",
    layout="wide",
)

st.title("⚖️ LEGALIA")
st.caption(
    "Asisten Bantuan Hukum Awal Berbasis AI untuk Pelaku UMKM, Startup, Perusahaan, dan Freelancer"
)

with st.sidebar:
    st.header("Pengaturan & Alat")

    if not GEMINI_API_KEY:
        st.warning("`GEMINI_API_KEY` belum ditemukan di `.env`.")
    if not CHROMA_DB_DIR.exists() or not any(CHROMA_DB_DIR.iterdir()):
        st.info(
            "Basis pengetahuan RAG (`chroma_db/`) belum di-index. "
            "Tambahkan dokumen ke `data/raw/` lalu jalankan `python scripts/ingest.py`."
        )

    uploaded_file = st.file_uploader(
        "Unggah Draf Kontrak / Dokumen (Opsional)",
        type=["pdf", "docx", "txt", "md"],
        help="Samarkan data sensitif (NIK, NPWP, rekening) sebelum mengunggah.",
    )

    if uploaded_file is not None:
        try:
            extracted = extract_text_from_upload(uploaded_file.name, uploaded_file.read())
            st.session_state["uploaded_doc_text"] = extracted
            st.session_state["uploaded_doc_name"] = uploaded_file.name
            st.success(f"Dokumen dimuat: {uploaded_file.name}")
        except Exception as exc:
            st.error(f"Gagal membaca dokumen: {exc}")
    else:
        st.session_state.pop("uploaded_doc_text", None)
        st.session_state.pop("uploaded_doc_name", None)

    if st.button("Reset Percakapan", use_container_width=True):
        st.session_state["chat_history"] = []
        st.session_state["last_sources"] = []
        st.rerun()

    st.divider()
    st.caption(
        "⚠️ *Disclaimer*: LEGALIA menyediakan informasi bantuan hukum awal dan "
        "tidak menggantikan konsultasi resmi dengan advokat atau notaris."
    )

if "chat_history" not in st.session_state:
    st.session_state["chat_history"] = []
if "last_sources" not in st.session_state:
    st.session_state["last_sources"] = []

for msg in st.session_state["chat_history"]:
    role = "user" if isinstance(msg, HumanMessage) else "assistant"
    with st.chat_message(role):
        st.markdown(msg.content)

user_prompt = st.chat_input(
    "Ceritakan masalah hukum, perizinan (OSS/NIB/HKI), atau kontrak yang ingin ditanyakan..."
)

if user_prompt:
    with st.chat_message("user"):
        st.markdown(user_prompt)

    with st.chat_message("assistant"):
        with st.spinner("Menganalisis permasalahan & menelusuri dasar hukum..."):
            try:
                reply, sources = generate_response(
                    user_query=user_prompt,
                    chat_history=st.session_state["chat_history"],
                    uploaded_doc_text=st.session_state.get("uploaded_doc_text", ""),
                )
                st.markdown(reply)

                if sources:
                    with st.expander("Referensi Sumber Hukum (RAG)"):
                        for src in sources:
                            st.write(f"- {src['label']}")

                st.download_button(
                    label="Unduh Jawaban sebagai Draf (.docx)",
                    data=build_docx_bytes("Draf Bantuan Hukum LEGALIA", reply),
                    file_name="draf_legalia.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )

                st.session_state["chat_history"].append(HumanMessage(content=user_prompt))
                st.session_state["chat_history"].append(AIMessage(content=reply))
                st.session_state["last_sources"] = sources
            except Exception as exc:
                st.error(f"Terjadi kesalahan saat memproses permintaan: {exc}")
