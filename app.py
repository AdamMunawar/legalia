"""Entry point antarmuka Streamlit untuk chatbot LEGALIA."""

import json

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage

from src.config import (
    DISCLAIMER,
    OFFICIAL_LINKS,
    get_gemini_api_key,
    get_llm_model,
    get_retriever_top_k,
    get_serpapi_api_key,
)
from src.document_utils import (
    build_docx_bytes,
    extract_document_pages,
    has_docx_export,
    make_chunks,
)
from src.prompts import MODES
from src.rag import (
    LexicalIndex,
    generate_response,
    get_active_backend,
    get_bundle_signature,
    get_corpus_signatures,
    load_bundle_chunks,
    load_corpus_chunks,
    load_corpus_manifest,
)


@st.cache_resource(show_spinner="Menyiapkan basis pengetahuan hukum lokal...")
def get_cached_lexical_index(signatures: tuple[tuple[str, int, int], ...]) -> LexicalIndex | None:
    """Memuat dan mengindeks korpus JSONL lokal sekali per perubahan file."""
    if not signatures:
        return None
    chunks = load_corpus_chunks(signatures)
    return LexicalIndex(chunks)


@st.cache_resource(show_spinner="Menyiapkan basis pengetahuan hukum LEGALIA...")
def get_cached_bundle_index(signature: tuple[tuple[str, int, int], ...]) -> LexicalIndex | None:
    """Memuat dan mengindeks bundel korpus terkompresi (hemat RAM untuk Streamlit Cloud)."""
    if not signature:
        return None
    chunks, meta_table = load_bundle_chunks()
    return LexicalIndex(chunks, meta_table=meta_table)


def show_sources(sources: list[dict], msg_idx: int) -> None:
    """Menampilkan daftar sumber yang diberikan kepada model sebagai konteks."""
    with st.expander("Referensi Sumber (RAG & Dokumen)"):
        st.caption(
            "Daftar konteks penelusuran; bukan jaminan bahwa setiap sumber dipakai atau masih berlaku."
        )
        for idx, src in enumerate(sources, start=1):
            label = src.get("source") or src.get("label") or f"Sumber {idx}"
            page = src.get("page", "-")
            st.markdown(f"**[S{idx}] {label}** — halaman/bagian `{page}`")
            if src.get("kind"):
                st.caption(src["kind"])
            if src.get("url"):
                st.link_button("Buka sumber", src["url"], key=f"link_{msg_idx}_{idx}")
            if src.get("text"):
                st.text(src["text"])


def render_download_button(content: str, sources: list[dict], key: str) -> None:
    """Tombol unduh draf dalam format DOCX (bila tersedia) atau TXT."""
    if has_docx_export():
        source_notes = ""
        if sources:
            lines = [
                f"[S{i}] {s.get('source', '')} (hal/bagian {s.get('page', '-')}) {s.get('url', '')}".strip()
                for i, s in enumerate(sources, start=1)
            ]
            source_notes = "\n\nDAFTAR SUMBER:\n" + "\n".join(lines)
        st.download_button(
            label="Unduh jawaban / draf (.docx)",
            data=build_docx_bytes("Draf Bantuan Hukum LEGALIA", content + source_notes),
            file_name="legalia-draf.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            key=key,
        )
    else:
        payload = content + "\n\n" + json.dumps(sources, ensure_ascii=False, indent=2)
        st.download_button(
            label="Unduh jawaban / draf (.txt)",
            data=payload,
            file_name="legalia-draf.txt",
            mime="text/plain",
            key=key,
        )


def main() -> None:
    st.set_page_config(
        page_title="LEGALIA — Bantuan Hukum Awal UMKM & Startup",
        page_icon="⚖️",
        layout="wide",
    )

    st.title("⚖️ LEGALIA")
    st.write("Pahami persoalan hukum. Siapkan langkah berikutnya.")
    st.caption(
        "Asisten Bantuan Hukum Awal Berbasis AI untuk Pelaku UMKM, Startup, Perusahaan (PT/CV), dan Freelancer"
    )
    st.info(f"⚠️ {DISCLAIMER}")

    st.session_state.setdefault("chat_history", [])
    st.session_state.setdefault("message_sources", [])
    st.session_state.setdefault("documents", {})
    st.session_state.setdefault("upload_version", 0)

    env_gemini_key = get_gemini_api_key()
    env_serpapi_key = get_serpapi_api_key()
    default_model = get_llm_model()
    top_k = get_retriever_top_k()

    active_items, pending_items = load_corpus_manifest()
    local_signatures = get_corpus_signatures(active_items)
    bundle_signature = get_bundle_signature()
    backend = get_active_backend()

    with st.sidebar:
        st.header("Layanan Hukum & Pengaturan")
        mode = st.selectbox("Pilih kebutuhan", list(MODES))
        location = st.text_input(
            "Lokasi / yurisdiksi",
            placeholder="Contoh: Kota Bandung, Jawa Barat",
        )
        model_name = st.text_input("Model Gemini", value=default_model)
        api_key = env_gemini_key or st.text_input("Gemini API key", type="password")

        web_search = st.checkbox(
            "Cari sumber resmi di web (.go.id)",
            value=False,
            help="Kueri pencarian dikirim ke SerpAPI. Hindari menyertakan data pribadi.",
        )
        search_query = (
            st.text_input("Kata kunci pencarian (tanpa identitas pribadi)")
            if web_search
            else ""
        )

        st.divider()
        st.subheader("Dokumen Pendukung")
        st.caption(
            "Samarkan data sensitif (NIK, NPWP, rekening) sebelum mengunggah. "
            "Unggahan hanya diproses di sesi ini dan tidak disimpan ke disk."
        )
        doc_kind = st.radio(
            "Jenis dokumen",
            [
                "Dokumen kasus / kontrak pengguna",
                "Korpus hukum (status berlaku belum diverifikasi)",
            ],
        )
        uploads = st.file_uploader(
            "Unggah draf kontrak / dokumen (Opsional)",
            type=["pdf", "docx", "txt", "md", "csv", "json", "html"],
            accept_multiple_files=True,
            key=f"uploads_{st.session_state['upload_version']}",
        )
        if st.button("Tambahkan dokumen", width="stretch"):
            for uploaded in uploads or []:
                try:
                    pages = extract_document_pages(uploaded.name, uploaded.read())
                    chunks = make_chunks(uploaded.name, pages, doc_kind)
                    st.session_state["documents"][uploaded.name] = chunks
                    st.success(f"{uploaded.name}: {len(chunks)} potongan terindeks.")
                except Exception as exc:
                    st.error(f"{uploaded.name}: gagal dibaca ({str(exc)[:180]})")

        if st.session_state["documents"]:
            for name, doc_chunks in st.session_state["documents"].items():
                st.caption(f"• {name} ({len(doc_chunks)} potongan)")
            if st.button("Hapus dokumen unggahan", width="stretch"):
                st.session_state["documents"] = {}
                st.session_state["upload_version"] += 1
                st.rerun()

        st.divider()
        if st.button("Reset Percakapan", width="stretch"):
            st.session_state["chat_history"] = []
            st.session_state["message_sources"] = []
            st.rerun()

        st.caption("Direktori resmi untuk penelusuran lanjutan")
        for title, url in OFFICIAL_LINKS:
            st.link_button(title, url, width="stretch")

    # Status basis pengetahuan aktif
    corpus_index: LexicalIndex | None = None
    if backend == "chroma":
        st.caption("Basis pengetahuan aktif: **ChromaDB (Vector RAG)**.")
    elif backend == "lexical_corpus":
        try:
            corpus_index = get_cached_lexical_index(local_signatures)
            chunk_total = corpus_index.doc_count if corpus_index else 0
            st.caption(
                f"Basis pengetahuan aktif: **Korpus hukum lokal (TF-IDF)** — "
                f"{len(local_signatures)} dokumen aktif ({chunk_total:,} potongan teks)."
            )
        except Exception:
            st.warning("Indeks korpus lokal gagal dimuat. Periksa corpus/processed dan manifest.")
    elif backend == "bundle_corpus":
        try:
            corpus_index = get_cached_bundle_index(bundle_signature)
            chunk_total = corpus_index.doc_count if corpus_index else 0
            st.caption(
                f"Basis pengetahuan aktif: **Korpus hukum LEGALIA (TF-IDF)** — "
                f"{len(active_items)} dokumen aktif ({chunk_total:,} potongan teks)."
            )
        except Exception:
            st.warning("Bundel korpus hukum gagal dimuat. Periksa data/corpus_bundle.jsonl.gz.")
    else:
        st.warning(
            "Basis pengetahuan belum dimuat. Unggah dokumen pendukung di sidebar "
            "atau aktifkan pencarian sumber resmi (.go.id)."
        )

    if pending_items:
        st.caption(
            f"{len(pending_items)} sumber dalam manifest belum terindeks "
            "(mis. direktori PBH BPHN terblokir HTTP 403 — rujuk tautan resmi di sidebar)."
        )

    if not api_key:
        st.warning(
            "`GEMINI_API_KEY` belum ditemukan. Isi di Streamlit Secrets, `.env`, "
            "atau kolom API key di sidebar sebelum mengirim pertanyaan."
        )

    uploaded_chunks = [c for group in st.session_state["documents"].values() for c in group]
    history: list = st.session_state["chat_history"]
    msg_sources: list[list[dict]] = st.session_state["message_sources"]

    if not history:
        st.write(
            "Ceritakan kejadian, pihak yang terlibat, dan hasil yang Anda harapkan. "
            "Hindari menyertakan NIK, kata sandi, atau data sensitif."
        )
        with st.expander("Contoh pertanyaan"):
            st.markdown(
                "- Pelanggan belum membayar sesuai kontrak. Bukti apa yang perlu saya siapkan?\n"
                "- Tolong tinjau risiko dalam kontrak vendor yang saya unggah.\n"
                "- Apa yang perlu diperiksa sebelum mengurus NIB dan merek?\n"
                "- Bantu susun draf somasi dengan data yang masih kosong diberi placeholder."
            )

    assistant_idx = 0
    for msg in history:
        is_user = isinstance(msg, HumanMessage)
        with st.chat_message("user" if is_user else "assistant"):
            st.markdown(msg.content)
            if not is_user:
                sources = msg_sources[assistant_idx] if assistant_idx < len(msg_sources) else []
                if sources:
                    show_sources(sources, msg_idx=assistant_idx)
                render_download_button(str(msg.content), sources, key=f"download_{assistant_idx}")
                assistant_idx += 1

    user_prompt = st.chat_input(
        "Ceritakan masalah hukum, perizinan (OSS/NIB/HKI), atau kontrak yang ingin ditanyakan...",
        max_chars=12000,
    )
    if not user_prompt:
        return
    if not api_key:
        st.error("Isi Gemini API key di sidebar, Streamlit Secrets, atau `GEMINI_API_KEY` pada `.env` terlebih dahulu.")
        return
    if web_search and (not env_serpapi_key or not search_query.strip()):
        st.warning("Pencarian web dilewati: isi `SERPAPI_API_KEY` dan kata kunci pencarian.")

    with st.chat_message("user"):
        st.markdown(user_prompt)

    try:
        with st.spinner("Menganalisis permasalahan & menelusuri dasar hukum..."):
            reply, sources = generate_response(
                user_query=user_prompt,
                chat_history=history,
                uploaded_chunks=uploaded_chunks,
                corpus_index=corpus_index,
                mode=mode,
                location=location,
                model=model_name,
                api_key=api_key,
                web_search_query=search_query if web_search else "",
                serpapi_key=env_serpapi_key if web_search else "",
                top_k=top_k,
            )
        history.append(HumanMessage(content=user_prompt))
        history.append(AIMessage(content=reply))
        msg_sources.append(sources)
        st.rerun()
    except Exception as exc:
        # Tampilkan diagnosis ringkas tanpa pernah membeberkan API key.
        detail = str(exc).strip() or type(exc).__name__
        if api_key:
            detail = detail.replace(api_key, "[API key disensor]")
        st.error(
            "Jawaban belum berhasil dibuat. Periksa API key, nama model, koneksi internet, "
            "dan kuota, lalu kirim ulang. Percakapan sebelumnya tetap tersedia."
        )
        st.caption(f"Detail teknis: {type(exc).__name__}: {detail[:600]}")


if __name__ == "__main__":
    main()
