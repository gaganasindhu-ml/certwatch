import sys
import pymupdf
import glob
import os  

files = sorted(glob.glob("data/**/*.pdf", recursive=True))
if not files:
    sys.exit("No PDFs found under data/ - check the folder layout")
    
# ---------- CENSUS: one row per file ----------
print(f"{'file':42} pages  chars")
for d in files:
    pdf = pymupdf.open(d)
    chars = sum(len(p.get_text()) for p in pdf)
    print(f"{os.path.basename(d):42} {len(pdf):>5}  {chars:>5}")
    pdf.close()

doc = pymupdf.open(files[0])

print("Files:", files[0])
print("Page:", len(doc))

for i in range(len(doc)):
    text = doc[i].get_text()
    print(f"--- PAGE {i+1} | {len(text)} chars ---")
    print(text[:200])
    print()
    
page = doc[0]
print("DEFAULT:", page.get_text()[:400])
print("SORTED:", page.get_text(sort=True)[:400])
for b in page.get_text("blocks")[:4]:
    print("BLOCK:", repr(b[4][:150]))

