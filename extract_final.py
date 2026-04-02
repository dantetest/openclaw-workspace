#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""最终版PDF工程量提取 - 更严格过滤"""
import fitz
import os
import re
import pandas as pd
from collections import defaultdict

PDF_DIR = r'D:\workspace\竣工图\竣工图'
OUTPUT_FILE = r'D:\workspace\竣工图\竣工图\玉米竣工工程量清单汇总.xlsx'

PRICES = {
    '宕渣': 65, '塘渣': 55, '级配碎石': 85, '石灰土': 45, '水泥土': 55,
    '换填砂砾': 95, '换填': 35, '土工格栅': 12, '低填浅挖': 35, '低填': 35, '浅挖': 25,
    '路基': 28, '挖土': 15, '填土': 12, '填方': 12, '开挖': 15, '夯实': 18,
    'AC-13': 1200, 'AC-16': 1250, 'AC-20': 1300, 'AC-25': 1350, '沥青': 1200,
    '基层': 85, '底基层': 65, '垫层': 55, '面层': 120, 'ATB': 1100,
    '浆砌片石': 180, '片石': 150, 'M10': 210, 'M7.5': 180, 'M12.5': 240,
    '护坡': 180, '挡墙': 220, '护面墙': 220, '护面': 180, 'SNS': 280, '柔性防护': 280,
    '锚杆': 85, '框架梁': 420, '实体护坡': 180,
    '排水': 75, '边沟': 75, '检查井': 580, '集水井': 420, '沉井': 680,
    '排水管': 65, 'HDPE': 95, 'PVC': 55, '波纹管': 80,
    '涵洞': 520, '盖板涵': 680, '圆管涵': 520, '管涵': 480, '钢波纹管涵': 850,
    '桥梁': 680, '桥面': 180, '中桥': 680, '小桥': 580, '钻孔桩': 1200,
    '明板涵': 680, '暗板涵': 680,
    '钢筋': 5950, 'C15': 480, 'C20': 520, 'C25': 580, 'C30': 640, 'C35': 700,
    '碎石': 95, '砂砾': 85, '砂': 65, '砾石': 55,
}

def classify(text):
    t = text.lower()
    if any(k in t for k in ['路面','沥青','面层','基层','ATB','AC-']): return '路面'
    if any(k in t for k in ['防护','护坡','挡墙','护面墙','护面','SNS','锚杆','框架梁','柔性防护']): return '防护'
    if any(k in t for k in ['排水','边沟','检查井','集水井']): return '排水'
    if any(k in t for k in ['涵洞','盖板涵','圆管涵','管涵','明板涵','暗板涵']): return '涵洞'
    if any(k in t for k in ['桥梁','桥面','中桥','小桥','钻孔桩']): return '桥梁'
    if any(k in t for k in ['路基','低填','浅挖','土方','宕渣','塘渣','换填','土工']): return '路基'
    return None

def get_price(text):
    for k, v in PRICES.items():
        if k in text: return v
    return None

# 有效工程关键词
VALID_KEYWORDS = ['路基','路面','基层','底基层','垫层','面层','沥青','AC-','ATB',
    '护坡','挡墙','护面','SNS','锚杆','框架','排水','边沟','检查井','集水井',
    '涵洞','盖板','圆管','板涵','桥梁','桥面','钻孔','桩',
    '土方','挖','填','宕渣','塘渣','级配','换填','土工','格栅','夯实',
    '浆砌','片石','M10','M7.5','碎石','砂砾','砂','砾石','C15','C20','C25','C30']

SKIP_PATTERNS = ['第','页','共','监理','设计','复核','审核','逐桩','坐标','水准','导线','说明','概况','措施','段落','处置','水毁']

def is_valid_item(text):
    if not text or len(text) < 3: return False
    # 排除包含跳过词的
    for w in SKIP_PATTERNS:
        if w in text: return False
    # 必须包含有效工程关键词
    for k in VALID_KEYWORDS:
        if k in text: return True
    return False

def process_pdf(path):
    name = os.path.basename(path)
    results = []
    try:
        doc = fitz.open(path)
        for page in doc:
            text = page.get_text()
            lines = text.split('\n')
            for i, line in enumerate(lines):
                line = line.strip()
                if not line: continue
                if re.search(r'K\d+\+\d+', line):
                    nums = re.findall(r'[\d.]+', line)
                    qty = None
                    for n in nums:
                        try:
                            v = float(n)
                            if v > 100:
                                qty = v
                                break
                        except: pass
                    if qty:
                        item = ''
                        for j in range(1, min(10, len(lines)-i)):
                            next_line = lines[i+j].strip()
                            if next_line and is_valid_item(next_line):
                                item = next_line[:50]
                                break
                        if item:
                            cat = classify(item)
                            if cat:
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
    
    rows = []
    cat_counters = {}
    prefix_map = {'路基':'301','路面':'201','防护':'501','排水':'401','涵洞':'601','桥梁':'701','其他':'901'}
    
    for (cat, item), data in sorted(agg.items()):
        if cat not in cat_counters: cat_counters[cat] = 0
        cat_counters[cat] += 1
        bill_no = f'{prefix_map.get(cat,"901")}-{cat_counters[cat]:02d}'
        qty = round(data['qty'], 2)
        price = data['price']
        total = round(qty * price, 2) if qty and price else ''
        rows.append({
            '序号': len(rows)+1, '类别': cat, '清单编号': bill_no, '工程名称': item,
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
    print(f'\nWith price: {df["单价(元)"].notna().sum()}/{len(df)}')

if __name__ == '__main__':
    main()
