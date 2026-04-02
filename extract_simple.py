#!/usr/bin/env python3
"""只提取涵洞和路基数据 - 最简化版"""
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

# 只处理涵洞和路基
TARGET_DIRS = ['第3分册-第5子分册-第1小册（涵洞竣工图）', '第3分册-第3子分册（纵段面竣工图）']

all_rows = []
smry = []

for dir_name in TARGET_DIRS:
    dir_path = BASE / dir_name
    if not dir_path.exists(): continue
    
    pdfs = list(dir_path.glob("*.pdf"))
    print(f"Dir: {dir_name} - {len(pdfs)} PDFs")
    
    for pf in pdfs:
        r = {'name': pf.name, 'pages': 0, 'rows': 0}
        try:
            with pdfplumber.open(pf) as pdf:
                r['pages'] = len(pdf)
                for page in pdf.pages:
                    for tbl in (page.extract_tables() or []):
                        if len(tbl) > 2:
                            for row in tbl[2:]:
                                if not row: continue
                                txt = ' '.join(str(c or '') for c in row)
                                if any(w in txt for w in [u'\u5c0f\u8ba1', u'\u5408\u8ba1', u'\u7f16\u5236']): continue
                                ps = get_pile(txt)
                                ns = get_nums(txt)
                                if ps or ns:
                                    r['rows'] += 1
                                    row_data = {'file': pf.name, 'pile': ps[0] if ps else ''}
                                    for u, v in ns: row_data[u] = v
                                    row_data['raw'] = txt[:80]
                                    all_rows.append(row_data)
                r['ok'] = True
        except Exception as e:
            r['ok'] = False
            r['err'] = str(e)[:30]
        smry.append(r)
        if r['rows'] > 0: print(f"  OK {pf.name[:40]}: {r['rows']} rows")

print(f"\nTotal rows: {len(all_rows)}")

if all_rows:
    with pd.ExcelWriter(OUT, engine='openpyxl') as w:
        pd.DataFrame(smry).to_excel(w, 'Summary', index=False)
        pd.DataFrame(all_rows).to_excel(w, 'Data', index=False)
    print(f"Saved: {OUT}")
else:
    print("No data!")

print("Done")
