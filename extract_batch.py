import pdfplumber, pandas as pd, re, json, time
from pathlib import Path

BASE = Path(r"D:\workspace\竣工图\竣工图")
OUT = BASE / "玉米AI工程量清单.xlsx"
STATE = BASE / "extract_state.json"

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

def process_one(pf):
    r = {'name': pf.name, 'cat': get_cat(pf.name), 'pages': 0, 'rows': 0, 'ok': False, 'err': ''}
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
                            r['data'] = r.get('data', [])
                            r['data'].append(row_data)
        r['ok'] = True
    except Exception as e:
        r['err'] = str(e)[:40]
    return r

# Load state
if STATE.exists():
    with open(STATE, 'r', encoding='utf-8') as f:
        state = json.load(f)
    all_results = state.get('results', [])
    start_idx = len(all_results)
    print(f"Resuming from {start_idx}")
else:
    all_results = []
    start_idx = 0

pdfs = list(BASE.glob("**/*.pdf"))
remaining = pdfs[start_idx:]
print(f"Remaining: {len(remaining)} of {len(pdfs)}")

for i, pf in enumerate(remaining):
    r = process_one(pf)
    all_results.append(r)
    
    if (i+1) % 10 == 0:
        print(f"Done {i+1}/{len(remaining)}")
        with open(STATE, 'w', encoding='utf-8') as f:
            json.dump({'results': all_results[-50:]}, f, ensure_ascii=False)
    
    if r['ok'] and r['rows'] > 0:
        print(f"OK {r['name'][:40]}: {r['rows']} rows")

print(f"\nTotal processed: {len(all_results)}")

# Build data
all_rows = []
for r in all_results:
    for item in r.get('data', []):
        all_rows.append(item)

print(f"Total data rows: {len(all_rows)}")

# Save
if all_rows:
    with pd.ExcelWriter(OUT, engine='openpyxl') as w:
        pd.DataFrame([{'file': r['name'], 'cat': r['cat'], 'pages': r['pages'], 'rows': r['rows']} for r in all_results]).to_excel(w, 'Summary', index=False)
        pd.DataFrame(all_rows).to_excel(w, 'AllData', index=False)
        for c in ['涵洞', '小桥', '中桥', '路基', '防护', '排水', '其他']:
            items = [x for x in all_rows if x['cat'] == c]
            if items: pd.DataFrame(items).to_excel(w, c[:10], index=False)
    print(f"Saved: {OUT}")
    STATE.unlink()
else:
    print("No data!")
