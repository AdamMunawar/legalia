"""Konfigurasi path, model AI, environment variables, dan Streamlit secrets untuk LEGALIA."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
TEMPLATES_DIR = DATA_DIR / "templates"
STRUCTURED_DATA_DIR = DATA_DIR / "structured"
CORPUS_BUNDLE_PATH = DATA_DIR / "corpus_bundle.jsonl.gz"
CORPUS_BUNDLE_MANIFEST_PATH = DATA_DIR / "corpus_manifest.json"
CORPUS_DIR = BASE_DIR / "corpus"
CORPUS_PROCESSED_DIR = CORPUS_DIR / "processed"
CORPUS_MANIFEST_PATH = CORPUS_DIR / "manifest.json"
CHROMA_DB_DIR = BASE_DIR / "chroma_db"

load_dotenv(BASE_DIR / ".env")


def get_setting(name: str, default: str = "") -> str:
    """Membaca konfigurasi dari .env / environment variable lalu fallback ke st.secrets."""
    load_dotenv(BASE_DIR / ".env", override=True)
    value = os.getenv(name)
    if value is not None and value != "":
        return str(value)
    try:
        import streamlit as st

        secret_value = st.secrets.get(name)
        if secret_value is not None and str(secret_value) != "":
            return str(secret_value)
    except Exception:
        # Di luar runtime Streamlit atau saat secrets.toml belum dibuat.
        pass
    return default


def get_gemini_api_key() -> str:
    return get_setting("GEMINI_API_KEY") or get_setting("GOOGLE_API_KEY")


def get_serpapi_api_key() -> str:
    return get_setting("SERPAPI_API_KEY")


def get_llm_model() -> str:
    return (
        get_setting("LEGALIA_LLM_MODEL")
        or get_setting("GEMINI_MODEL")
        or "gemini-3.5-flash-lite"
    )


def get_llm_fallback_model() -> str:
    return get_setting("LEGALIA_LLM_FALLBACK_MODEL", "gemini-3.1-flash-lite")


def get_retriever_top_k() -> int:
    try:
        return max(1, int(get_setting("LEGALIA_TOP_K", "6")))
    except ValueError:
        return 6


# Nilai snapshot awal (untuk kompatibilitas impor langsung di skrip offline).
GEMINI_API_KEY = get_gemini_api_key()
GROQ_API_KEY = get_setting("GROQ_API_KEY")
SERPAPI_API_KEY = get_serpapi_api_key()

LLM_MODEL = get_llm_model()
LLM_FALLBACK_MODEL = get_llm_fallback_model()
EMBEDDING_MODEL = get_setting("LEGALIA_EMBEDDING_MODEL", "models/text-embedding-004")
CHROMA_COLLECTION = get_setting("LEGALIA_CHROMA_COLLECTION", "legalia_corpus")
RETRIEVER_TOP_K = get_retriever_top_k()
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
