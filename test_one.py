import pdfplumber
from pathlib import Path

pf = Path(r"D:\workspace\竣工图\竣工图\第3分册-第5子分册-第1小册（涵洞竣工图）\明涵工程数量表.pdf")
print(f"Opening: {pf}")
with pdfplumber.open(pf) as pdf:
    print(f"Pages: {len(pdf.pages)}")
    page = pdf.pages[0]
    print(f"Text length: {len(page.extract_text() or '')}")
    tables = page.extract_tables()
    print(f"Tables: {len(tables)}")
print("Done")
