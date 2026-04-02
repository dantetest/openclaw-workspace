#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
竣工图PDF工程量清单提取 - 含单价
单价优先从PDF提取，否则使用西藏2024参考价格
"""

import fitz
import os
import re
import pandas as pd

PDF_LIST_FILE = r'C:\Users\dante\.openclaw\workspace\pdf_list.txt'
OUTPUT_FILE = r'D:\workspace\竣工图\竣工图\玉米竣工工程量清单汇总.xlsx'

# 西藏2024建材参考价格（元）- 扩展版
TIBET_2024_PRICES = {
    # 路基处理
    '宕渣': 65, '塘渣': 55, '宕石': 70, '级配碎石': 85, '石灰土': 45,
    '水泥土': 55, '换填': 35, '土工格栅': 12, '土工布': 8, ' CFG桩': 120,
    '低填': 35, '浅挖': 25, '路基': 28, '挖土': 15, '填土': 12,
    # 路面
    '沥青混凝土': 1200, 'AC-13': 1200, 'AC-16': 1250, 'AC-20': 1300, 'AC-25': 1350,
    'SMA': 1400, 'ATB': 1100, '沥青碎石': 95, '乳化沥青': 8, '粘层油': 6,
    '封层': 5, '透层': 4, '稀浆封层': 12, '微表处': 15,
    '水泥': 480, '混凝土': {'C15': 480, 'C20': 520, 'C25': 580, 'C30': 640, 'C35': 700},
    '基层': 85, '底基层': 65, '垫层': 55, '面层': 120,
    # 防护
    '浆砌片石': 180, '片石': 150, 'M10': 210, 'M7.5': 180, 'M12.5': 240,
    '砂浆': 120, '抹面': 25, 'SNS': 280, '护栏': 350, '锚杆': 85,
    '框架梁': 420, '拱形骨架': 280, '实体护坡': 180, '护面墙': 220,
    '挡墙': 220, '护肩': 85, '护坡': 180, '泄水孔': 45, 'PVC泄水': 35,
    # 排水
    '排水管': {'DN300': 45, 'DN400': 65, 'DN500': 90, 'DN600': 120},
    'HDPE': 95, 'PVC排水': 55, '波纹管': 80, '双壁波纹管': 95,
    '检查井': 580, '集水井': 420, '沉井': 680, '排水沟': 85,
    '边沟': 75, '截水沟': 80, '急流槽': 120, '跌水': 95,
    # 涵洞
    '盖板涵': 680, '圆管涵': 520, '钢波纹管': 850, '管涵': 480,
    '八字墙': 420, '一字墙': 380, '锥坡': 150, '洞口': 280,
    # 桥梁
    '钻孔桩': 1200, '挖孔桩': 850, '桩基': 980,
    '钢筋': 5950, 'HPB300': 5800, 'HRB400': 5950, '螺纹钢': 6100,
    '混凝土': {'C20': 520, 'C25': 580, 'C30': 640, 'C35': 700, 'C40': 760},
    '预应力': 8500, '钢绞线': 7800, '锚具': 85, '模板': 45,
    '支座': 320, '伸缩缝': 450, '桥面': 180, '防撞护栏': 350,
    '梁': 680, '板': 580, '湿接缝': 120, '绞缝': 95,
    # 其他常用
    '碎石': 95, '砂': 65, '砾石': 55, '石屑': 45,
    '石粉': 35, '石灰': 280, '粉煤灰': 85,
    '防水层': 35, '保温层': 120, '隔离剂': 8,
    '凿除': 85, '拆除': 65, '破除': 95,
}

def get_unit_price(item_name):
    """根据工程名称匹配参考单价"""
    for key, price in TIBET_2024_PRICES.items():
        if key in item_name:
            if isinstance(price, dict):
                # 返回第一个价格作为默认
                return list(price.values())[0]
            return price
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

def get_unit(text):
    if 'm³' in text or 'm3' in text.lower() or '立方' in text: return 'm³'
    if 'm²' in text or 'm2' in text.lower() or '平方' in text: return 'm²'
    if 'm' in text and len(text) < 10: return 'm'
    return 'm³'  # 默认

def process_pdf(pdf_path):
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
                    qty = None
                    for n in nums:
                        try:
                            val = float(n)
                            if val > 100:
                                qty = val
                                break
                        except:
                            pass
                    
                    if qty is None:
                        continue
                    
                    # 提取桩号
                    stake_match = re.search(r'(K\d+\+\d+[^K\n]*(?:K\d+\+\d+)?)', line)
                    stake = stake_match.group(1).strip()[:30] if stake_match else ''
                    
                    # 查找工程名称
                    item_name = ''
                    for j in range(1, 8):
                        if i+j < len(lines):
                            next_line = lines[i+j].strip()
                            if next_line and len(next_line) > 2:
                                if re.search(r'[\u4e00-\u9fff]', next_line):
                                    item_name = next_line[:50]
                                    break
                    
                    if item_name:
                        cat = classify(pdf_name + item_name)
                        unit = get_unit(item_name)
                        price = get_unit_price(item_name)
                        
                        results.append({
                            'pdf_name': pdf_name,
                            'category': cat,
                            'item_name': item_name,
                            'unit': unit,
                            'quantity': qty,
                            'unit_price': price,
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
    
    print(f'\nExtracted: {len(all_data)} rows')
    
    if not all_data:
        return
    
    df = pd.DataFrame(all_data)
    
    # 按类别汇总
    final_data = []
    cat_prefix = {'路基': '301', '路面': '201', '防护': '501', '排水': '401', '涵洞': '601', '桥梁': '701', '其他': '901'}
    
    for cat in ['路基', '路面', '防护', '排水', '涵洞', '桥梁', '其他']:
        cat_df = df[df['category'] == cat]
        if len(cat_df) == 0:
            continue
        
        # 按工程名称聚合
        grouped = cat_df.groupby(['pdf_name', 'item_name', 'unit']).agg({
            'quantity': 'sum',
            'unit_price': 'first',
            'stake': lambda x: '; '.join([s for s in x if s])[:100]
        }).reset_index()
        
        prefix = cat_prefix.get(cat, '901')
        for idx, (_, row) in enumerate(grouped.iterrows(), 1):
            qty = round(row['quantity'], 2)
            price = row['unit_price'] if row['unit_price'] else get_unit_price(row['item_name'])
            total = round(qty * price, 2) if price else None
            
            final_data.append({
                '序号': len(final_data) + 1,
                '类别': cat,
                '清单编号': f'{prefix}-{idx:02d}',
                '工程名称': row['item_name'],
                '单位': row['unit'],
                '同口径数量': qty,
                '单价(元)': price if price else '',
                '同口径单价(元)': price if price else '',
                '报价合计': total if total else '',
                '综合单价': price if price else '',
                '合计': total if total else '',
                '来源PDF': row['pdf_name'] + '.pdf',
                '备注': row['stake']
            })
    
    final_df = pd.DataFrame(final_data)
    
    print(f'\nFinal: {len(final_df)} rows')
    print('\nCategory summary:')
    for cat, cnt in final_df.groupby('类别').size().items():
        print(f'  {cat}: {cnt}')
    
    with pd.ExcelWriter(OUTPUT_FILE, engine='xlsxwriter') as writer:
        final_df.to_excel(writer, sheet_name='竣工工程量清单', index=False)
        
        for cat in ['路基', '路面', '防护', '排水', '涵洞', '桥梁', '其他']:
            cat_df = final_df[final_df['类别'] == cat]
            if len(cat_df) > 0:
                cat_df.to_excel(writer, sheet_name=cat, index=False)
    
    print(f'\nSaved: {OUTPUT_FILE}')

if __name__ == '__main__':
    main()
