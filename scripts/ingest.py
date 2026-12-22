"""Script offline untuk memproses dokumen di data/raw/ (dan opsional corpus/processed/) ke ChromaDB."""

import argparse
import json
import sys
from pathlib import Path

# Pastikan root proyek ada di sys.path saat dijalankan langsung
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from langchain_core.documents import Document

from src.config import (
    CHROMA_COLLECTION,
    CHROMA_DB_DIR,
    CORPUS_MANIFEST_PATH,
    CORPUS_PROCESSED_DIR,
    EMBEDDING_MODEL,
    GEMINI_API_KEY,
    RAW_DATA_DIR,
)
from src.document_utils import extract_document_pages


def load_raw_documents(raw_dir: Path) -> list[Document]:
    """Membaca seluruh file dokumen dari folder data/raw/."""
    docs: list[Document] = []
    if not raw_dir.exists():
        return docs

    for file_path in sorted(raw_dir.rglob("*")):
        if not file_path.is_file() or file_path.name.startswith("."):
            continue
        try:
            pages = extract_document_pages(file_path.name, file_path.read_bytes())
        except Exception as exc:
            print(f"[SKIP] {file_path.name}: {exc}")
            continue

        text = "\n\n".join(page_text.strip() for _, page_text in pages if page_text.strip())
        if text:
            docs.append(
                Document(
                    page_content=text,
                    metadata={
                        "source": str(file_path.relative_to(PROJECT_ROOT)),
                        "source_name": file_path.stem.replace("_", " "),
                        "file_type": file_path.suffix.lstrip(".").lower(),
                        "kind": "Korpus data/raw (status berlaku belum diverifikasi)",
                    },
                )
            )
    return docs


def load_processed_corpus_documents(
    manifest_path: Path = CORPUS_MANIFEST_PATH,
    processed_dir: Path = CORPUS_PROCESSED_DIR,
) -> list[Document]:
    """Membaca dokumen JSONL yang sudah diekstrak/OCR dari corpus/processed/."""
    docs: list[Document] = []
    if not manifest_path.exists():
        print(f"Manifest korpus tidak ditemukan: {manifest_path}")
        return docs

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    active = [item for item in manifest if item.get("status") in {"ready", "ready_ocr"}]
    for item in active:
        jsonl_path = processed_dir / f"{item['id']}.jsonl"
        if not jsonl_path.exists():
            print(f"[SKIP] File JSONL tidak ditemukan: {jsonl_path.name}")
            continue
        for line in jsonl_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            text = record.get("text", "").strip()
            if not text:
                continue
            docs.append(
                Document(
                    page_content=text,
                    metadata={
                        "source": record.get("source", item["id"]),
                        "source_name": record.get("source", item["id"]),
                        "page": record.get("page", ""),
                        "url": record.get("url", ""),
                        "landing_url": record.get("landing_url", record.get("url", "")),
                        "kind": record.get("kind", "Korpus hukum terverifikasi"),
                        "document_id": record.get("document_id", item["id"]),
                        "document_part": record.get("document_part", ""),
                        "extraction": record.get("extraction", ""),
                    },
                )
            )
    return docs


def split_legal_documents(docs: list[Document]) -> list[Document]:
    """Memecah dokumen hukum dengan memprioritaskan batas BAB/Pasal."""
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(
        separators=["\nBAB ", "\nPasal ", "\n\n", "\n", " ", ""],
        chunk_size=1200,
        chunk_overlap=150,
    )
    return splitter.split_documents(docs)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest dokumen hukum LEGALIA ke ChromaDB.")
    parser.add_argument(
        "--include-corpus",
        action="store_true",
        help="Sertakan seluruh dokumen terproses dari corpus/processed/ (hasil OCR/ekstraksi).",
    )
    args = parser.parse_args()

    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY belum diatur di .env.")

    try:
        from langchain_chroma import Chroma
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
    except ImportError as exc:
        raise RuntimeError(
            "Dependensi indexing belum lengkap. Jalankan: pip install -r requirements-chroma.txt"
        ) from exc

    raw_docs = load_raw_documents(RAW_DATA_DIR)
    if args.include_corpus:
        corpus_docs = load_processed_corpus_documents()
        print(f"Memuat {len(corpus_docs)} halaman dari corpus/processed/.")
        raw_docs.extend(corpus_docs)

    if not raw_docs:
        print(
            f"Tidak ada dokumen ditemukan di {RAW_DATA_DIR}. "
            "Tambahkan dokumen atau jalankan dengan --include-corpus."
        )
        return

    chunks = split_legal_documents(raw_docs)
    print(f"Memproses {len(raw_docs)} dokumen/halaman -> {len(chunks)} chunks.")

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
