# LEGALIA — AI Chatbot Bantuan Hukum Awal Pelaku Usaha

**LEGALIA** adalah asisten bantuan hukum awal berbasis AI untuk pelaku UMKM, startup, perusahaan (PT/CV), freelancer, dan lembaga bantuan hukum di Indonesia. Proyek ini dikembangkan untuk UAS Mata Kuliah **Sains Data** oleh Kelompok LEGALIA.

Dokumentasi rancangan:
- [PRD.md](PRD.md) — *Product Requirements Document*
- [ARCHITECTURE.md](ARCHITECTURE.md) — Rancangan Arsitektur & *Tech Stack*

---

## Fitur Utama

- **5 Mode Layanan Hukum**: Pemetaan masalah & kronologi, Penelusuran dasar hukum, Drafting & review kontrak, Perizinan & kekayaan intelektual, serta Dokumen advokasi & rujukan.
- **Hybrid RAG Pipeline**:
  - **ChromaDB (Vector RAG)** jika `chroma_db/` sudah di-index dan `requirements-chroma.txt` terpasang.
  - **Bundel Korpus Terkompresi (`data/corpus_bundle.jsonl.gz`, 4,74 MB)** untuk deployment Streamlit Cloud (61 dokumen aktif, 15.095 halaman, tanpa biaya API embedding).
  - **Korpus Hukum Lokal (`corpus/processed/`)** saat dijalankan di lingkungan kurasi lokal.
- **Sitasi Terverifikasi & Anti-Halusinasi**: Referensi berformat `[S1]`, `[S2]`, dst. lengkap dengan nama sumber, halaman/bagian, catatan status berlaku/OCR, dan tautan sumber resmi.
- **Unggah & Telaah Dokumen Pendukung**: Mendukung `PDF`, `DOCX`, `TXT`, `MD`, `CSV`, `JSON`, dan `HTML` dengan validasi ukuran (10 MB), batas halaman (150), serta deteksi halaman PDF hasil scan yang belum di-OCR.
- **Pencarian Web Resmi Opsional (`.go.id`)**: Terbatas pada domain pemerintah melalui SerpAPI bila diaktifkan.
- **Rujukan LBH & Direktori Resmi**: Terintegrasi dengan `data/structured/lbh_directory.csv` serta tautan langsung ke JDIHN, Peraturan.go.id, OSS, DJKI, BPHN, dan Mahkamah Agung.
- **Ekspor Draf & Perlindungan Pengguna**: Unduh jawaban/draf sebagai `.docx` (atau `.txt` bila `python-docx` belum terpasang), pengingat penyamaran data sensitif, disclaimer, dan perlindungan *prompt injection*.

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

1. Pilih mode layanan yang sesuai di sidebar, lalu isi lokasi/yurisdiksi bila relevan.
2. Tulis pertanyaan dengan kronologi, pihak yang terlibat, dan hasil yang diharapkan. Jangan masukkan NIK,
   kata sandi, atau data sensitif yang tidak diperlukan.
3. Untuk meninjau kontrak atau dokumen, unggah file melalui sidebar. Format yang didukung: `PDF`, `DOCX`,
   `TXT`, `MD`, `CSV`, `JSON`, dan `HTML`.
4. Aktifkan pencarian web resmi hanya jika `SERPAPI_API_KEY` sudah diisi; pencarian dibatasi ke domain
   pemerintah `.go.id`.
5. Periksa sumber `[S1]`, `[S2]`, dan seterusnya pada jawaban. Jawaban dapat diunduh sebagai `.docx` atau
   `.txt` dari tombol unduh yang tersedia.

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

- **API key belum ditemukan**: pastikan file `.env` berada di root proyek dan berisi `GEMINI_API_KEY`.
- **Model `404 NOT_FOUND`**: gunakan `LEGALIA_LLM_MODEL=gemini-3.5-flash-lite`, lalu restart Streamlit.
- **Model `503 UNAVAILABLE` / sedang padat**: aplikasi otomatis mencoba `gemini-3.1-flash-lite` sebagai model cadangan.
- **Jawaban gagal dibuat**: periksa koneksi internet, API key, kuota Gemini, dan detail teknis yang tampil di bawah pesan error.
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
