#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
竣工图PDF工程量清单提取脚本
分批次处理，每次10-15个PDF
"""

import pdfplumber
import os
import sys
import pandas as pd
import re
from datetime import datetime

# 配置
PDF_LIST_FILE = r'C:\Users\dante\.openclaw\workspace\pdf_list.txt'
OUTPUT_FILE = r'D:\workspace\竣工图\竣工图\玉米竣工工程量清单汇总.xlsx'
BATCH_SIZE = 12  # 每批处理数量

# 西藏2024建材参考价格（部分示例，实际需补充）
TIBET_2024_PRICES = {
    '土方': {'开挖': 15, '填方': 12},
    '砂砾': {'换填': 85, '垫层': 95},
    '碎石': {'隔离层': 120, '基层': 145},
    '混凝土': {'C15': 480, 'C20': 520, 'C25': 580, 'C30': 640, 'C35': 700},
    '钢筋': {'HPB300': 5800, 'HRB400': 5950},
    '浆砌块石': {'M7.5': 180, 'M10': 210},
    '沥青': {'AC-13': 1200, 'AC-16': 1250, 'AC-20': 1300},
}

def get_unit_price(item_name):
    """根据项目名称匹配参考单价"""
    item = item_name.lower()
    for category, prices in TIBET_2024_PRICES.items():
        if category in item:
            # 返回该类别第一个价格作为参考
            return list(prices.values())[0]
    return None

def classify_project(pdf_name, item_name):
    """分类项目：路基、路面、防护、排水、涵洞、桥梁等"""
    name = (pdf_name + item_name).lower()
    if any(k in name for k in ['路面', '沥青', '面层', '基层', '垫层']):
        return '路面'
    elif any(k in name for k in ['防护', '护坡', '挡墙', '护面', '护肩', '护栏']):
        return '防护'
    elif any(k in name for k in ['排水', '边沟', '排水沟', '涵管']):
        return '排水'
    elif any(k in name for k in ['涵洞', '盖板涵', '圆管涵']):
        return '涵洞'
    elif any(k in name for k in ['桥梁', '中桥', '小桥', '大桥']):
        return '桥梁'
    elif any(k in name for k in ['路基', '土方', '开挖', '填方', '低填', '浅挖']):
        return '路基'
    else:
        return '其他'

def extract_from_pdf(pdf_path):
    """从单个PDF提取工程量数据"""
    pdf_name = os.path.basename(pdf_path).replace('.pdf', '')
    results = []
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                tables = page.extract_tables()
                for table in tables:
                    for i, row in enumerate(table):
                        if i < 2:  # 跳过表头
                            continue
                        if not row or not any(str(c).strip() for c in row if c):
                            continue
                        
                        # 清理行数据
                        clean_row = [str(c).strip() if c else '' for c in row]
                        
                        # 提取序号（通常是第一列）
                        seq = clean_row[0] if clean_row else ''
                        
                        # 提取工程名称
                        item_name = clean_row[2] if len(clean_row) > 2 else ''
                        
                        # 提取工程量（数值列）
                        quantities = []
                        for c in clean_row[3:]:
                            # 提取数字
                            nums = re.findall(r'[\d.]+', c)
                            if nums:
                                quantities.append(float(nums[0]))
                            else:
                                quantities.append(None)
                        
                        # 分类
                        category = classify_project(pdf_name, item_name)
                        
                        # 估算单价
                        unit_price = get_unit_price(item_name)
                        
                        # 计算合计
                        total = sum(q for q in quantities if q) * (unit_price or 1)
                        
                        results.append({
                            '序号': seq,
                            '来源文件': pdf_name[:30],
                            '类别': category,
                            '工程名称': item_name,
                            '单位': '',
                            '工程量': quantities[0] if quantities else None,
                            '参考单价(元)': unit_price,
                            '参考合价(元)': round(total, 2) if total else None,
                            '备注': clean_row[-1] if len(clean_row) > 1 else ''
                        })
    except Exception as e:
        print(f'Error processing {pdf_name}: {e}', flush=True)
    
    return results

def process_batch(pdf_paths, batch_num):
    """处理一批PDF"""
    print(f'Processing batch {batch_num} ({len(pdf_paths)} PDFs)...', flush=True)
    all_results = []
    
    for p in pdf_paths:
        name = os.path.basename(p)[:30]
        try:
            results = extract_from_pdf(p)
            all_results.extend(results)
            print(f'  {name}: {len(results)} rows', flush=True)
        except Exception as e:
            print(f'  Error {name}: {e}', flush=True)
    
    print(f'Batch {batch_num}: Total {len(all_results)} rows', flush=True)
    return all_results

def main():
    # 读取PDF列表
    with open(PDF_LIST_FILE, 'r', encoding='utf-8') as f:
        pdfs = [l.strip() for l in f if l.strip()]
    
    total = len(pdfs)
    print(f'Total PDFs to process: {total}', flush=True)
    
    # 分批处理
    all_data = []
    for i in range(0, total, BATCH_SIZE):
        batch = pdfs[i:i+BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1
        results = process_batch(batch, batch_num)
        all_data.extend(results)
        
        # 每批处理完打印进度
        print(f'Progress: {min(i+BATCH_SIZE, total)}/{total} PDFs, {len(all_data)} rows total', flush=True)
    
    print(f'\nTotal extracted: {len(all_data)} rows', flush=True)
    
    if all_data:
        # 创建DataFrame
        df = pd.DataFrame(all_data)
        
        # 按类别分组到不同Sheet
        with pd.ExcelWriter(OUTPUT_FILE, engine='xlsxwriter') as writer:
            # 汇总表
            df.to_excel(writer, sheet_name='汇总', index=False)
            
            # 各类别分表
            for category in ['路基', '路面', '防护', '排水', '涵洞', '桥梁', '其他']:
                cat_df = df[df['类别'] == category]
                if len(cat_df) > 0:
                    cat_df.to_excel(writer, sheet_name=category, index=False)
        
        print(f'Saved to {OUTPUT_FILE}', flush=True)
        
        # 打印统计
        print('\nCategory statistics:')
        for cat, count in df.groupby('类别').size().items():
            print(f'  {cat}: {count} rows')
    else:
        print('No data extracted!', flush=True)

if __name__ == '__main__':
    main()
