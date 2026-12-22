"""Resume-safe official corpus downloads and extraction. OCR runs separately."""
import concurrent.futures, hashlib, json, re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlparse
import pymupdf
ROOT=Path(__file__).resolve().parent.parent / "corpus"

def allowed(url):
 h=urlparse(url).hostname or ""
 return h.endswith(".go.id") or h in {"mkri.id","www.mkri.id","konten.usu.ac.id","lp2m.upnvj.ac.id"}

def extract(item):
 path=ROOT/"raw"/(item["id"]+".pdf")
 doc=pymupdf.open(path)
 records=[]; missing=[]
 for number,page in enumerate(doc,1):
  text=page.get_text(sort=True)
  if len(re.sub(r"\s","",text))<50:
   missing.append(number); continue
  records.append(dict(source=item["title"],page=number,text=text,url=item["pdf_url"],landing_url=item.get("landing_url",item["pdf_url"]),kind=item["legal_note"],extraction="digital"))
 item.update(pages=len(doc),readable_pages=len(records),unreadable_pages=missing,status="ready" if not missing else "needs_ocr")
 destination=ROOT/("processed" if not missing else "staging")/(item["id"]+".jsonl")
 destination.parent.mkdir(exist_ok=True)
 destination.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in records),encoding="utf-8")
 return item

def collect(spec):
 ident,title,urls,note=spec
 item=dict(id=ident,title=title,legal_note=note,checked_at=datetime.now(timezone.utc).isoformat(),attempts=[])
 path=ROOT/"raw"/(ident+".pdf")
 for url in urls:
  try:
   if not allowed(url): raise ValueError("Not an approved official source")
   with urlopen(Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=50) as response:
    if not allowed(response.url): raise ValueError("Nonofficial redirect")
    data=response.read(150*1024*1024)
    if len(data)>=150*1024*1024: raise ValueError("Download exceeds size limit")
    final=response.url
   if not data.startswith(b"%PDF"): raise ValueError("Not PDF")
   path.write_bytes(data)
   item.update(pdf_url=final,landing_url=url,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
   extract(item)
   break
  except Exception as exc:
   item["attempts"].append(dict(url=url,error=str(exc)[:160])); item["status"]="failed"
 print(ident,item["status"],item.get("pages",0),flush=True)
 return item

def main():
 specs=json.loads((ROOT/"completion_sources.json").read_text(encoding="utf-8"))
 previous_path=ROOT/"completion_manifest.json"
 previous={x["id"]:x for x in json.loads(previous_path.read_text())} if previous_path.exists() else {}
 todo=[x for x in specs if previous.get(x[0],{}).get("status") not in {"ready","ready_ocr","needs_ocr"}]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  for item in pool.map(collect,todo):
   previous[item["id"]]=item
   previous_path.write_text(json.dumps(list(previous.values()),ensure_ascii=False,indent=2),encoding="utf-8")
 print("FINISHED",len(previous),flush=True)
if __name__=="__main__":main()
