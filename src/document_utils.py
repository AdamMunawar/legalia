"""Utilitas ekstraksi teks dokumen unggahan (PDF/DOCX) dan ekspor draf DOCX."""

from io import BytesIO
import docx
import fitz  # PyMuPDF


def extract_text_from_upload(file_name: str, file_bytes: bytes) -> str:
    """Mengekstrak teks mentah dari file PDF, DOCX, TXT, atau Markdown yang diunggah."""
    lower_name = file_name.lower()

    if lower_name.endswith(".pdf"):
        pages = []
        with fitz.open(stream=file_bytes, filetype="pdf") as pdf:
            for idx, page in enumerate(pdf, start=1):
                text = page.get_text("text").strip()
                if text:
                    pages.append(f"[Halaman {idx}]\n{text}")
        return "\n\n".join(pages)

    if lower_name.endswith(".docx"):
        doc = docx.Document(BytesIO(file_bytes))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs)

    if lower_name.endswith((".txt", ".md")):
        return file_bytes.decode("utf-8", errors="replace").strip()

    raise ValueError(f"Format file belum didukung: {file_name}")


def build_docx_bytes(title: str, content: str) -> bytes:
    """Mengonversi teks draf dokumen hukum menjadi file DOCX siap unduh."""
    doc = docx.Document()
    doc.add_heading(title, level=1)
    for line in content.splitlines():
        doc.add_paragraph(line)

    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.read()
