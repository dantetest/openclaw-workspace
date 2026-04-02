import pdfplumber, pandas as pd, re
from pathlib import Path

BASE = Path(r"D:\workspace\竣工图\竣工图")
OUT = BASE / "玉米AI工程量清单.xlsx"

def get_pile(txt):
    ms = re.findall(r'K(\d+)\+(\d+(?:\.\d+)?)', str(txt))
    return [f"K{m[0]}+{m[1]}" for m in ms]

def get_nums(txt):
    ns = []
    for m in re.findall(r'(\d+\.?\d*)\s*m\xc2\xb3', txt): ns.append(('m3', float(m)))
    for m in re.findall(r'(\d+\.?\d*)\s*m\xc2\xb2', txt): ns.append(('m2', float(m)))
    for m in re.findall(r'(\d+\.?\d*)\s*m(?!\xc2)', txt): ns.append(('m', float(m)))
    for m in re.findall(r'(\d+\.?\d*)\s*kg', txt): ns.append(('kg', float(m)))
    return ns

# Target specific PDFs
targets = [
    r"第3分册-第5子分册-第1小册（涵洞竣工图）\明涵工程数量表.pdf",
    r"第3分册-第5子分册-第1小册（涵洞竣工图）\暗涵工程数量表.pdf",
    r"第3分册-第3子分册（纵段面竣工图）\每公里路基土石方工程数量表.pdf",
    r"第3分册-第4子分册（路基，路面竣工图）\挡土墙工程数量表.pdf",
]

all_rows = []

for fname in targets:
    pf = BASE / fname
    print(f"Processing: {pf.name}")
    
    with pdfplumber.open(pf) as pdf:
        for page in pdf.pages:
            for tbl in (page.extract_tables() or []):
                if len(tbl) > 3:
                    for row in tbl[3:]:
                        if not row: continue
                        txt = ' '.join(str(c) if c else '' for c in row)
                        if any(w in txt for w in [u'\u5c0f\u8ba1', u'\u5408\u8ba1']): continue
                        piles = get_pile(txt)
                        if not piles: continue
                        nums = get_nums(txt)
                        row_data = {'file': pf.name, 'pile': piles[0]}
                        for u, v in nums: row_data[u] = v
                        all_rows.append(row_data)
                        print(f"  Found: {piles[0]}")

print(f"\nTotal: {len(all_rows)} rows")

if all_rows:
    with pd.ExcelWriter(OUT, engine='openpyxl') as w:
        pd.DataFrame(all_rows).to_excel(w, sheet_name='Data', index=False)
    print(f"Saved: {OUT}")
