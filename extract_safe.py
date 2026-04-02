import pdfplumber, pandas as pd, re
from pathlib import Path
import time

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

def get_cat(name):
    n = name.lower()
    if '涵洞' in n or '盖板涵' in n: return '涵洞'
    if '小桥' in n: return '小桥'
    if '中桥' in n or '大桥' in n: return '中桥'
    if '路基' in n or '土石方' in n or '每公里' in n: return '路基'
    if '挡土墙' in n or '护坡' in n: return '防护'
    if '排水' in n or '边沟' in n: return '排水'
    return '其他'

all_rows = []
smry = []
errors = []

pdfs = list(BASE.glob("**/*.pdf"))
print(f"Total PDFs: {len(pdfs)}")

start = time.time()
for i, pf in enumerate(pdfs):
    r = {'name': pf.name, 'cat': get_cat(pf.name), 'pages': 0, 'rows': 0, 'ok': False}
    t0 = time.time()
    try:
        with pdfplumber.open(pf) as pdf:
            r['pages'] = len(pdf)
            for page in pdf.pages:
                for tbl in (page.extract_tables() or []):
                    if len(tbl) > 3:
                        for row in tbl[3:]:
                            if not row: continue
                            txt = ' '.join(str(c) if c else '' for c in row)
                            if any(w in txt for w in [u'\u5c0f\u8ba1', u'\u5408\u8ba1', u'\u7f16\u5236']): continue
                            piles = get_pile(txt)
                            if not piles: continue
                            r['rows'] += 1
                            nums = get_nums(txt)
                            row_data = {'file': pf.name, 'cat': r['cat'], 'pile': piles[0]}
                            for u, v in nums: row_data[u] = v
                            all_rows.append(row_data)
        r['ok'] = True
        t1 = time.time()
        if r['rows'] > 0: print(f"OK {pf.name[:35]}: {r['rows']} rows ({t1-t0:.1f}s)")
    except Exception as e:
        r['err'] = str(e)[:40]
        errors.append((pf.name, str(e)))
    
    smry.append(r)
    if (i+1) % 10 == 0: print(f"Progress: {i+1}/{len(pdfs)} ({time.time()-start:.0f}s)")

elapsed = time.time() - start
ok = sum(1 for r in smry if r['ok'])
print(f"\nSuccess: {ok}/{len(pdfs)} ({elapsed:.0f}s)")
print(f"Total rows: {len(all_rows)}")
print(f"Errors: {len(errors)}")

if errors:
    for name, err in errors[:5]:
        print(f"  ERROR {name}: {err}")

if all_rows:
    with pd.ExcelWriter(OUT, engine='openpyxl') as w:
        pd.DataFrame([{'file': r['name'], 'cat': r['cat'], 'pages': r['pages'], 'rows': r['rows']} for r in smry]).to_excel(w, 'Summary', index=False)
        pd.DataFrame(all_rows).to_excel(w, 'AllData', index=False)
        for c in ['涵洞', '小桥', '中桥', '路基', '防护', '排水', '其他']:
            items = [x for x in all_rows if x['cat'] == c]
            if items: pd.DataFrame(items).to_excel(w, c[:10], index=False)
    print(f"\nSaved: {OUT}")
else:
    print("No data!")
