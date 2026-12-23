# LEGALIA — AI Chatbot Bantuan Hukum Awal Pelaku Usaha

**LEGALIA** adalah asisten bantuan hukum awal berbasis AI untuk pelaku UMKM, startup, perusahaan (PT/CV), freelancer, dan lembaga bantuan hukum di Indonesia. Proyek ini dikembangkan untuk UAS Mata Kuliah **Sains Data** oleh Kelompok LEGALIA.

- **Demo Aplikasi**: https://legalia.streamlit.app/
- [PRD.md](PRD.md) — *Product Requirements Document*
- [ARCHITECTURE.md](ARCHITECTURE.md) — Rancangan Arsitektur & *Tech Stack*

---

## Fitur Utama

- **Antarmuka Bersih & Responsif (Desktop & Mobile)**: Desain duotone (`#FAF9F6` & `#1B4965`) dengan `DM Serif Display` untuk identitas `LEGALIA` dan `Inter` untuk teks, sidebar permanen di desktop, serta *drawer* navigasi di mobile.
- **Riwayat Percakapan Sesi & Judul Otomatis**: Menyimpan beberapa percakapan selama sesi browser (`st.session_state`) tanpa perlu login, lengkap dengan tombol **Percakapan baru** dan pembuatan judul otomatis **4 kata** dari pertanyaan pertama.
- **Rolling Summary Ringan**: Percakapan panjang di luar jendela aktif 10 pesan terakhir diringkas otomatis (`summarize_conversation_turns`) agar konteks awal tetap terjaga.
- **Hybrid RAG Pipeline**:
  - **ChromaDB (Vector RAG)** jika `chroma_db/` sudah di-index dan `requirements-chroma.txt` terpasang.
  - **Bundel Korpus Terkompresi (`data/corpus_bundle.jsonl.gz`, 4,74 MB)** untuk deployment Streamlit Cloud (61 dokumen aktif, 15.095 halaman, tanpa biaya API embedding).
  - **Korpus Hukum Lokal (`corpus/processed/`)** saat dijalankan di lingkungan kurasi lokal.
- **Sitasi Sumber Ringkas & Ekspor Draf**: Sumber rujukan RAG ditampilkan ringkas sebagai chip nama dokumen unik, disertai tombol unduh jawaban/draf dalam format `.docx` (atau `.txt` bila `python-docx` belum terpasang).
- **Unggah Dokumen Langsung di Input**: Tombol **`+ Lampirkan dokumen`** terintegrasi di dalam kotak pesan — mendukung `PDF`, `DOCX`, `TXT`, `MD`, `CSV`, `JSON`, dan `HTML` (maks. 10 MB, 150 halaman).
- **Pengalaman Chat & Rate Limit**: Mendukung *Enter* untuk kirim (`Shift+Enter` untuk baris baru), kotak teks melebar otomatis hingga 4 baris, animasi jawaban kata per kata dengan rendering Markdown (`markdown-it-py`), indikator loading, serta *rate limit* per sesi (jeda 4 detik, maks. 20 pesan/10 menit).
- **Keamanan & Perlindungan Pengguna**: Konfigurasi API key dibaca dari `.env` atau `st.secrets` (tidak ditampilkan di UI), pengingat penyamaran data sensitif, disclaimer hukum, dan perlindungan *prompt injection*.

---

## Struktur Proyek

```text
legalia/
├── .env.example                  # Template environment variable lokal
├── .gitignore
├── .streamlit/
│   ├── config.toml               # Konfigurasi UI, tema, & batas upload
│   └── secrets.toml.example      # Template secrets untuk Streamlit Cloud
├── PRD.md                        # Product Requirements Document
├── ARCHITECTURE.md               # Rancangan arsitektur & tech stack
├── requirements.txt              # Dependensi ringan siap Streamlit Cloud
├── requirements-chroma.txt       # Dependensi opsional ChromaDB (lokal)
├── requirements-corpus.txt       # Dependensi OCR & kurasi korpus
├── app.py                        # Entry point aplikasi Streamlit
├── src/
│   ├── __init__.py
│   ├── config.py                 # Konfigurasi path, env, & st.secrets
│   ├── prompts.py                # System prompt LEGALIA & 5 mode layanan
│   ├── rag.py                    # Pipeline RAG hybrid (ChromaDB + bundel/JSONL TF-IDF + Gemini)
│   ├── document_utils.py         # Ekstraksi dokumen, chunking, & ekspor draf DOCX
│   └── lookup.py                 # Pencarian direktori LBH lokal (CSV)
├── scripts/
│   ├── ingest.py                 # Indexing offline ke ./chroma_db (--include-corpus)
│   ├── build_corpus_bundle.py    # Bangun bundel terkompresi untuk Streamlit Cloud
│   ├── collect_corpus.py         # Pengunduhan awal korpus hukum resmi
│   ├── collect_supplements.py    # Pengunduhan dokumen suplemen regulasi
│   ├── complete_corpus.py        # Pengunduhan lanjutan & ekstraksi halaman
│   ├── ocr_corpus.py             # OCR dokumen hasil scan (RapidOCR)
│   ├── finalize_corpus.py        # Penggabungan manifest & inventaris korpus
│   └── verify_corpus.py          # Verifikasi checksum, cakupan halaman, & startup app
├── corpus/                       # Korpus mentah & hasil ekstraksi lokal (di-ignore di Git)
└── data/
    ├── corpus_bundle.jsonl.gz    # Bundel korpus terkompresi siap deploy (61 dokumen)
    ├── corpus_manifest.json      # Metadata & status dokumen bundel
    ├── raw/                      # Dokumen regulasi tambahan (PDF/HTML/MD)
    ├── templates/                # Templat kontrak & draf surat advokasi awal
    └── structured/               # Data terstruktur (Direktori LBH, KBLI)
```

---

## Cara Menjalankan (Lokal)

### Windows PowerShell

Jalankan perintah berikut dari folder proyek:

```powershell
py -3.13 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
streamlit run app.py
```

Jika `.env` sudah ada, lewati `Copy-Item` agar konfigurasi/API key yang lama tidak tertimpa.
Di dalam `.env`, isi minimal:

```dotenv
GEMINI_API_KEY=ISI_KEY_GEMINI_ANDA
LEGALIA_LLM_MODEL=gemini-3.5-flash-lite
```

Setelah Streamlit berjalan, buka [http://localhost:8501](http://localhost:8501). Jangan commit
`.env` karena file tersebut berisi API key dan sudah diabaikan oleh Git.

### macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
nano .env
streamlit run app.py
```

### Vector RAG lokal dengan ChromaDB (opsional)

Untuk mengaktifkan index vektor lokal, pasang dependensi tambahan lalu jalankan ingest:

```bash
python -m pip install -r requirements-chroma.txt
python scripts/ingest.py --include-corpus
streamlit run app.py
```

Tanpa langkah ini, aplikasi tetap dapat menggunakan korpus bundel atau korpus lokal yang tersedia.

## Panduan Penggunaan Lokal

1. Pastikan `GEMINI_API_KEY` sudah diisi di file `.env` (perubahan `.env` otomatis terbaca).
2. Di layar awal (*New Chat*), pilih salah satu kartu contoh pertanyaan (desktop) atau tulis langsung persoalan hukum Anda beserta kronologi dan pihak terkait, lalu tekan **`Enter`** (gunakan **`Shift+Enter`** untuk baris baru). Hindari memasukkan NIK, kata sandi, atau data sensitif.
3. Untuk meninjau kontrak atau dokumen pendukung, klik **`+ Lampirkan dokumen`** di dalam kotak input (`PDF`, `DOCX`, `TXT`, `MD`, `CSV`, `JSON`, `HTML`).
4. Periksa chip **`Sumber:`** di bawah jawaban untuk melihat daftar dokumen rujukan, atau klik **`Unduh draf (.docx)`** untuk menyimpan hasilnya.
5. Gunakan tombol **`Percakapan baru`** di sidebar (atau daftar **`Terbaru`**) untuk memulai dan berpindah antar percakapan dalam sesi yang sama.

### Restart aplikasi lokal

Di terminal Streamlit, tekan `Ctrl+C`, lalu jalankan kembali:

```powershell
streamlit run app.py
```

Jika port `8501` sedang dipakai proses lain, gunakan port alternatif:

```powershell
streamlit run app.py --server.port 8502
```

Kemudian buka [http://localhost:8502](http://localhost:8502).

### Troubleshooting singkat

- **API key belum ditemukan**: pastikan file `.env` berada di root proyek dan berisi `GEMINI_API_KEY` (atau isi di Streamlit Secrets saat deploy).
- **Model `404 NOT_FOUND`**: gunakan `LEGALIA_LLM_MODEL=gemini-3.5-flash-lite`.
- **Model `503 UNAVAILABLE` / sedang padat**: aplikasi otomatis mencoba `gemini-3.1-flash-lite` sebagai model cadangan.
- **Rate limit sesi aktif**: tunggu 4 detik antar pesan (atau beberapa menit jika mencapai batas 20 pesan/10 menit).
- **PDF hasil scan tidak terbaca**: lakukan OCR terlebih dahulu; aplikasi hanya dapat mengekstrak teks yang tersedia.

---

## Deploy ke Streamlit Community Cloud

1. Pastikan perubahan sudah di-merge ke branch yang akan di-deploy (mis. `main` atau `staging`) di repo GitHub `AdamMunawar/legalia`.
2. Buka [share.streamlit.io](https://share.streamlit.io) → **Create app** → pilih repository **AdamMunawar/legalia**.
3. Isi konfigurasi:
   - **Branch**: `main` (atau `staging` saat uji coba)
   - **Main file path**: `app.py`
   - **Python version** (Advanced settings): `3.12` atau `3.13`
4. Di menu **Advanced settings → Secrets**, tempel isi dari `.streamlit/secrets.toml.example` dengan API key asli:
   ```toml
   GEMINI_API_KEY = "ISI_KEY_GEMINI_ANDA"
   LEGALIA_LLM_MODEL = "gemini-3.5-flash-lite"
   LEGALIA_LLM_FALLBACK_MODEL = "gemini-3.1-flash-lite"
   SERPAPI_API_KEY = ""
   ```
5. Klik **Deploy**. Bundel korpus hukum `data/corpus_bundle.jsonl.gz` (4,74 MB) otomatis termuat sehingga 61 dokumen hukum langsung aktif tanpa setup database eksternal.

### Memperbarui Bundel Korpus
Setelah memperbarui data di `corpus/processed/`, jalankan:
```bash
python scripts/build_corpus_bundle.py
python scripts/verify_corpus.py
```
