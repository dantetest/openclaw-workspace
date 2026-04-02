#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
竣工图PDF工程量清单提取 - 按模板格式
"""

import fitz
import os
import re
import pandas as pd

PDF_LIST_FILE = r'C:\Users\dante\.openclaw\workspace\pdf_list.txt'
OUTPUT_FILE = r'D:\workspace\竣工图\竣工图\玉米竣工工程量清单汇总.xlsx'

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
    """提取单个PDF的工程量"""
    pdf_name = os.path.basename(pdf_path).replace('.pdf', '')
    results = []
    
    try:
        doc = fitz.open(pdf_path)
        for page in doc:
            text = page.get_text()
            lines = text.split('\n')
            
            for i, line in enumerate(lines):
                line = line.strip()
                if not line:
                    continue
                
                # 匹配K桩号行
                if re.search(r'K\d+\+\d+', line):
                    # 提取数量
                    nums = re.findall(r'[\d.]+', line)
                    
                    # 提取桩号范围
                    stake_match = re.search(r'(K\d+\+\d+[^K\n]*(?:K\d+\+\d+)?)', line)
                    stake = stake_match.group(1)[:30] if stake_match else ''
                    
                    # 获取工程名称（后续几行）
                    item_name = ''
                    qty = None
                    unit = ''
                    
                    for j in range(1, 6):
                        if i+j < len(lines):
                            next_line = lines[i+j].strip()
                            if next_line:
                                # 检查是否是数字行（工程量）
                                nums_in_line = re.findall(r'[\d.]+', next_line)
                                if nums_in_line and qty is None:
                                    try:
                                        qty = float(nums_in_line[0])
                                        # 判断单位
                                        if 'm³' in next_line or 'm3' in next_line.lower():
                                            unit = 'm³'
                                        elif 'm²' in next_line or 'm2' in next_line.lower():
                                            unit = 'm²'
                                        elif re.match(r'^[\d.]+$', next_line):
                                            unit = ''
                                    except:
                                        pass
                                elif len(next_line) > 2 and not re.match(r'^[\d.\s]+$', next_line) and not item_name:
                                    item_name = next_line[:50]
                                    if 'M' in next_line and re.search(r'M\d+', next_line):
                                        unit = 'm³'
                                    elif 'C\d+' in next_line:
                                        unit = 'm³'
                
                    if qty and qty > 0:
                        cat = classify(pdf_name + item_name)
                        results.append({
                            '序号': len(results) + 1,
                            '类别': cat,
                            '清单编号': '',
                            '工程名称': item_name,
                            '单位': unit,
                            '同口径数量': qty,
                            '来源PDF': pdf_name[:40],
                            '备注': stake
                        })
        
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
            if results:
                print(f'[{i+1}/{len(pdfs)}] {name}: {len(results)} rows')
        except Exception as e:
            print(f'[{i+1}/{len(pdfs)}] {name}: Error')
    
    print(f'\nTotal: {len(all_data)} rows')
    
    if all_data:
        df = pd.DataFrame(all_data)
        
        # 按模板格式整理列顺序（忽略单价）
        columns = ['序号', '类别', '清单编号', '工程名称', '单位', '同口径数量', 
                   '定额(元)', '同口径单价(元)', '报价合计', '综合单价', '合计',
                   '来源PDF', '备注']
        
        # 确保所有列都存在
        for col in columns:
            if col not in df.columns:
                df[col] = ''
        
        # 按模板格式输出
        with pd.ExcelWriter(OUTPUT_FILE, engine='xlsxwriter') as writer:
            # 全部数据
            df[['序号', '类别', '清单编号', '工程名称', '单位', '同口径数量', 
                '来源PDF', '备注']].to_excel(writer, sheet_name='工程量清单', index=False)
            
            # 各类别分表
            for cat in ['路基', '路面', '防护', '排水', '涵洞', '桥梁', '其他']:
                cat_df = df[df['类别'] == cat]
                if len(cat_df) > 0:
                    cat_df[['序号', '类别', '清单编号', '工程名称', '单位', '同口径数量', 
                            '来源PDF', '备注']].to_excel(writer, sheet_name=cat, index=False)
        
        print(f'\nSaved: {OUTPUT_FILE}')
        
        print('\n分类统计:')
        for cat, cnt in df.groupby('类别').size().items():
            print(f'  {cat}: {cnt}')

if __name__ == '__main__':
    main()
