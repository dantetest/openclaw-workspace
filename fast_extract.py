#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""快速批量提取PDF工程量"""
import fitz
import os
import re
import pandas as pd
from collections import defaultdict

PDF_DIR = r'D:\workspace\竣工图\竣工图'
OUTPUT_FILE = r'D:\workspace\竣工图\竣工图\玉米竣工工程量清单汇总.xlsx'

PRICES = {
    '宕渣': 65, '塘渣': 55, '级配碎石': 85, '石灰土': 45, '水泥土': 55,
    '换填': 35, '土工格栅': 12, '低填': 35, '浅挖': 25, '路基': 28,
    'AC-13': 1200, 'AC-16': 1250, 'AC-20': 1300, '沥青': 1200,
    '基层': 85, '底基层': 65, '垫层': 55, '混凝土': 580,
    '浆砌片石': 180, '片石': 150, 'M10': 210, 'M7.5': 180,
    '护坡': 180, '挡墙': 220, '护面': 180, 'SNS': 280,
    '排水': 75, '边沟': 75, '检查井': 580, '集水井': 420,
    '涵洞': 520, '盖板': 680, '圆管': 520,
    '钢筋': 5950, 'C20': 520, 'C25': 580, 'C30': 640,
    '碎石': 95, '砂': 65, '砾石': 55,
}

def classify(text):
    t = text.lower()
    if any(k in t for k in ['路面','沥青','面层','基层']): return '路面'
    if any(k in t for k in ['防护','护坡','挡墙','护面']): return '防护'
    if any(k in t for k in ['排水','边沟']): return '排水'
    if any(k in t for k in ['涵洞','盖板','圆管']): return '涵洞'
    if any(k in t for k in ['桥梁','桥面']): return '桥梁'
    if any(k in t for k in ['路基','土方','开挖','填方']): return '路基'
    return '其他'

def get_price(text):
    for k, v in PRICES.items():
        if k in text: return v
    return None

def process_pdf(path):
    name = os.path.basename(path)
    results = []
    try:
        doc = fitz.open(path)
        for page in doc:
            text = page.get_text()
            lines = text.split('\n')
            for i, line in enumerate(lines):
                if 'K' in line and '+' in line:
                    nums = re.findall(r'[\d.]+', line)
                    qty = max([float(n) for n in nums if float(n) > 100], default=None)
                    if qty:
                        item = ''
                        for j in range(i+1, min(i+6, len(lines))):
                            if re.search(r'[\u4e00-\u9fff]', lines[j]) and len(lines[j]) > 2:
                                item = lines[j].strip()[:40]
                                break
                        if item:
                            cat = classify(name + item)
                            price = get_price(item)
                            results.append({'source': name, 'cat': cat, 'item': item, 'qty': qty, 'price': price})
        doc.close()
    except: pass
    return results

def main():
    pdfs = [os.path.join(r, f) for r, _, fs in os.walk(PDF_DIR) for f in fs if f.lower().endswith('.pdf')]
    print(f'Total: {len(pdfs)} PDFs')
    
    all_data = []
    for i, p in enumerate(pdfs):
        try:
            results = process_pdf(p)
            all_data.extend(results)
            if (i+1) % 10 == 0:
                print(f'{i+1}/{len(pdfs)}: {len(all_data)} items')
        except: pass
    
    print(f'Total: {len(all_data)} items')
    
    # Aggregate
    agg = defaultdict(lambda: {'qty': 0, 'price': None, 'sources': set()})
    for d in all_data:
        key = (d['cat'], d['item'])
        agg[key]['qty'] += d['qty']
        if d['price']: agg[key]['price'] = d['price']
        agg[key]['sources'].add(d['source'])
    
    # Create rows
    rows = []
    cat_counters = {}
    prefix_map = {'路基':'301','路面':'201','防护':'501','排水':'401','涵洞':'601','桥梁':'701','其他':'901'}
    for i, ((cat, item), data) in enumerate(agg.items(), 1):
        prefix = prefix_map.get(cat, '901')
        cat_counters[cat] = cat_counters.get(cat, 0) + 1
        bill_no = f'{prefix}-{cat_counters[cat]:02d}'
        qty = round(data['qty'], 2)
        price = data['price']
        total = round(qty * price, 2) if qty and price else ''
        rows.append({
            '序号': i, '类别': cat, '清单编号': bill_no, '工程名称': item,
            '单位': 'm³', '同口径数量': qty, '单价(元)': price or '',
            '同口径单价(元)': price or '', '报价合计': total, '综合单价': price or '',
            '合计': total, '来源PDF': '; '.join(list(data['sources'])[:2]), '备注': ''
        })
    
    df = pd.DataFrame(rows)
    
    with pd.ExcelWriter(OUTPUT_FILE, engine='xlsxwriter') as w:
        df.to_excel(w, sheet_name='竣工工程量清单', index=False)
        for cat in ['路基','路面','防护','排水','涵洞','桥梁','其他']:
            sub = df[df['类别']==cat]
            if len(sub): sub.to_excel(w, sheet_name=cat, index=False)
    
    print(f'Saved: {OUTPUT_FILE}')
    print('\nSummary:')
    for cat, cnt in df.groupby('类别').size().items():
        print(f'  {cat}: {cnt}')

if __name__ == '__main__':
    main()
