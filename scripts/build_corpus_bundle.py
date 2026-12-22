"""Bangun bundel korpus terkompresi ringan untuk deployment Streamlit Cloud."""

import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPUS_DIR = ROOT / "corpus"
PROCESSED_DIR = CORPUS_DIR / "processed"
MANIFEST_PATH = CORPUS_DIR / "manifest.json"
OUT_BUNDLE = ROOT / "data" / "corpus_bundle.jsonl.gz"
OUT_MANIFEST = ROOT / "data" / "corpus_manifest.json"


def main() -> None:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Manifest tidak ditemukan: {MANIFEST_PATH}")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    active = [item for item in manifest if item.get("status") in {"ready", "ready_ocr"}]

    OUT_BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    compact_manifest = []
    page_count = 0

    with gzip.open(OUT_BUNDLE, "wt", encoding="utf-8", compresslevel=9) as gz:
        for item in active:
            jsonl_path = PROCESSED_DIR / f"{item['id']}.jsonl"
            if not jsonl_path.exists():
                raise FileNotFoundError(f"Index tidak ditemukan: {jsonl_path}")

            compact_manifest.append(
                {
                    "id": item["id"],
                    "title": item["title"],
                    "status": item["status"],
                    "legal_note": item.get("legal_note", ""),
                    "pdf_url": item.get("pdf_url", ""),
                    "landing_url": item.get("landing_url", item.get("pdf_url", "")),
                    "document_part": item.get("document_part", ""),
                    "pages": item.get("pages", 0),
                    "indexed_pages": item.get("indexed_pages", 0),
                    "checked_at": item.get("checked_at", ""),
                }
            )

            for line in jsonl_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                # Simpan field minimum per halaman; metadata dokumen diambil dari manifest.
                compact_rec = {
                    "id": item["id"],
                    "p": rec["page"],
                    "t": rec["text"],
                    "e": rec.get("extraction", "digital"),
                    "k": rec.get("kind", ""),
                }
                gz.write(json.dumps(compact_rec, ensure_ascii=False) + "\n")
                page_count += 1

    # Catat juga item yang belum terindeks agar transparan di UI.
    pending = [
        {
            "id": item["id"],
            "title": item["title"],
            "status": item.get("status", "failed"),
            "legal_note": item.get("legal_note", ""),
        }
        for item in manifest
        if item.get("status") not in {"ready", "ready_ocr"}
    ]
    OUT_MANIFEST.write_text(
        json.dumps(compact_manifest + pending, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    bundle_mb = OUT_BUNDLE.stat().st_size / (1024 * 1024)
    print(
        f"Bundle selesai: {len(active)} dokumen aktif, {len(pending)} tertunda, "
        f"{page_count} halaman -> {OUT_BUNDLE.name} ({bundle_mb:.2f} MB)"
    )


if __name__ == "__main__":
    main()
