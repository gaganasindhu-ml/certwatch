import sys
import pymupdf

doc = pymupdf.open(sys.argv[1])
for i, page in enumerate(doc):
    print(f"===== PAGE {i+1} =====")
    print(page.get_text())
