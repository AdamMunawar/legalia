"""Local OCR for unreadable pages; confidence is not legal validation."""
import json,re
from pathlib import Path
import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR
ROOT=Path(__file__).resolve().parent.parent / "corpus"

def main():
 rows={}
 for filename in ["manifest.json","completion_manifest.json","alternative_manifest.json","oss_manifest.json","ocr_manifest.json"]:
  path=ROOT/filename
  if path.exists():
   rows.update({x["id"]:x for x in json.loads(path.read_text(encoding="utf-8"))})
 engine=RapidOCR(intra_op_num_threads=2,inter_op_num_threads=2)
 results=json.loads((ROOT/"ocr_manifest.json").read_text(encoding="utf-8")) if (ROOT/"ocr_manifest.json").exists() else []
 for item in rows.values():
  if item.get("status") not in {"partial_needs_review","needs_ocr","needs_review"}: continue
  doc=pymupdf.open(ROOT/"raw"/(item["id"]+".pdf"))
  records=[]; missing=[]; ocr_pages=[]
  excluded={"uu-no-30-tahun-2000": [9], "djki-modul-merek": [1,2,3,8,115,116,121,122]}.get(item["id"],[])
  for number,page in enumerate(doc,1):
   if number in excluded: continue
   text=page.get_text(sort=True); method="digital"; confidence=None
   if number in item.get("unreadable_pages",[]) or len(re.sub(r"\s","",text))<50:
    pix=page.get_pixmap(matrix=pymupdf.Matrix(2,2),alpha=False)
    image=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width,3)
    result,_=engine(image)
    if result:
     text="\n".join(row[1] for row in result)
     confidence=sum(float(row[2]) for row in result)/len(result)
    method="OCR"; ocr_pages.append(number)
    print(item["id"],number,"OCR",confidence,flush=True)
   if len(re.sub(r"\s","",text))<50:
    missing.append(number);continue
   records.append(dict(source=item["title"],page=number,text=text,url=item["pdf_url"],landing_url=item.get("landing_url",item["pdf_url"]),kind=item["legal_note"]+(" Hasil OCR: periksa angka, tabel, nama, dan kutipan langsung terhadap PDF." if method=="OCR" else ""),extraction=method,ocr_confidence=confidence))
  item.update(excluded_noncontent_pages=excluded,readable_pages=len(records),unreadable_pages=missing,ocr_pages=ocr_pages,status="ready_ocr" if not missing else "needs_review")
  folder="processed" if not missing else "staging"
  (ROOT/folder).mkdir(exist_ok=True)
  (ROOT/folder/(item["id"]+".jsonl")).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in records),encoding="utf-8")
  results=[r for r in results if r["id"]!=item["id"]]
  results.append(item)
  (ROOT/"ocr_manifest.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__":main()
