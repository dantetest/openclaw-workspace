#!/usr/bin/env python3
"""
玉米AI工程量清单 - 快速提取版
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import pdfplumber
import pandas as pd
import re
from pathlib import Path

BASE_DIR = Path(r"D:\workspace\竣工图\竣工图")
OUT_FILE = BASE_DIR / "玉米AI工程量清单.xlsx"

def get_category(name):
    name = name.lower()
    cats = {
        '涵洞': ['涵洞', '盖板涵', '钢波纹'],
        '小桥': ['小桥'],
        '中桥': ['中桥', '大桥'],
        '路基': ['路基', '土石方', '每公里'],
        '防护': ['挡土墙', '护坡', '护肩'],
        '排水': ['排水', '边沟'],
    }
    for cat, kws in cats.items():
        if any(k in name for k in kws):
            return cat
    return '其他'

def parse_station(text):
    ms = re.findall(r'K?(\d+)\+(\d+(?:\.\d+)?)', str(text))
    return [f"K{m[0]}+{m[1]}" for m in ms]

def get_numbers(text):
    ns = []
    for m in re.findall(r'(\d+\.?\d*)\s*m³', text): ns.append(('m³', float(m)))
    for m in re.findall(r'(\d+\.?\d*)\s*m²', text): ns.append(('m²', float(m)))
    for m in re.findall(r'(\d+\.?\d*)\s*m(?!\²|\³)', text): ns.append(('m', float(m)))
    for m in re.findall(r'(\d+\.?\d*)\s*kg', text): ns.append(('kg', float(m)))
    return ns

def process_pdf(pdf_path):
    data = {'filename': pdf_path.name, 'category': get_category(pdf_path.name),
            'pages': 0, 'tables': 0, 'rows': 0, 'items': [], 'error': None}
    try:
        with pdfplumber.open(pdf_path) as pdf:
            data['pages'] = len(pdf)
            for page in pdf.pages:
                for tbl in page.extract_tables() or []:
                    if len(tbl) > 2:
                        data['tables'] += 1
                        for row in tbl[2:]:
                            if not row: continue
                            txt = ' '.join(str(c or '') for c in row)
                            if any(x in txt for x in ['小计','合计','编制','复核']): continue
                            stats = parse_station(txt)
                            nums = get_numbers(txt)
                            if stats or nums:
                                data['rows'] += 1
                                item = {'桩号': stats[0] if stats else '', '原始数据': txt[:150]}
                                for u, v in nums:
                                    if f'数值_{u}' not in item: item[f'数值_{u}'] = []
                                    item[f'数值_{u}'].append(v)
                                data['items'].append(item)
    except Exception as e:
        data['error'] = str(e)[:50]
    return data

def main():
    print("扫描PDF...")
    pdfs = list(BASE_DIR.glob("**/*.pdf"))
    print(f"找到 {len(pdfs)} 个PDF")
    
    results = []
    for i, pf in enumerate(pdfs):
        r = process_pdf(pf)
        results.append(r)
        if i % 10 == 0: print(f"处理中: {i+1}/{len(pdfs)}")
        if r['rows'] > 0: print(f"  ✅ {r['filename']}: {r['rows']}行")
    
    # 收集所有数值列
    all_cols = set()
    for r in results:
        for item in r['items']:
            all_cols.update(k for k in item.keys() if k.startswith('数值_'))
    all_cols = sorted(all_cols)
    
    # 构建Excel数据
    all_rows = []
    for r in results:
        for item in r['items']:
            row = {'来源': r['filename'], '类型': r['category'], '桩号': item['桩号']}
            for c in all_cols:
                vals = item.get(c, [])
                row[c] = sum(vals) if vals else 0
            row['摘要'] = item['原始数据']
            all_rows.append(row)
    
    print(f"提取 {len(all_rows)} 行数据")
    
    # 保存
    with pd.ExcelWriter(OUT_FILE, engine='openpyxl') as w:
        # 汇总
        smry = [{'文件': r['filename'], '类型': r['category'], '页': r['pages'], 
                 '表格': r['tables'], '数据行': r['rows'], '状态': 'OK' if not r['error'] else r['error']} 
                for r in results]
        pd.DataFrame(smry).to_excel(w, '文件汇总', index=False)
        
        # 全部数据
        if all_rows:
            pd.DataFrame(all_rows).to_excel(w, '工程量数据', index=False)
        
        # 按类型分
        for cat in ['涵洞','小桥','中桥','路基','防护','排水','其他']:
            cat_items = [it for r in results if r['category'] == cat for it in r['items']]
            if not cat_items: continue
            rows = []
            for it in cat_items:
                row = {'桩号': it['桩号']}
                for c in all_cols:
                    vals = it.get(c, [])
                    row[c] = sum(vals) if vals else 0
                rows.append(row)
            pd.DataFrame(rows).to_excel(w, cat[:10], index=False)
    
    ok = sum(1 for r in results if not r['error'])
    print(f"\n完成！成功{ok}/{len(pdfs)}，输出:{OUT_FILE}")

if __name__ == "__main__":
    main()
