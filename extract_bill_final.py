#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
竣工图PDF工程量清单提取 - 按标准格式
参考: D:\workspace\竣工图\竣工图\竣工工程量清单汇总.xlsx
"""

import fitz
import os
import re
import pandas as pd

PDF_LIST_FILE = r'C:\Users\dante\.openclaw\workspace\pdf_list.txt'
OUTPUT_FILE = r'D:\workspace\竣工图\竣工图\玉米竣工工程量清单汇总.xlsx'

def classify(text):
    """分类项目"""
    text = text.lower()
    if any(k in text for k in ['路面', '沥青', '面层', '基层']): return '路面'
    if any(k in text for k in ['防护', '护坡', '挡墙', '护面', '护栏']): return '防护'
    if any(k in text for k in ['排水', '边沟']): return '排水'
    if any(k in text for k in ['涵洞', '盖板', '圆管']): return '涵洞'
    if any(k in text for k in ['桥梁', '中桥', '小桥', '桥面']): return '桥梁'
    if any(k in text for k in ['路基', '土方', '开挖', '填方']): return '路基'
    return '其他'

def get_unit(text):
    """识别单位"""
    if 'm³' in text or 'm3' in text.lower() or '立方' in text: return 'm³'
    if 'm²' in text or 'm2' in text.lower() or '平方' in text: return 'm²'
    if 'm' in text and len(text) < 10: return 'm'
    return ''

def extract_quantity_from_line(line):
    """从行中提取数量"""
    # 匹配数字
    nums = re.findall(r'[\d.]+', line)
    for n in nums:
        try:
            val = float(n)
            if val > 0:
                return val
        except:
            pass
    return None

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
                
                # 匹配K桩号行 - 这是工程量数据行
                if re.search(r'K\d+\+\d+', line):
                    # 提取数量（桩号后面的数字）
                    nums = re.findall(r'[\d.]+', line)
                    qty = None
                    for n in nums:
                        try:
                            val = float(n)
                            if val > 100:  # 工程量通常较大
                                qty = val
                                break
                        except:
                            pass
                    
                    if qty is None:
                        continue
                    
                    # 提取桩号范围作为备注
                    stake_match = re.search(r'(K\d+\+\d+[^K\n]*(?:K\d+\+\d+)?)', line)
                    stake = stake_match.group(1).strip()[:30] if stake_match else ''
                    
                    # 查找后续行获取工程名称
                    item_name = ''
                    for j in range(1, 8):
                        if i+j < len(lines):
                            next_line = lines[i+j].strip()
                            # 跳过纯数字行和太短的行
                            if next_line and len(next_line) > 2:
                                # 检查是否是工程名称（包含汉字）
                                if re.search(r'[\u4e00-\u9fff]', next_line):
                                    item_name = next_line[:50]
                                    break
                    
                    # 识别单位
                    unit = get_unit(item_name)
                    
                    if item_name and qty:
                        cat = classify(pdf_name + item_name)
                        results.append({
                            'pdf_name': pdf_name,
                            'category': cat,
                            'item_name': item_name,
                            'unit': unit,
                            'quantity': qty,
                            'stake': stake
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
    
    print(f'\nTotal extracted: {len(all_data)} rows')
    
    if not all_data:
        print('No data!')
        return
    
    # 转换为DataFrame
    df = pd.DataFrame(all_data)
    
    # 按类别汇总，每个类别连续编号
    final_data = []
    
    # 类别编号前缀映射
    cat_prefix = {
        '路基': '301',
        '路面': '201', 
        '防护': '501',
        '排水': '401',
        '涵洞': '601',
        '桥梁': '701',
        '其他': '901'
    }
    
    for cat in ['路基', '路面', '防护', '排水', '涵洞', '桥梁', '其他']:
        cat_df = df[df['category'] == cat]
        
        # 按PDF来源和工程名称聚合
        grouped = cat_df.groupby(['pdf_name', 'item_name', 'unit']).agg({
            'quantity': 'sum',
            'stake': lambda x: '; '.join([s for s in x if s])[:100]
        }).reset_index()
        
        # 连续编号
        prefix = cat_prefix.get(cat, '901')
        for idx, (_, row) in enumerate(grouped.iterrows(), 1):
            final_data.append({
                '序号': len(final_data) + 1,
                '类别': cat,
                '清单编号': f'{prefix}-{idx:02d}',
                '工程名称': row['item_name'],
                '单位': row['unit'],
                '同口径数量': round(row['quantity'], 2),
                '单价(元)': '',
                '同口径单价(元)': '',
                '报价合计': '',
                '综合单价': '',
                '合计': '',
                '来源PDF': row['pdf_name'] + '.pdf',
                '备注': row['stake']
            })
    
    final_df = pd.DataFrame(final_data)
    
    print(f'\nFinal total: {len(final_df)} rows')
    print('\nCategory summary:')
    for cat, cnt in final_df.groupby('类别').size().items():
        print(f'  {cat}: {cnt}')
    
    # 保存到Excel - 保持参考格式
    with pd.ExcelWriter(OUTPUT_FILE, engine='xlsxwriter') as writer:
        # 主表
        final_df.to_excel(writer, sheet_name='竣工工程量清单', index=False)
        
        # 各类别分表
        for cat in ['路基', '路面', '防护', '排水', '涵洞', '桥梁', '其他']:
            cat_df = final_df[final_df['类别'] == cat]
            if len(cat_df) > 0:
                cat_df.to_excel(writer, sheet_name=cat, index=False)
    
    print(f'\nSaved: {OUTPUT_FILE}')

if __name__ == '__main__':
    main()
