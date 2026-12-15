"""Script offline untuk memproses dokumen korpus hukum di data/raw/ ke ChromaDB."""

import sys
from pathlib import Path

# Pastikan root proyek ada di sys.path saat dijalankan langsung
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import docx
import fitz  # PyMuPDF
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config import (
    CHROMA_COLLECTION,
    CHROMA_DB_DIR,
    EMBEDDING_MODEL,
    GEMINI_API_KEY,
    RAW_DATA_DIR,
)


def load_raw_documents(raw_dir: Path) -> list[Document]:
    """Membaca seluruh file PDF, DOCX, TXT, dan MD dari folder data/raw/."""
    docs: list[Document] = []
    if not raw_dir.exists():
        return docs

    for file_path in sorted(raw_dir.rglob("*")):
        if not file_path.is_file() or file_path.name.startswith("."):
            continue

        suffix = file_path.suffix.lower()
        text = ""

        if suffix == ".pdf":
            with fitz.open(file_path) as pdf:
                text = "\n\n".join(
                    page.get_text("text").strip()
                    for page in pdf
                    if page.get_text("text").strip()
                )
        elif suffix == ".docx":
            doc = docx.Document(file_path)
            text = "\n".join(p.text.strip() for p in doc.paragraphs if p.text.strip())
        elif suffix in {".txt", ".md"}:
            text = file_path.read_text(encoding="utf-8", errors="replace").strip()

        if text:
            docs.append(
                Document(
                    page_content=text,
                    metadata={
                        "source": str(file_path.relative_to(PROJECT_ROOT)),
                        "source_name": file_path.stem.replace("_", " "),
                        "file_type": suffix.lstrip("."),
                    },
                )
            )
    return docs


def split_legal_documents(docs: list[Document]) -> list[Document]:
    """Memecah dokumen hukum dengan memprioritaskan batas BAB/Pasal."""
    splitter = RecursiveCharacterTextSplitter(
        separators=["\nBAB ", "\nPasal ", "\n\n", "\n", " ", ""],
        chunk_size=1200,
        chunk_overlap=150,
    )
    return splitter.split_documents(docs)


def main() -> None:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY belum diatur di .env.")

    raw_docs = load_raw_documents(RAW_DATA_DIR)
    if not raw_docs:
        print(f"Tidak ada dokumen ditemukan di {RAW_DATA_DIR}.")
        return

    chunks = split_legal_documents(raw_docs)
    print(f"Memuat {len(raw_docs)} dokumen -> {len(chunks)} chunks.")

    embeddings = GoogleGenerativeAIEmbeddings(
        model=EMBEDDING_MODEL,
        google_api_key=GEMINI_API_KEY,
    )
    Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=CHROMA_COLLECTION,
        persist_directory=str(CHROMA_DB_DIR),
    )
    print(f"Indexing selesai. Vector DB tersimpan di {CHROMA_DB_DIR}")


if __name__ == "__main__":
    main()
