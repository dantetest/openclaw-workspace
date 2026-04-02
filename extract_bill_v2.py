#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
竣工图PDF工程量清单提取 - 修复版
更宽松的正则匹配
"""

import fitz
import os
import re
import pandas as pd

PDF_LIST_FILE = r'C:\Users\dante\.openclaw\workspace\pdf_list.txt'
OUTPUT_FILE = r'D:\workspace\竣工图\竣工图\玉米竣工工程量清单汇总.xlsx'

# 西藏2024建材参考价格
TIBET_PRICES = {
    '土方': 15, '开挖': 15, '填方': 12,
    '砂砾': 85, '换填': 95,
    '碎石': 120,
    'C15': 480, 'C20': 520, 'C25': 580, 'C30': 640,
    'M7.5': 180, 'M10': 210,
    'AC-13': 1200, 'AC-16': 1250,
}

def get_unit_price(text):
    for k, v in TIBET_PRICES.items():
        if k in text:
            return v
    return None

def classify(text):
    text = text.lower()
    if any(k in text for k in ['路面', '沥青', '面层', '基层']): return '路面'
    if any(k in text for k in ['防护', '护坡', '挡墙', '护面', '护栏']): return '防护'
    if any(k in text for k in ['排水', '边沟']): return '排水'
    if any(k in text for k in ['涵洞', '盖板', '圆管']): return '涵洞'
    if any(k in text for k in ['桥梁', '中桥', '小桥', '桥面']): return '桥梁'
    if any(k in text for k in ['路基', '土方', '开挖', '填方']): return '路基'
    return '其他'

def process_pdf(pdf_path):
    pdf_name = os.path.basename(pdf_path).replace('.pdf', '')
    results = []
    
    try:
        doc = fitz.open(pdf_path)
        for page in doc:
            text = page.get_text()
            lines = text.split('\n')
            
            i = 0
            while i < len(lines):
                line = lines[i].strip()
                
                # 匹配K桩号行
                if re.search(r'K\d+\+\d+', line):
                    # 找到桩号行，提取数据
                    # 格式: K1158+610  ～ K1158+755 或类似
                    match = re.search(r'K\d+\+\d+[^\d]*([\d.]+)', line)
                    if match:
                        qty = float(match.group(1))
                    else:
                        qty = None
                    
                    # 尝试获取后续行的工程名称和数量
                    item_name = ''
                    qty2 = None
                    qty3 = None
                    
                    for j in range(1, 5):
                        if i+j < len(lines):
                            next_line = lines[i+j].strip()
                            if next_line and not re.match(r'^[\d.]+$', next_line) and len(next_line) > 1:
                                item_name = next_line
                                break
                            elif re.match(r'^[\d.]+$', next_line):
                                if qty2 is None:
                                    qty2 = float(next_line)
                                elif qty3 is None:
                                    qty3 = float(next_line)
                    
                    cat = classify(pdf_name + item_name)
                    price = get_unit_price(item_name)
                    
                    results.append({
                        '序号': len(results) + 1,
                        '来源文件': pdf_name[:30],
                        '类别': cat,
                        '桩号': re.search(r'K\d+\+\d+[^\d]*[\d.]+', line).group() if re.search(r'K\d+\+\d+', line) else '',
                        '工程名称': item_name,
                        '工程量1': qty,
                        '工程量2': qty2,
                        '工程量3': qty3,
                        '参考单价': price,
                        '参考合价': round(price * qty, 2) if price and qty else None,
                    })
                
                # 也匹配纯数字行（可能是工程量）
                elif re.match(r'^[\d.]+$', line) and float(line) > 100:
                    # 大数字可能是数量
                    pass  # 已在上面处理
                
                i += 1
        
        doc.close()
    except Exception as e:
        print(f'Error {pdf_name}: {e}')
    
    return results

def main():
    with open(PDF_LIST_FILE, 'r', encoding='utf-8') as f:
        pdfs = [l.strip() for l in f if l.strip()]
    
    print(f'Total PDFs: {len(pdfs)}')
    
    all_data = []
    for i, p in enumerate(pdfs):
        name = os.path.basename(p)[:30]
        try:
            results = process_pdf(p)
            all_data.extend(results)
            print(f'[{i+1}/{len(pdfs)}] {name}: {len(results)} rows')
        except Exception as e:
            print(f'[{i+1}/{len(pdfs)}] {name}: Error')
    
    print(f'\nTotal: {len(all_data)} rows')
    
    if all_data:
        df = pd.DataFrame(all_data)
        
        with pd.ExcelWriter(OUTPUT_FILE, engine='xlsxwriter') as writer:
            df.to_excel(writer, sheet_name='全部数据', index=False)
            
            for cat in ['路基', '路面', '防护', '排水', '涵洞', '桥梁', '其他']:
                cat_df = df[df['类别'] == cat]
                if len(cat_df) > 0:
                    cat_df.to_excel(writer, sheet_name=cat, index=False)
        
        print(f'Saved: {OUTPUT_FILE}')
        
        print('\n分类统计:')
        for cat, cnt in df.groupby('类别').size().items():
            print(f'  {cat}: {cnt}')

if __name__ == '__main__':
    main()
