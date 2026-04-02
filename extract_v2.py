#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""改进版PDF工程量提取"""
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
    '路基': 28, '挖土': 15, '填土': 12, '填方': 12, '开挖': 15,
    'AC-13': 1200, 'AC-16': 1250, 'AC-20': 1300, 'AC-25': 1350, '沥青': 1200,
    '基层': 85, '底基层': 65, '垫层': 55, '面层': 120, '水泥稳定': 65,
    '浆砌片石': 180, '片石': 150, 'M10': 210, 'M7.5': 180, 'M12.5': 240,
    '护坡': 180, '挡墙': 220, '护面墙': 220, '护面': 180, 'SNS': 280,
    '锚杆': 85, '框架梁': 420, '实体护坡': 180,
    '排水': 75, '边沟': 75, '检查井': 580, '集水井': 420, '沉井': 680,
    '排水管': 65, 'HDPE': 95, 'PVC': 55, '波纹管': 80,
    '涵洞': 520, '盖板涵': 680, '圆管涵': 520, '管涵': 480, '钢波纹管涵': 850,
    '桥梁': 680, '桥面': 180, '中桥': 680, '小桥': 580,
    '钢筋': 5950, 'C15': 480, 'C20': 520, 'C25': 580, 'C30': 640, 'C35': 700,
    '碎石': 95, '砂砾': 85, '砂': 65, '砾石': 55,
}

def classify(text):
    t = text.lower()
    if any(k in t for k in ['路面','沥青','面层','基层','ATB','AC-']): return '路面'
    if any(k in t for k in ['防护','护坡','挡墙','护面墙','护面','SNS','锚杆','框架梁']): return '防护'
    if any(k in t for k in ['排水','边沟','检查井','集水井','排水管','HDPE']): return '排水'
    if any(k in t for k in ['涵洞','盖板涵','圆管涵','管涵']): return '涵洞'
    if any(k in t for k in ['桥梁','桥面','中桥','小桥']): return '桥梁'
    if any(k in t for k in ['路基','低填','浅挖','土方','宕渣','塘渣','换填','土工','夯实']): return '路基'
    return None  # 排除无效分类

def get_price(text):
    for k, v in PRICES.items():
        if k in text: return v
    return None

def is_valid_item(text):
    """检查是否是有效工程名称"""
    if not text: return False
    # 排除页码、监理等无关内容
    skip_words = ['第', '页', '共', '页', '监理', '逐桩', '坐标', '水准', '导线', '设计', '复核', '短链', '长链', '接上页', '里程', '备注']
    for w in skip_words:
        if w in text: return False
    # 必须是中文
    if not re.search(r'[\u4e00-\u9fff]', text): return False
    return True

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
                # 匹配桩号行
                if re.search(r'K\d+\+\d+', line):
                    nums = re.findall(r'[\d.]+', line)
                    # 取桩号后面的数字
                    qty = None
                    for n in nums:
                        try:
                            v = float(n)
                            if v > 100:  # 工程量通常大于100
                                qty = v
                                break
                        except: pass
                    
                    if qty:
                        # 查找后续行中的工程名称
                        item = ''
                        for j in range(1, min(8, len(lines)-i)):
                            next_line = lines[i+j].strip()
                            if next_line and is_valid_item(next_line):
                                item = next_line[:50]
                                break
                        
                        if item:
                            cat = classify(name + item)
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
    
    # Create rows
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
