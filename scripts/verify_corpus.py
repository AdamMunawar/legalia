"""Offline checks for corpus provenance, retrieval coverage, and Streamlit app startup."""

import ast
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> dict:
    manifest = json.loads((ROOT / "corpus/manifest.json").read_text(encoding="utf-8"))
    active = [x for x in manifest if x.get("status") in {"ready", "ready_ocr"}]

    for item in active:
        raw = ROOT / "corpus/raw" / f"{item['id']}.pdf"
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == item["sha256"], item["id"] + " checksum"
        records = [
            json.loads(line)
            for line in (ROOT / "corpus/processed" / f"{item['id']}.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        pages = [x["page"] for x in records]
        excluded = item.get("excluded_noncontent_pages", [])
        assert len(pages) == len(set(pages)), item["id"] + " duplicate pages"
        assert set(pages) | set(excluded) == set(range(1, item["pages"] + 1)), item["id"] + " missing pages"
        assert not (set(pages) & set(excluded)), item["id"] + " excluded pages indexed"
        assert all(x["text"].strip() and x["url"] == item["pdf_url"] for x in records), item["id"] + " source mismatch"
        assert len(records) == item["indexed_pages"], item["id"] + " page count mismatch"

    for py_file in [
        ROOT / "app.py",
        ROOT / "scripts/ingest.py",
        ROOT / "src/config.py",
        ROOT / "src/document_utils.py",
        ROOT / "src/lookup.py",
        ROOT / "src/prompts.py",
        ROOT / "src/rag.py",
    ]:
        ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))

    from src.rag import LexicalIndex, get_corpus_signatures, load_corpus_chunks, load_corpus_manifest

    manifest_active, _ = load_corpus_manifest()
    signatures = get_corpus_signatures(manifest_active)
    chunks = load_corpus_chunks(signatures)
    index = LexicalIndex(chunks)

    queries = [
        "syarat sah persetujuan 1320",
        "gugatan sederhana keberatan",
        "mediator mediasi pengadilan",
        "pendaftaran merek",
        "sertifikat pemenuhan komitmen pangan industri rumah tangga",
    ]
    for query in queries:
        started = time.monotonic()
        found = index.search(query)
        assert found and all(x.get("url") and x.get("page") for x in found), f"No result for: {query}"
        print(query, round(time.monotonic() - started, 3), [x["source"][:60] for x in found[:2]])

    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=90)
    assert not app.exception, str(app.exception)

    result = {
        "active_documents": len(active),
        "indexed_pages": sum(x["indexed_pages"] for x in active),
        "chunks": len(chunks),
        "integrity": "passed",
        "startup": "passed",
        "retrieval": "smoke test only; not expert legal evaluation",
    }
    print(json.dumps(result))
    return result


if __name__ == "__main__":
    main()
