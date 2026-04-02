#!/usr/bin/env python3
"""玉米AI工程量清单提取 - 文件日志版"""
import pdfplumber, pandas as pd, re, sys
from pathlib import Path
from datetime import datetime

BASE = Path(r"D:\workspace\竣工图\竣工图")
OUT = BASE / "玉米AI工程量清单.xlsx"
LOG = BASE / "extract_log.txt"

def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')

def cat(name):
    n = name.lower()
    if '涵洞' in n or '盖板涵' in n or '钢波纹' in n: return '涵洞'
    if '小桥' in n: return '小桥'
    if '中桥' in n or '大桥' in n: return '中桥'
    if '路基' in n or '土石方' in n: return '路基'
    if '挡土墙' in n or '护坡' in n or '护肩' in n: return '防护'
    if '排水' in n or '边沟' in n: return '排水'
    return '其他'

def piles(text):
    ms = re.findall(r'K?(\d+)\+(\d+(?:\.\d+)?)', str(text))
    return [f"K{m[0]}+{m[1]}" for m in ms]

def nums(text):
    ns = []
    for m in re.findall(r'(\d+\.?\d*)\s*m\xc2\xb3', text): ns.append(('m3', float(m)))
    for m in re.findall(r'(\d+\.?\d*)\s*m\xc2\xb2', text): ns.append(('m2', float(m)))
    for m in re.findall(r'(\d+\.?\d*)\s*m(?!\xc2)', text): ns.append(('m', float(m)))
    for m in re.findall(r'(\d+\.?\d*)\s*kg', text): ns.append(('kg', float(m)))
    return ns

# Clear log
with open(LOG, 'w', encoding='utf-8') as f: f.write('')

log("Starting extraction...")
pdfs = list(BASE.glob("**/*.pdf"))
log(f"Found {len(pdfs)} PDFs")

results = []
for i, pf in enumerate(pdfs):
    r = {'name': pf.name, 'cat': cat(pf.name), 'pages': 0, 'tables': 0, 'rows': 0, 'items': [], 'ok': False, 'err': ''}
    try:
        with pdfplumber.open(pf) as pdf:
            r['pages'] = len(pdf)
            for page in pdf.pages:
                for tbl in (page.extract_tables() or []):
                    if len(tbl) > 2:
                        r['tables'] += 1
                        for row in tbl[2:]:
                            if not row: continue
                            txt = ' '.join(str(c or '') for c in row)
                            if any(x in txt for x in [u'\u5c0f\u8ba1', u'\u5408\u8ba1', u'\u7f16\u5236', u'\u590d\u6838']): continue
                            ps = piles(txt)
                            ns = nums(txt)
                            if ps or ns:
                                r['rows'] += 1
                                item = {'pile': ps[0] if ps else '', 'raw': txt[:100]}
                                for u, v in ns: item[u] = v
                                r['items'].append(item)
        r['ok'] = True
    except Exception as e:
        r['err'] = str(e)[:50]
    
    results.append(r)
    if (i+1) % 10 == 0: log(f"Progress: {i+1}/{len(pdfs)}")
    if r['rows'] > 0: log(f"  OK {r['name']}: {r['rows']} rows")

ok = sum(1 for r in results if r['ok'])
log(f"Success: {ok}/{len(pdfs)}")

# Build data
all_rows = []
for r in results:
    for it in r['items']:
        row = {'source': r['name'], 'type': r['cat'], 'pile': it.get('pile', '')}
        for k, v in it.items():
            if k not in ('pile', 'raw'): row[k] = v
        row['raw'] = it.get('raw', '')
        all_rows.append(row)

log(f"Total rows: {len(all_rows)}")

# Save Excel
if all_rows:
    with pd.ExcelWriter(OUT, engine='openpyxl') as w:
        # Summary
        smry = [{'file': r['name'], 'cat': r['cat'], 'pages': r['pages'], 'tables': r['tables'], 'rows': r['rows'], 'ok': r['ok']} for r in results]
        pd.DataFrame(smry).to_excel(w, 'Summary', index=False)
        
        # All data
        pd.DataFrame(all_rows).to_excel(w, 'Data', index=False)
        
        # By category
        for c in ['涵洞', '小桥', '中桥', '路基', '防护', '排水', '其他']:
            items = [it for r in results if r['cat'] == c for it in r['items']]
            if items:
                rows = [{'pile': it.get('pile', '')} for it in items]
                for i, row in enumerate(rows):
                    for k, v in items[i].items():
                        if k not in ('pile', 'raw'): row[k] = v
                pd.DataFrame(rows).to_excel(w, c[:10], index=False)
    
    log(f"Excel saved: {OUT}")
else:
    log("No data extracted!")

log("Done")
