# LEGALIA — AI Chatbot Bantuan Hukum Awal Pelaku Usaha

**LEGALIA** adalah asisten bantuan hukum awal berbasis AI untuk pelaku UMKM, startup, perusahaan (PT/CV), freelancer, dan lembaga bantuan hukum di Indonesia. Proyek ini dikembangkan untuk UAS Mata Kuliah **Sains Data** oleh Kelompok LEGALIA.

Dokumentasi rancangan:
- [PRD.md](PRD.md) — *Product Requirements Document*
- [ARCHITECTURE.md](ARCHITECTURE.md) — Rancangan Arsitektur & *Tech Stack*

---

## Fitur Utama

- **5 Mode Layanan Hukum**: Pemetaan masalah & kronologi, Penelusuran dasar hukum, Drafting & review kontrak, Perizinan & kekayaan intelektual, serta Dokumen advokasi & rujukan.
- **Hybrid RAG Pipeline**:
  - **ChromaDB (Vector RAG)** jika `chroma_db/` sudah di-index dan paket vektor terpasang.
  - **Korpus Hukum Lokal (TF-IDF Inverted Index)** otomatis aktif sebagai fallback saat `corpus/processed/` tersedia — tanpa biaya API embedding.
- **Sitasi Terverifikasi & Anti-Halusinasi**: Referensi berformat `[S1]`, `[S2]`, dst. lengkap dengan nama sumber, halaman/bagian, catatan status berlaku/OCR, dan tautan sumber resmi.
- **Unggah & Telaah Dokumen Pendukung**: Mendukung `PDF`, `DOCX`, `TXT`, `MD`, `CSV`, `JSON`, dan `HTML` dengan validasi ukuran, batas halaman, serta deteksi halaman PDF hasil scan yang belum di-OCR.
- **Pencarian Web Resmi Opsional (`.go.id`)**: Terbatas pada domain pemerintah melalui SerpAPI bila diaktifkan.
- **Rujukan LBH & Direktori Resmi**: Terintegrasi dengan `data/structured/lbh_directory.csv` serta tautan langsung ke JDIHN, Peraturan.go.id, OSS, DJKI, BPHN, dan Mahkamah Agung.
- **Ekspor Draf & Perlindungan Pengguna**: Unduh jawaban/draf sebagai `.docx` (bila `python-docx` tersedia) atau `.txt`, pengingat penyamaran data sensitif, disclaimer, dan perlindungan *prompt injection*.

---

## Struktur Proyek

```text
legalia/
├── .env.example              # Template API key & environment variables
├── .gitignore
├── PRD.md                    # Product Requirements Document
├── ARCHITECTURE.md           # Rancangan arsitektur & tech stack
├── requirements.txt          # Dependensi utama aplikasi & ChromaDB
├── requirements-corpus.txt   # Dependensi ringan + OCR untuk kurasi korpus
├── app.py                    # Entry point aplikasi Streamlit
├── src/
│   ├── __init__.py
│   ├── config.py             # Konfigurasi path, model, disclaimer, & tautan resmi
│   ├── prompts.py            # System prompt LEGALIA & 5 mode layanan
│   ├── rag.py                # Pipeline RAG hybrid (ChromaDB + TF-IDF + Gemini + SerpAPI)
│   ├── document_utils.py     # Ekstraksi dokumen, chunking, & ekspor draf DOCX
│   └── lookup.py             # Pencarian direktori LBH lokal (CSV)
├── scripts/
│   ├── ingest.py             # Indexing offline ke ./chroma_db (mendukung --include-corpus)
│   ├── collect_corpus.py     # Pengunduhan awal korpus hukum resmi
│   ├── collect_supplements.py# Pengunduhan dokumen suplemen regulasi
│   ├── complete_corpus.py    # Pengunduhan lanjutan & ekstraksi halaman
│   ├── ocr_corpus.py         # OCR dokumen hasil scan (RapidOCR)
│   ├── finalize_corpus.py    # Penggabungan manifest & inventaris korpus
│   └── verify_corpus.py      # Verifikasi checksum, cakupan halaman, & startup app
├── corpus/                   # Korpus lokal (di-ignore di Git karena ukuran besar)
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
   *(Opsional, hanya untuk mode korpus lokal & OCR tanpa ChromaDB)*:
   ```bash
   pip install -r requirements-corpus.txt
   ```

3. **Konfigurasi API Key**:
   Salin `.env.example` menjadi `.env` dan isi `GEMINI_API_KEY`:
   ```bash
   cp .env.example .env
   ```

4. **Indexing Korpus ke ChromaDB (Opsional, saat memakai Vector RAG)**:
   ```bash
   # Dari folder data/raw/
   python scripts/ingest.py

   # Atau sertakan korpus hasil ekstraksi/OCR di corpus/processed/
   python scripts/ingest.py --include-corpus
   ```

5. **Verifikasi Korpus & Startup Aplikasi (Opsional)**:
   ```bash
   python scripts/verify_corpus.py
   ```

6. **Jalankan Aplikasi Streamlit**:
   ```bash
   streamlit run app.py
   ```
