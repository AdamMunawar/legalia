"""Additional primary legal sources; extraction requires pymupdf."""
import hashlib, json, re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse
import pymupdf
ROOT=Path(__file__).resolve().parent.parent / "corpus"
SPECS=[
("kuhperdata", "Kitab Undang-Undang Hukum Perdata", "https://konten.usu.ac.id/storage/year/2025-09/satker/kTQsW/statis/regulation/Kitab%20Undang-Undang%20Hukum%20Perdata.pdf", "https://jdih.usu.ac.id/id/regulasi/kitab-undang-undang-hukum-perdata", "Salinan JDIH universitas negeri. Tidak semua bagian KUHPerdata tetap berlaku; periksa pasal dan aturan khusus. Utamakan Buku III untuk kontrak."),
("perma-4-2019", "Perubahan tata cara gugatan sederhana", "https://jdih.mahkamahagung.go.id/legal-product/perma-nomor-4-tahun-2019/download/dokumen", "https://jdih.mahkamahagung.go.id/legal-product/perma-nomor-4-tahun-2019/detail", "Perubahan atas PERMA 2/2015; baca bersama naskah dasar."),
("perma-2-2015", "Tata cara gugatan sederhana", "https://jdih.mahkamahagung.go.id/legal-product/perma-nomor-2-tahun-2015/download/dokumen", "https://jdih.mahkamahagung.go.id/legal-product/perma-nomor-2-tahun-2015/detail", "Naskah dasar diubah PERMA 4/2019; jangan gunakan batas nilai gugatan lama."),
("perma-1-2016", "Prosedur mediasi di pengadilan", "https://jdih.mahkamahagung.go.id/legal-product/perma-nomor-1-tahun-2016/download/dokumen", "https://jdih.mahkamahagung.go.id/legal-product/perma-nomor-1-tahun-2016/detail", "Periksa aturan pelengkap mediasi elektronik dan aturan acara terbaru."),
("mk-168-puu-xxi-2023", "Putusan MK 168/PUU-XXI/2023", "https://www.mkri.id/public/content/persidangan/putusan/putusan_mkri_11215_1730375514.pdf", "https://tracking.mkri.id/index.php?id=168%2FPUU-XXI%2F2023&page=web.TrackPerkara", "Bedakan dalil pemohon, keterangan pihak, pertimbangan dan amar; tidak semua isi putusan merupakan norma yang diputuskan."),
]

def main():
    items=[]
    for ident,title,url,landing,note in SPECS:
        item=dict(id=ident,title=title,pdf_url=url,landing_url=landing,legal_note=note,checked_at=datetime.now(timezone.utc).isoformat())
        try:
            with urlopen(Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=60) as response:
                host=urlparse(response.url).hostname or ""
                if not (host.endswith(".go.id") or host=="konten.usu.ac.id"):
                    raise ValueError("Nonofficial redirect")
                data=response.read(65*1024*1024)
            if not data.startswith(b"%PDF"): raise ValueError("Not PDF")
            (ROOT/"raw"/(ident+".pdf")).write_bytes(data)
            doc=pymupdf.open(stream=data,filetype="pdf")
            records=[]; missing=[]
            for i,page in enumerate(doc,1):
                text=page.get_text()
                if len(re.sub(r"\s","",text))<30:
                    missing.append(i); continue
                records.append(dict(source=title,page=i,text=text,url=url,landing_url=landing,kind="Sumber resmi; naskah asli bukan konsolidasi. "+note))
            item.update(pages=len(doc),readable_pages=len(records),unreadable_pages=missing,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),status="ready" if not missing else "partial_needs_review")
            if not missing:
                (ROOT/"processed"/(ident+".jsonl")).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in records),encoding="utf-8")
        except Exception as exc:
            item.update(status="failed",error=str(exc)[:200])
        items.append(item); print(ident,item["status"],flush=True)
    (ROOT/"supplement_manifest.json").write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__": main()
