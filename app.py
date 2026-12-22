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


MODE_GUIDANCE = {
    "Pemetaan masalah & kronologi": "Susun kejadian, pihak terkait, bukti, dan isu utama.",
    "Penelusuran dasar hukum": "Cari aturan yang relevan dan pahami batas verifikasinya.",
    "Drafting & review kontrak": "Periksa risiko klausul atau mulai susun draf dengan placeholder.",
    "Perizinan & kekayaan intelektual": "Buat checklist NIB, izin usaha, merek, atau HKI.",
    "Dokumen advokasi & rujukan": "Siapkan kronologi, somasi, pengaduan, atau pilihan rujukan.",
}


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
    with st.expander(f"Lihat {len(sources)} sumber rujukan"):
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
                excerpt = str(src["text"])
                if len(excerpt) > 1600:
                    excerpt = excerpt[:1600].rstrip() + "\n..."
                st.text(excerpt)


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

    st.markdown(
        """
        <style>
        .stApp {
            background-color: #FAF9F6;
        }
        [data-testid="stHeader"] {
            background: transparent;
        }
        [data-testid="stSidebar"] {
            background-color: #EEF3F5;
            border-right: 1px solid #D9E2EC;
        }
        .legalia-hero {
            background: #FFFDF8;
            border: 1px solid #E5E0D7;
            border-left: 4px solid #1B4965;
            border-radius: 12px;
            box-shadow: 0 5px 18px rgba(16, 42, 67, 0.05);
            padding: 1.15rem 1.35rem 1rem;
        }
        .legalia-eyebrow {
            color: #A46F20;
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            text-transform: uppercase;
        }
        .legalia-hero h1 {
            color: #102A43;
            font-family: Georgia, "Times New Roman", serif;
            font-size: 2.8rem;
            letter-spacing: 0.02em;
            margin: 0.15rem 0 0.25rem;
        }
        .legalia-hero p {
            color: #52606D;
            font-size: 1.05rem;
            margin: 0;
        }
        .legalia-rule {
            border-top: 1px solid #D7C6A3;
            color: #7B5E21;
            font-size: 0.7rem;
            font-weight: 700;
            letter-spacing: 0.1em;
            margin-top: 0.85rem;
            padding-top: 0.65rem;
        }
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {
            color: #102A43;
        }
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background: #FFFDF8;
            border-color: #E5E0D7;
        }
        div[data-testid="stChatMessage"] {
            background: #FFFDF8;
            border: 1px solid #E5E0D7;
            border-radius: 12px;
        }
        div[data-baseweb="input"],
        div[data-baseweb="textarea"] {
            background: #FFFFFF;
            border-color: #C9D3DC;
        }
        button[kind="primary"] {
            background-color: #1B4965;
            border-color: #1B4965;
        }
        </style>
        <div class="legalia-hero">
            <div class="legalia-eyebrow">Legal desk · bantuan hukum awal</div>
            <h1>LEGALIA</h1>
            <p>Pahami persoalan hukum. Siapkan langkah berikutnya.</p>
            <div class="legalia-rule">UMKM · KONTRAK · PERIZINAN · HKI</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(
        "Untuk UMKM, startup, perusahaan, freelancer, dan siapa pun yang ingin memahami langkah hukum berikutnya."
    )
    st.info(DISCLAIMER, icon="⚠️")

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
        st.header("Mulai dari sini")
        st.caption("Pilih fokus, tambahkan konteks bila perlu, lalu tulis pertanyaan Anda.")
        mode = st.selectbox(
            "Fokus pertanyaan",
            list(MODES),
            help="Fokus membantu LEGALIA menyusun jawaban yang lebih relevan.",
        )
        st.caption(MODE_GUIDANCE[mode])
        location = st.text_input(
            "Lokasi atau yurisdiksi (opsional)",
            placeholder="Contoh: Kota Bandung, Jawa Barat",
            help="Isi bila jawaban bergantung pada lokasi usaha atau lembaga tertentu.",
        )

        api_key = env_gemini_key
        with st.expander("Pengaturan lanjutan", expanded=not bool(env_gemini_key)):
            model_name = st.text_input(
                "Model AI",
                value=default_model,
                help="Biarkan nilai bawaan kecuali Anda memang perlu mengganti model.",
            )
            if env_gemini_key:
                st.success("API key siap digunakan dari konfigurasi lokal.", icon="✅")
            else:
                api_key = st.text_input(
                    "Gemini API key",
                    type="password",
                    help="Atau isi GEMINI_API_KEY di file .env.",
                )

        web_search = False
        search_query = ""
        with st.expander("Pencarian web resmi (opsional)"):
            web_search = st.checkbox(
                "Gunakan sumber resmi pemerintah (.go.id)",
                value=False,
                help="Kueri pencarian dikirim ke SerpAPI. Jangan sertakan data pribadi.",
            )
            if web_search:
                search_query = st.text_input(
                    "Kata kunci pencarian",
                    placeholder="Contoh: syarat NIB usaha makanan",
                )

        st.divider()
        with st.expander("Lampirkan dokumen (opsional)"):
            st.caption(
                "Samarkan NIK, NPWP, rekening, dan data sensitif lain. Dokumen hanya diproses di sesi ini."
            )
            doc_kind = st.radio(
                "Dokumen ini digunakan sebagai",
                [
                    "Dokumen kasus / kontrak pengguna",
                    "Korpus hukum (status berlaku belum diverifikasi)",
                ],
            )
            uploads = st.file_uploader(
                "Pilih PDF, DOCX, TXT, MD, CSV, JSON, atau HTML",
                type=["pdf", "docx", "txt", "md", "csv", "json", "html"],
                accept_multiple_files=True,
                key=f"uploads_{st.session_state['upload_version']}",
            )
            if st.button(
                "Tambahkan ke konteks",
                width="stretch",
                type="primary",
                disabled=not uploads,
            ):
                for uploaded in uploads or []:
                    try:
                        pages = extract_document_pages(uploaded.name, uploaded.read())
                        chunks = make_chunks(uploaded.name, pages, doc_kind)
                        st.session_state["documents"][uploaded.name] = chunks
                        st.success(f"{uploaded.name}: {len(chunks)} bagian siap digunakan.")
                    except Exception as exc:
                        st.error(f"{uploaded.name}: gagal dibaca ({str(exc)[:180]})")

            if st.session_state["documents"]:
                st.success(
                    f"{len(st.session_state['documents'])} dokumen siap digunakan.",
                    icon="📎",
                )
                for name, doc_chunks in st.session_state["documents"].items():
                    st.caption(f"• {name} ({len(doc_chunks)} bagian)")
                if st.button("Hapus semua dokumen", width="stretch"):
                    st.session_state["documents"] = {}
                    st.session_state["upload_version"] += 1
                    st.rerun()

        st.divider()
        if st.button("Mulai percakapan baru", width="stretch"):
            st.session_state["chat_history"] = []
            st.session_state["message_sources"] = []
            st.rerun()

        with st.expander("Tautan resmi untuk cek lanjutan"):
            for title, url in OFFICIAL_LINKS:
                st.link_button(title, url, width="stretch")

    # Status basis pengetahuan aktif
    corpus_index: LexicalIndex | None = None
    if backend == "chroma":
        st.success("Basis pengetahuan siap: ChromaDB (Vector RAG).", icon="✅")
    elif backend == "lexical_corpus":
        try:
            corpus_index = get_cached_lexical_index(local_signatures)
            chunk_total = corpus_index.doc_count if corpus_index else 0
            st.success(
                f"Basis pengetahuan siap: korpus hukum lokal (TF-IDF) — "
                f"{len(local_signatures)} dokumen aktif ({chunk_total:,} potongan teks).",
                icon="✅",
            )
        except Exception:
            st.warning("Basis pengetahuan lokal belum siap. Periksa corpus/processed dan manifest.")
    elif backend == "bundle_corpus":
        try:
            corpus_index = get_cached_bundle_index(bundle_signature)
            chunk_total = corpus_index.doc_count if corpus_index else 0
            st.success(
                f"Basis pengetahuan siap: korpus hukum LEGALIA (TF-IDF) — "
                f"{len(active_items)} dokumen aktif ({chunk_total:,} potongan teks).",
                icon="✅",
            )
        except Exception:
            st.warning("Basis pengetahuan belum siap. Periksa data/corpus_bundle.jsonl.gz.")
    else:
        st.warning(
            "Belum ada basis pengetahuan lokal. Anda tetap bisa mengunggah dokumen "
            "atau mengaktifkan pencarian sumber resmi (.go.id)."
        )

    if pending_items:
        with st.expander("Catatan cakupan sumber"):
            st.caption(
                f"{len(pending_items)} sumber dalam manifest belum terindeks "
                "(mis. direktori PBH BPHN terblokir HTTP 403). Gunakan tautan resmi di sidebar untuk verifikasi."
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
        with st.container(border=True):
            st.subheader("Mulai dengan 3 langkah sederhana")
            step1, step2, step3 = st.columns(3)
            with step1:
                st.markdown("**1. Pilih fokus**")
                st.caption("Tentukan jenis bantuan di sidebar.")
            with step2:
                st.markdown("**2. Ceritakan konteks**")
                st.caption("Sebutkan kronologi, pihak, dan tujuan Anda.")
            with step3:
                st.markdown("**3. Tinjau langkahnya**")
                st.caption("Periksa sumber dan batasan jawaban.")
        st.write("Tulis pertanyaan dengan bahasa sehari-hari. Hindari NIK, kata sandi, dan data sensitif.")
        with st.expander("Contoh pertanyaan yang bisa langsung dicoba", expanded=True):
            st.markdown(
                "- **Pembayaran:** Pelanggan belum membayar sesuai kontrak. Bukti apa yang perlu saya siapkan?\n"
                "- **Kontrak:** Tolong tinjau risiko dalam kontrak vendor yang saya unggah.\n"
                "- **Perizinan:** Apa yang perlu diperiksa sebelum mengurus NIB dan merek?\n"
                "- **Somasi:** Bantu susun draf somasi dengan data yang masih kosong diberi placeholder."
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
        "Tulis pertanyaan Anda di sini — misalnya tentang kontrak, NIB, merek, atau somasi...",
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
