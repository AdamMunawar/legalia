# Rancangan Arsitektur & Tech Stack — LEGALIA

Dokumen ini menjelaskan rancangan arsitektur teknis dan pemilihan *tech stack* untuk pengembangan **LEGALIA** (AI Chatbot Bantuan Hukum Awal bagi Pelaku Usaha) pada skala proyek UAS / tugas akhir kuliah, mengacu pada kebutuhan di [PRD.md](file:///d:/madda/Kuliah/Semester%207/Sains%20Data/UAS/legalia/PRD.md) dan *starter template* [chatbot.py](file:///d:/madda/Kuliah/Semester%207/Sains%20Data/UAS/legalia/chatbot.py).

---

## 1. Gambaran Umum Arsitektur

LEGALIA menggunakan arsitektur **Retrieval-Augmented Generation (RAG)** berbasis **LangChain** dan **Google Gemini** yang diintegrasikan dengan antarmuka **Streamlit**. Arsitektur dibagi menjadi dua fase terpisah agar aplikasi berjalan cepat dan tidak mengulang proses ekstraksi dokumen pada setiap sesi percakapan.

### 1.1 Fase 1 — *Offline Indexing Pipeline*
Dilakukan sekali di awal (atau saat ada pembaruan regulasi/dokumen):

```text
Korpus Hukum & Panduan (PDF, HTML, DOCX, Markdown)
   │
   ▼  [Document Loader: PyMuPDF / python-docx / BeautifulSoup]
Ekstraksi Teks & Pembersihan
   │  (Opsional: OCR via Tesseract / Gemini Multimodal untuk PDF hasil scan)
   ▼  [Legal-Aware Text Splitter]
Chunking per Pasal / Bagian + Penyematan Metadata
   │  (Metadata: sumber, nomor_peraturan, tahun, kategori, pasal)
   ▼  [Embedding Model]
Vektorisasi & Penyimpanan ke Vector Database (ChromaDB lokal)
```

### 1.2 Fase 2 — *Online Chat & RAG Pipeline*
Berjalan secara *real-time* saat pengguna berinteraksi melalui UI Streamlit:

```text
Pengguna (Pertanyaan / Kronologi / Upload Draf Kontrak)
   │
   ▼
Streamlit UI (st.chat_input, st.file_uploader, st.session_state)
   │
   ▼  [Intent Routing / Tool Selection]
   ├──► 1. Tanya Hukum / Kasus / Perizinan
   │       └──► RAG Retriever (ChromaDB) ──► Top-K Chunk + Metadata Sumber
   │
   ├──► 2. Review Draf Kontrak (Upload DOCX/PDF)
   │       └──► Ekstraksi Teks Dokumen ──► Konteks Analisis Klausul Berisiko
   │
   ├──► 3. Lookup Data Terstruktur (Direktori LBH / KBLI)
   │       └──► Query ke CSV / JSON lokal (Pandas)
   │
   └──► 4. Pembuatan Draf Dokumen (Kontrak / Somasi Awal)
           └──► Pengisian Template Terkurasi (Markdown / DOCX)
   │
   ▼
LangChain Prompt Assembly
   (SystemMessage + Konteks RAG/Dokumen + Riwayat Chat + Input User)
   │
   ▼
Google Gemini LLM (gemini-2.5-flash / 2.0-flash)
   │
   ▼
Output ke Pengguna
   (Penjelasan Jargon-Free + Referensi Dasar Hukum + Disclaimer + Tombol Download Draf)
```

---

## 2. Tech Stack yang Direkomendasikan

Pemilihan teknologi difokuskan pada kemudahan pengembangan, biaya gratis (*free-tier friendly*), ringan dijalankan di perangkat lokal maupun *cloud* gratis, dan cukup andal untuk memenuhi seluruh fitur pada PRD.

| Lapisan | Teknologi Utama | Alternatif | Fungsi & Alasan Pemilihan |
| :--- | :--- | :--- | :--- |
| **Bahasa Pemrograman** | **Python** (3.10+) | — | Ekosistem AI, NLP, dan *data science* paling lengkap serta selaras dengan `chatbot.py`. |
| **Frontend / UI** | **Streamlit** | Gradio | Sudah digunakan pada starter code; mendukung komponen chat (`st.chat_input`, `st.chat_message`), manajemen sesi (`st.session_state`), upload draf (`st.file_uploader`), dan unduh dokumen (`st.download_button`). |
| **LLM (Model AI)** | **Google Gemini** (`gemini-2.5-flash` / `2.0-flash`) | **Groq** (`llama-3.3-70b`) sebagai *fallback* | Sudah terintegrasi via `langchain-google-genai`; respons cepat, tersedia *free tier*, dan jendela konteks besar untuk menelaah draf kontrak. |
| **Orchestration** | **LangChain** (`langchain`, `langchain-google-genai`, `langchain-community`, `langchain-text-splitters`) | LlamaIndex | Sudah ada di `chatbot.py`; mempermudah penyusunan *pipeline* RAG, *prompt template*, dan *intent routing*. |
| **Embedding Model** | **GoogleGenerativeAIEmbeddings** (`models/text-embedding-004`) | **HuggingFace** (`intfloat/multilingual-e5-small`) | Menggunakan API key yang sama dengan Gemini sehingga tidak membebani RAM lokal. Alternatif HuggingFace cocok jika ingin *embedding* 100% lokal tanpa batas kuota API. |
| **Vector Database** | **ChromaDB** (`langchain-chroma`) | **FAISS** (`faiss-cpu`) | Ringan, tersimpan lokal di folder `./chroma_db` tanpa perlu Docker/server terpisah, dan mendukung *metadata filtering* (mis. filter per peraturan atau tahun). |
| **Document Parsing** | **PyMuPDF** (`pymupdf`) & **python-docx** | `pypdf`, `pdfplumber` | `PyMuPDF` cepat dan akurat mengekstrak teks PDF peraturan perundang-undangan; `python-docx` digunakan untuk membaca unggahan kontrak dan mengekspor draf `.docx`. |
| **OCR (Opsional)** | **Gemini Multimodal** / **Tesseract** (`pytesseract`) | EasyOCR | Menangani dokumen hukum berbentuk hasil pindaian (*scan*) agar tetap terbaca oleh sistem RAG. |
| **Data Terstruktur** | **Pandas** + file **CSV / JSON** | SQLite | Praktis untuk menyimpan dan mencari data Direktori LBH Terakreditasi serta daftar kode KBLI tanpa setup database eksternal. |
| **Web Search (Opsional)** | **SerpAPI** / **DuckDuckGo Search** | Tavily | Placeholder `SERPAPI_API_KEY` sudah tersedia di `chatbot.py`; berguna sebagai cadangan jika pengguna menanyakan regulasi terbaru yang belum masuk ke Vector DB. |
| **Deployment** | **Streamlit Community Cloud** | Hugging Face Spaces | Gratis, terhubung langsung dengan repositori GitHub, dan siap diakses untuk kebutuhan demo atau pengujian UAS. |

---

## 3. Strategi Teknis Kunci (Menjawab Target PRD)

Agar metrik keberhasilan di PRD tercapai (ketepatan isu minimal 85%, 100% rujukan dapat ditelusuri, dan relevansi minimal 90%), beberapa pendekatan teknis berikut perlu diterapkan:

1. **Legal-Aware Chunking (Pemotongan Berbasis Pasal)**
   - Dokumen peraturan tidak dipotong secara acak berdasarkan jumlah karakter semata, melainkan memprioritaskan batas struktur hukum seperti `"BAB "`, `"Pasal "`, atau paragraf (`"\n\n"`).
   - Setiap *chunk* wajib menyimpan **metadata** minimal: `source_name`, `doc_type` (UU/PP/PERMA/Panduan), `year`, dan `url` atau nama file sumber.
2. **Sitasi Wajib & Anti-Halusinasi (*Grounded Generation*)**
   - `SystemMessage` menginstruksikan LLM untuk hanya mengutip pasal/aturan yang muncul pada konteks hasil *retrieval* RAG.
   - Jika konteks tidak ditemukan di Vector DB, chatbot wajib menyatakan keterbatasan sumber dan menyarankan verifikasi ke portal resmi (JDIHN / OSS / DJKI).
3. **Pemisahan Alur Fitur (*Routing*)**
   - **Tanya Jawab Hukum & Legal Triage**: Menggunakan RAG + riwayat percakapan bertahap di `st.session_state`.
   - **Review Kontrak**: Teks dari file `.docx`/`.pdf` yang diunggah pengguna diekstrak lalu dibandingkan terhadap *checklist* klausul penting/berisiko.
   - **Drafting Dokumen (Kontrak / Somasi)**: Menggunakan templat terkurasi dengan *placeholder* yang diisi dari parameter pengguna dan diekspor ke `.docx` atau Markdown.
   - **Rujukan LBH**: Mengambil data terstruktur dari file CSV/JSON direktori LBH berdasarkan domisili/wilayah pengguna.

---

## 4. Rancangan Struktur Direktori Proyek

```text
legalia/
├── .env.example              # Template environment variables (GEMINI_API_KEY, dll.)
├── .gitignore
├── PRD.md                    # Product Requirements Document
├── ARCHITECTURE.md           # Rancangan arsitektur & tech stack
├── requirements.txt          # Daftar library Python yang dibutuhkan
├── app.py                    # Entry point aplikasi Streamlit (pengembangan dari chatbot.py)
├── src/
│   ├── config.py             # Konfigurasi model, path, dan load .env
│   ├── prompts.py            # SystemMessage dan template prompt (Triage, Review, Drafting)
│   ├── rag.py                # Inisialisasi embedding, ChromaDB retriever, dan RAG chain
│   ├── document_utils.py     # Ekstraksi PDF/DOCX upload & generator ekspor draf DOCX
│   └── lookup.py             # Pencarian direktori LBH & KBLI dari CSV/JSON
├── scripts/
│   └── ingest.py             # Script offline untuk memproses dokumen ke ./chroma_db
├── data/
│   ├── raw/                  # Dokumen sumber asli (PDF regulasi, panduan OSS/DJKI)
│   ├── templates/            # Templat kontrak (NDA, MoU, PKWT) & draf somasi
│   └── structured/           # Direktori LBH (CSV/JSON) & referensi KBLI
└── chroma_db/                # Penyimpanan lokal Vector Database (di-ignore di Git jika besar)
```
