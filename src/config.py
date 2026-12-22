"""Konfigurasi path, model AI, dan environment variables untuk LEGALIA."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
TEMPLATES_DIR = DATA_DIR / "templates"
STRUCTURED_DATA_DIR = DATA_DIR / "structured"
CORPUS_DIR = BASE_DIR / "corpus"
CORPUS_PROCESSED_DIR = CORPUS_DIR / "processed"
CORPUS_MANIFEST_PATH = CORPUS_DIR / "manifest.json"
CHROMA_DB_DIR = BASE_DIR / "chroma_db"

load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY", "")

LLM_MODEL = (
    os.getenv("LEGALIA_LLM_MODEL")
    or os.getenv("GEMINI_MODEL")
    or "gemini-2.5-flash"
)
EMBEDDING_MODEL = os.getenv("LEGALIA_EMBEDDING_MODEL", "models/text-embedding-004")
CHROMA_COLLECTION = os.getenv("LEGALIA_CHROMA_COLLECTION", "legalia_corpus")
RETRIEVER_TOP_K = int(os.getenv("LEGALIA_TOP_K", "6"))
MAX_UPLOAD_MB = 10
MAX_UPLOAD_PDF_PAGES = 150
MAX_UPLOAD_CHARS = 500_000

DISCLAIMER = (
    "Informasi bantuan hukum awal berdasarkan data yang tersedia; bukan pengganti "
    "penilaian, konsultasi, atau pendampingan resmi dari advokat maupun notaris."
)

OFFICIAL_LINKS = [
    ("JDIHN", "https://jdihn.go.id"),
    ("Peraturan.go.id", "https://peraturan.go.id"),
    ("OSS (BKPM)", "https://oss.go.id"),
    ("DJKI", "https://www.dgip.go.id"),
    ("BPHN / Bantuan Hukum", "https://bphn.go.id/layanan/bantuan-hukum/obh"),
    ("Mahkamah Agung", "https://www.mahkamahagung.go.id"),
]
