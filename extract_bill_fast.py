#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
竣工图PDF工程量清单提取 - 快速版
使用fitz(MuPDF)提取文本，速度更快
"""

import fitz  # PyMuPDF
import os
import re
import pandas as pd
from collections import defaultdict

# 配置
PDF_LIST_FILE = r'C:\Users\dante\.openclaw\workspace\pdf_list.txt'
OUTPUT_FILE = r'D:\workspace\竣工图\竣工图\玉米竣工工程量清单汇总.xlsx'

# 西藏2024建材参考价格
TIBET_2024_PRICES = {
    '土方开挖': 15, '土方填筑': 12, '土方': 13,
    '砂砾': 85, '换填砂砾': 95,
    '碎石': 120, '碎石垫层': 110,
    '混凝土': {'C15': 480, 'C20': 520, 'C25': 580, 'C30': 640},
    '钢筋': {'HRB400': 5950, 'HPB300': 5800},
    'M7.5': 180, 'M10': 210,
    'AC-13': 1200, 'AC-16': 1250, 'AC-20': 1300,
}

def get_unit_price(text):
    """从文本中匹配参考单价"""
    for key, val in TIBET_2024_PRICES.items():
        if key in text:
            if isinstance(val, dict):
                return list(val.values())[0]
            return val
    return None

def classify(text):
    """分类项目"""
    text = text.lower()
    if any(k in text for k in ['路面', '沥青', '面层', '基层']):
        return '路面'
    elif any(k in text for k in ['防护', '护坡', '挡墙', '护面', '护栏']):
        return '防护'
    elif any(k in text for k in ['排水', '边沟']):
        return '排水'
    elif any(k in text for k in ['涵洞', '盖板', '圆管']):
        return '涵洞'
    elif any(k in text for k in ['桥梁', '中桥', '小桥', '桥面']):
        return '桥梁'
    elif any(k in text for k in ['路基', '土方', '开挖', '填方']):
        return '路基'
    return '其他'

def process_pdf_fast(pdf_path):
    """快速提取PDF文本中的工程量数据"""
    pdf_name = os.path.basename(pdf_path).replace('.pdf', '')
    results = []
    
    try:
        doc = fitz.open(pdf_path)
        for page in doc:
            text = page.get_text()
            lines = text.split('\n')
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # 过滤包含数字和工程信息的行
                # 典型行: K1158+610 ~ K1158+750, 低填路基, 205, 8.3, 850.75
                if re.search(r'K\d+\+\d+', line):  # 包含桩号
                    parts = re.split(r'[\s,，、]+', line)
                    nums = [p for p in parts if re.match(r'^[\d.]+$', p)]
                    
                    if len(nums) >= 2:
                        cat = classify(pdf_name + line)
                        price = get_unit_price(line)
                        results.append({
                            '序号': len(results) + 1,
                            '来源文件': pdf_name[:30],
                            '类别': cat,
                            '工程名称/桩号': line[:80],
                            '数量1': float(nums[0]) if nums else None,
                            '数量2': float(nums[1]) if len(nums) > 1 else None,
                            '数量3': float(nums[2]) if len(nums) > 2 else None,
                            '参考单价': price,
                            '参考合价': round(price * float(nums[0]), 2) if price and nums else None,
                        })
                # 也匹配带编号的清单项如: 202-1, 301-2
                elif re.search(r'^\d{3}-\d', line):
                    parts = re.split(r'[\s]+', line)
                    if len(parts) >= 3:
                        cat = classify(pdf_name + line)
                        nums = [p for p in parts if re.match(r'^[\d.]+$', p)]
                        price = get_unit_price(line)
                        if nums:
                            results.append({
                                '序号': len(results) + 1,
                                '来源文件': pdf_name[:30],
                                '类别': cat,
                                '工程名称/桩号': ' '.join(parts[:4])[:80],
                                '数量1': float(nums[0]) if nums else None,
                                '数量2': float(nums[1]) if len(nums) > 1 else None,
                                '数量3': float(nums[2]) if len(nums) > 2 else None,
                                '参考单价': price,
                                '参考合价': round(price * float(nums[0]), 2) if price and nums else None,
                            })
        doc.close()
    except Exception as e:
        print(f'Error {pdf_name}: {e}', flush=True)
    
    return results

def main():
    # 读取PDF列表
    with open(PDF_LIST_FILE, 'r', encoding='utf-8') as f:
        pdfs = [l.strip() for l in f if l.strip()]
    
    total = len(pdfs)
    print(f'Total PDFs: {total}', flush=True)
    
    all_data = []
    for i, p in enumerate(pdfs):
        name = os.path.basename(p)[:30]
        try:
            results = process_pdf_fast(p)
            all_data.extend(results)
            print(f'[{i+1}/{total}] {name}: {len(results)} rows', flush=True)
        except Exception as e:
            print(f'[{i+1}/{total}] {name}: Error - {e}', flush=True)
    
    print(f'\nTotal: {len(all_data)} rows', flush=True)
    
    if all_data:
        df = pd.DataFrame(all_data)
        
        # 保存到Excel多Sheet
        with pd.ExcelWriter(OUTPUT_FILE, engine='xlsxwriter') as writer:
            df.to_excel(writer, sheet_name='全部数据', index=False)
            
            for cat in ['路基', '路面', '防护', '排水', '涵洞', '桥梁', '其他']:
                cat_df = df[df['类别'] == cat]
                if len(cat_df) > 0:
                    cat_df.to_excel(writer, sheet_name=cat, index=False)
        
        print(f'Saved: {OUTPUT_FILE}', flush=True)
        
        # 统计
        print('\n分类统计:')
        for cat, cnt in df.groupby('类别').size().items():
            print(f'  {cat}: {cnt}')
    else:
        print('No data!')

if __name__ == '__main__':
    main()
