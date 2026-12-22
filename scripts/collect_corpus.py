"""Download official legal texts and build a page-preserving corpus. Run manually."""
import concurrent.futures
import hashlib
import html
import io
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent / "corpus"
SPECS = [
("uu-no-6-tahun-2023", "Cipta Kerja", "Baca bersama undang-undang yang diubah dan putusan MK terkait; bukan naskah konsolidasi."),
("pp-no-28-tahun-2025", "Perizinan berusaha berbasis risiko", "Menggantikan PP 5/2021. Periksa kelengkapan lampiran sektoral."),
("pp-no-7-tahun-2021", "Kemudahan pelindungan dan pemberdayaan UMKM", "Periksa perubahan dan aturan pelaksana."),
("pp-no-8-tahun-2021", "Modal dasar dan perseroan UMK", "Baca bersama UU Perseroan Terbatas dan UU 6/2023."),
("uu-no-40-tahun-2007", "Perseroan Terbatas", "Naskah dasar, bukan konsolidasi; baca perubahan dalam UU 6/2023."),
("uu-no-20-tahun-2008", "Usaha Mikro Kecil dan Menengah", "Naskah dasar, bukan konsolidasi; baca perubahan dalam UU 6/2023 dan PP 7/2021."),
("uu-no-8-tahun-1999", "Perlindungan Konsumen", "Periksa aturan sektoral dan perkembangan putusan."),
("uu-no-20-tahun-2016", "Merek dan Indikasi Geografis", "Naskah dasar, bukan konsolidasi; periksa perubahan UU 6/2023."),
("uu-no-28-tahun-2014", "Hak Cipta", "Periksa perubahan dan aturan pelaksana."),
("uu-no-30-tahun-2000", "Rahasia Dagang", "Relevan untuk kerahasiaan/NDA; periksa hubungan kontraktual."),
("uu-no-13-tahun-2003", "Ketenagakerjaan", "Naskah dasar telah diubah; wajib baca UU 6/2023 dan putusan MK terkait. Jangan gunakan sendiri."),
("pp-no-35-tahun-2021", "PKWT alih daya waktu kerja dan PHK", "Periksa UU 6/2023 dan putusan MK 168/PUU-XXI/2023 serta perkembangan sesudahnya."),
("uu-no-2-tahun-2004", "Penyelesaian Perselisihan Hubungan Industrial", "Periksa putusan dan aturan acara terbaru."),
("uu-no-30-tahun-1999", "Arbitrase dan Alternatif Penyelesaian Sengketa", "Periksa aturan acara dan kesepakatan para pihak."),
("uu-no-16-tahun-2011", "Bantuan Hukum", "Kelayakan penerima tidak otomatis mencakup semua pelaku usaha."),
("pp-no-42-tahun-2013", "Syarat dan tata cara pemberian bantuan hukum", "Periksa direktori organisasi terakreditasi terbaru secara terpisah."),
("uu-no-27-tahun-2022", "Pelindungan Data Pribadi", "Periksa aturan pelaksana dan perkembangan kelembagaan."),
("pp-no-42-tahun-2024", "Penyelenggaraan bidang jaminan produk halal", "Periksa aturan pelaksana dan jadwal kewajiban sesuai kategori produk."),
("uu-no-33-tahun-2014", "Jaminan Produk Halal", "Naskah dasar, bukan konsolidasi; baca UU 6/2023 dan PP 42/2024."),
]

def fetch(url):
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 LEGALIA academic corpus"})
    with urlopen(req, timeout=60) as response:
        final = response.url
        if not (urlparse(final).hostname or "").endswith(".go.id"):
            raise ValueError("Redirect outside official government domain")
        data = response.read(65 * 1024 * 1024)
        if len(data) >= 65 * 1024 * 1024:
            raise ValueError("Document exceeds download size limit")
        return data, final

def collect(spec):
    ident, title, note = spec
    page_url = "https://peraturan.go.id/id/" + ident
    item = {"id": ident, "title": title, "landing_url": page_url, "checked_at": datetime.now(timezone.utc).isoformat(), "legal_note": note, "verification": "Official source provenance only; not a consolidated legal opinion or complete current-law verification."}
    try:
        raw_html, _ = fetch(page_url)
        page = raw_html.decode("utf-8", errors="replace")
        (ROOT / "metadata" / (ident + ".html")).write_text(page, encoding="utf-8")
        links = list(dict.fromkeys(urljoin(page_url, html.unescape(x)) for x in re.findall(r'href=[\"\']([^\"\']+)', page) if ".pdf" in x.lower()))
        links = [x for x in links if (urlparse(x).hostname or "").endswith(".go.id")]
        if not links:
            raise ValueError("No official PDF link found")
        item["pdf_links_on_page"] = links
        pdf_url = links[0]
        pdf, final = fetch(pdf_url)
        if not pdf.startswith(b"%PDF"):
            raise ValueError("Response is not PDF")
        raw_path = ROOT / "raw" / (ident + ".pdf")
        raw_path.write_bytes(pdf)
        item.update(pdf_url=final, sha256=hashlib.sha256(pdf).hexdigest(), bytes=len(pdf))
        reader = PdfReader(io.BytesIO(pdf))
        records = []
        empty = []
        for number, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            if len(re.sub(r"\s", "", text)) < 30:
                empty.append(number)
                continue
            records.append({"source": ident.upper().replace("-", " ") + " - " + title, "page": number, "text": text, "url": final, "landing_url": page_url, "kind": "Peraturan resmi; naskah asli, bukan konsolidasi. " + note})
        item.update(pages=len(reader.pages), readable_pages=len(records), unreadable_pages=empty)
        item["status"] = "ready" if records and not empty else "partial_needs_review" if records else "needs_ocr"
        # Partial extraction stays quarantined: do not misrepresent missing pages.
        if item["status"] == "ready":
            with (ROOT / "processed" / (ident + ".jsonl")).open("w", encoding="utf-8") as stream:
                for record in records:
                    stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception as exc:
        item["status"] = "failed"
        item["error"] = str(exc)[:250]
    print(ident, item["status"], flush=True)
    return item

def main():
    for folder in ["raw", "processed", "metadata"]:
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        items = list(pool.map(collect, SPECS))
    supplement = ROOT / "supplement_manifest.json"
    if supplement.exists():
        items.extend(json.loads(supplement.read_text(encoding="utf-8")))
    (ROOT / "manifest.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    print("RESULT", {status:sum(x["status"]==status for x in items) for status in {x["status"] for x in items}})

if __name__ == "__main__":
    main()
