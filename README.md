# LEGALIA — AI Chatbot Bantuan Hukum Awal Pelaku Usaha

**LEGALIA** adalah asisten bantuan hukum awal berbasis AI untuk pelaku UMKM, startup, perusahaan (PT/CV), freelancer, dan lembaga bantuan hukum di Indonesia. Proyek ini dikembangkan untuk UAS Mata Kuliah **Sains Data** oleh Kelompok LEGALIA.

Dokumentasi rancangan:
- [PRD.md](PRD.md) — *Product Requirements Document*
- [ARCHITECTURE.md](ARCHITECTURE.md) — Rancangan Arsitektur & *Tech Stack*

---

## Struktur Proyek

```text
legalia/
├── .env.example              # Template API key & environment variables
├── .gitignore
├── PRD.md                    # Product Requirements Document
├── ARCHITECTURE.md           # Rancangan arsitektur & tech stack
├── requirements.txt          # Dependensi Python
├── app.py                    # Entry point aplikasi Streamlit
├── src/
│   ├── __init__.py
│   ├── config.py             # Konfigurasi path, model, dan environment
│   ├── prompts.py            # System prompt LEGALIA & instruksi RAG
│   ├── rag.py                # Pipeline RAG (ChromaDB + Gemini + LangChain)
│   ├── document_utils.py     # Ekstraksi PDF/DOCX & ekspor draf dokumen
│   └── lookup.py             # Pencarian direktori LBH & KBLI (CSV/JSON)
├── scripts/
│   └── ingest.py             # Script offline indexing dokumen ke ./chroma_db
└── data/
    ├── raw/                  # Dokumen regulasi & panduan resmi (PDF/HTML/MD)
    ├── templates/            # Templat kontrak & draf surat advokasi awal
    └── structured/           # Data terstruktur (Direktori LBH, KBLI)
```

---

## Cara Menjalankan (Lokal)

1. **Buat dan aktifkan virtual environment**:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   ```

2. **Install dependensi**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Konfigurasi API Key**:
   Salin `.env.example` menjadi `.env` dan isi `GEMINI_API_KEY`:
   ```bash
   cp .env.example .env
   ```

4. **Indexing Korpus Hukum (Offline, jalankan saat ada dokumen baru di `data/raw/`)**:
   ```bash
   python scripts/ingest.py
   ```

5. **Jalankan Aplikasi Streamlit**:
   ```bash
   streamlit run app.py
   ```
