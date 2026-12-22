"""Utilitas ekstraksi teks dokumen unggahan, chunking, dan ekspor draf DOCX/TXT."""

from io import BytesIO
from pathlib import Path
import re
import zipfile
from xml.etree import ElementTree

from src.config import MAX_UPLOAD_CHARS, MAX_UPLOAD_MB, MAX_UPLOAD_PDF_PAGES


def extract_document_pages(file_name: str, file_bytes: bytes) -> list[tuple[int, str]]:
    """Mengekstrak teks per halaman/bagian dari PDF, DOCX, TXT, MD, CSV, JSON, atau HTML."""
    if len(file_bytes) > MAX_UPLOAD_MB * 1024 * 1024:
        raise ValueError(f"Ukuran dokumen maksimal {MAX_UPLOAD_MB} MB.")

    suffix = Path(file_name).suffix.lower()
    pages: list[tuple[int, str]]

    if suffix == ".pdf":
        pages = _extract_pdf_pages(file_bytes)
        if len(pages) > MAX_UPLOAD_PDF_PAGES:
            raise ValueError(
                f"Maksimal {MAX_UPLOAD_PDF_PAGES} halaman per dokumen; pisahkan dokumen terlebih dahulu."
            )
        empty = [str(page_num) for page_num, text in pages if not text.strip()]
        if empty:
            preview = ", ".join(empty[:15])
            raise ValueError(
                f"Halaman tidak terbaca: {preview}. Lakukan OCR lalu unggah kembali; dokumen belum diindeks."
            )
    elif suffix == ".docx":
        pages = [(1, _extract_docx_text(file_bytes))]
    elif suffix in {".txt", ".md", ".csv", ".json", ".html"}:
        text = file_bytes.decode("utf-8-sig", errors="replace")
        if suffix == ".html":
            text = re.sub(r"<[^>]+>", " ", text)
        pages = [(1, text)]
    else:
        raise ValueError(f"Format file belum didukung: {file_name}")

    if not any(text.strip() for _, text in pages):
        raise ValueError("Dokumen kosong atau memerlukan OCR.")
    if sum(len(text) for _, text in pages) > MAX_UPLOAD_CHARS:
        raise ValueError("Teks terlalu panjang; pisahkan dokumen terlebih dahulu.")
    return pages


def extract_text_from_upload(file_name: str, file_bytes: bytes) -> str:
    """Mengekstrak teks gabungan dari file unggahan."""
    pages = extract_document_pages(file_name, file_bytes)
    if len(pages) == 1 and pages[0][0] == 1:
        return pages[0][1].strip()
    return "\n\n".join(f"[Halaman {page}]\n{text.strip()}" for page, text in pages if text.strip())


def make_chunks(
    source_name: str,
    pages: list[tuple[int, str]],
    kind: str,
    chunk_size: int = 1200,
    stride: int = 1000,
    extra: dict | None = None,
) -> list[dict]:
    """Memecah teks halaman menjadi potongan tumpang-tindih dengan metadata sumber."""
    chunks: list[dict] = []
    for page, text in pages:
        for start in range(0, len(text), stride):
            part = text[start : start + chunk_size].strip()
            if not part:
                continue
            item = {
                "source": source_name,
                "page": page,
                "kind": kind,
                "text": part,
            }
            if extra:
                item.update(extra)
            chunks.append(item)
    return chunks


def has_docx_export() -> bool:
    """Cek apakah library python-docx tersedia untuk ekspor .docx."""
    try:
        import docx  # noqa: F401
        return True
    except ImportError:
        return False


def build_docx_bytes(title: str, content: str) -> bytes:
    """Mengonversi teks draf dokumen hukum menjadi file DOCX siap unduh."""
    import docx

    doc = docx.Document()
    doc.add_heading(title, level=1)
    for line in content.splitlines():
        doc.add_paragraph(line)

    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.read()


def _extract_pdf_pages(file_bytes: bytes) -> list[tuple[int, str]]:
    try:
        import fitz  # PyMuPDF

        with fitz.open(stream=file_bytes, filetype="pdf") as pdf:
            return [(idx, page.get_text("text") or "") for idx, page in enumerate(pdf, start=1)]
    except ImportError:
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(file_bytes))
        return [(idx, page.extract_text() or "") for idx, page in enumerate(reader.pages, start=1)]


def _extract_docx_text(file_bytes: bytes) -> str:
    try:
        import docx

        document = docx.Document(BytesIO(file_bytes))
        return "\n".join(p.text.strip() for p in document.paragraphs if p.text.strip())
    except ImportError:
        with zipfile.ZipFile(BytesIO(file_bytes)) as archive:
            entry = archive.getinfo("word/document.xml")
            if entry.file_size > 5 * 1024 * 1024:
                raise ValueError("Isi DOCX terlalu besar.")
            root = ElementTree.fromstring(archive.read(entry))
            ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            return "\n".join("".join(p.itertext()) for p in root.findall(".//w:p", ns))
