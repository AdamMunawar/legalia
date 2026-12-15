"""Konfigurasi path, model AI, dan environment variables untuk LEGALIA."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
TEMPLATES_DIR = DATA_DIR / "templates"
STRUCTURED_DATA_DIR = DATA_DIR / "structured"
CHROMA_DB_DIR = BASE_DIR / "chroma_db"

load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY", "")

LLM_MODEL = os.getenv("LEGALIA_LLM_MODEL", "gemini-2.5-flash")
EMBEDDING_MODEL = os.getenv("LEGALIA_EMBEDDING_MODEL", "models/text-embedding-004")
CHROMA_COLLECTION = os.getenv("LEGALIA_CHROMA_COLLECTION", "legalia_corpus")
RETRIEVER_TOP_K = int(os.getenv("LEGALIA_TOP_K", "4"))
