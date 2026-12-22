"""Merge acquisition/quality records; build the active inventory reproducibly."""
import json
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent/"corpus"
ACTIVE={"ready","ready_ocr"}

def main():
 rows={}
 for filename in ["manifest.json","supplement_manifest.json","completion_manifest.json","alternative_manifest.json","oss_manifest.json","ocr_manifest.json"]:
  path=ROOT/filename
  if path.exists():
   for row in json.loads(path.read_text(encoding="utf-8")):
    prior=rows.get(row["id"],{})
    if prior.get("status") in ACTIVE and row.get("status") not in ACTIVE:continue
    rows[row["id"]]=row
 for row in rows.values():
  url=row.get("pdf_url","")
  if "pjl.pdf" in url:
   row["document_part"]="penjelasan"
   if "Penjelasan" not in row["title"]:row["title"] += " - Penjelasan"
  elif "bt.pdf" in url:
   row["document_part"]="batang tubuh (lampiran mengikuti PDF)"
  else:row.setdefault("document_part","lihat struktur PDF asli")
  if row["id"]=="uu-no-28-tahun-2014-tambahan-2":
   row["title"]="UU 28/2014 - Hak Cipta - Batang Tubuh"
  if row["status"] in ACTIVE:
   path=ROOT/"processed"/(row["id"]+".jsonl")
   if not path.exists():raise ValueError("Missing index: "+row["id"])
   records=[json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
   for record in records:
    # Identify actual instrument even when the short subject omits its number.
    record["source"]=row["id"].upper()+" | "+row["title"]
    record["document_id"]=row["id"]
    record["document_part"]=row["document_part"]
    record["checked_at"]=row.get("checked_at",str(date.today()))
    if row["document_part"]=="penjelasan" and "Bagian penjelasan" not in record["kind"]:
     record["kind"] += " Bagian penjelasan; baca bersama batang tubuh peraturan."
   path.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in records),encoding="utf-8")
   row["indexed_pages"]=len(records)
   row["indexed"]=True
  else:row["indexed"]=False
 items=sorted(rows.values(),key=lambda x:x["id"])
 (ROOT/"manifest.json").write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding="utf-8")
 active=[x for x in items if x["indexed"]]
 summary=dict(updated_at=str(date.today()),active_documents=len(active),pdf_pages=sum(x["pages"] for x in active),indexed_pages=sum(x["indexed_pages"] for x in active),ocr_documents=sum(x["status"]=="ready_ocr" for x in active),blocked=[x["id"] for x in items if not x["indexed"]])
 (ROOT/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
 lines=["KORPUS LEGALIA - "+str(date.today()),json.dumps(summary,ensure_ascii=False),"", "ready = ekstraksi teks tersedia. ready_ocr = mencakup OCR; bukan pengesahan kebenaran hukum.","Nomor halaman adalah urutan halaman PDF, bukan selalu nomor cetak peraturan.","Halaman kosong/dekoratif yang dikecualikan dicatat setelah inspeksi visual. Sampel OCR diperiksa, bukan koreksi manual seluruh halaman.","", "CAKUPAN:","- Naskah dasar dan perubahan hukum nasional; KUHPerdata, kontrak, badan usaha, UMKM, konsumen, HKI, ketenagakerjaan, bantuan hukum, data pribadi, halal.","- PERMA gugatan sederhana dan mediasi; Putusan MK 168/PUU-XXI/2023.","- Seluruh berkas Lampiran I dan II PP 28/2025 yang ditautkan katalog BPK saat pengumpulan, serta Lampiran III dan IV. Kelengkapan setiap tabel belum diaudit ahli.","- PerBPOM 4/2024, panduan AHU/OSS, dan modul DJKI edisi 2020 (salinan UPN Veteran Jakarta).", "", "BATASAN:","- BPHN: unduhan daftar PBH 2025-2027 ditolak HTTP 403. Direktori belum diindeks; gunakan https://bphn.go.id/layanan/bantuan-hukum/obh untuk verifikasi langsung. Jangan mengarang kontak.","- Peraturan daerah memerlukan wilayah dan kegiatan usaha tertentu; belum ada yurisdiksi pilihan pengguna.","- Template kontrak/somasi bukan peraturan. Belum ada template yang dikurasi praktisi; keluaran drafting tetap draf untuk ditinjau.","- Naskah tidak dikonsolidasikan. Perubahan, putusan, tanggal berlaku, tabel dan biaya/prosedur portal perlu diverifikasi untuk setiap kasus.","- OCR dapat salah membaca angka, nama, pasal, dan tabel. Rujuk PDF asli sebelum mengutip.","", "PEMUTAKHIRAN:","pip install -r requirements-corpus.txt", "python scripts/complete_corpus.py", "python scripts/ocr_corpus.py", "python scripts/finalize_corpus.py", "python scripts/verify_corpus.py", "", "INVENTARIS:"]
 for row in items:
  lines.extend([row["id"]+" | "+row["title"]+" | "+row["status"],"Sumber: "+row.get("landing_url",row.get("pdf_url","lihat attempts")),"PDF: "+row.get("pdf_url","belum terunduh"),"Catatan: "+row["legal_note"],"Halaman PDF/indeks: "+str(row.get("pages",0))+"/"+str(row.get("indexed_pages",0)),""])
 (ROOT/"INVENTARIS.txt").write_text("\n".join(lines),encoding="utf-8")
 print(json.dumps(summary))
if __name__=="__main__":main()
