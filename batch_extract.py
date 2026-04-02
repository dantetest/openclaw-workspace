#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
竣工图PDF工程量汇总 - 批量处理版
分批次读取PDF，按参考格式输出
"""

import os
import sys
import re
import pandas as pd
from collections import defaultdict

# 添加skills路径
sys.path.insert(0, r'C:\Users\dante\.openclaw\skills\pdf-reader\scripts')
from pdf_reader import extract_pdf, extract_tables

# 配置
PDF_DIR = r'D:\workspace\竣工图\竣工图'
OUTPUT_FILE = r'D:\workspace\竣工图\竣工图\玉米竣工工程量清单汇总.xlsx'
BATCH_SIZE = 10

# 西藏2024建材参考价格
PRICES = {
    '宕渣': 65, '塘渣': 55, '宕石': 70, '级配碎石': 85, '石灰土': 45,
    '水泥土': 55, '换填': 35, '土工格栅': 12, '土工布': 8, 'CFG桩': 120,
    '低填': 35, '浅挖': 25, '路基': 28, '挖土': 15, '填土': 12,
    '沥青混凝土': 1200, 'AC-13': 1200, 'AC-16': 1250, 'AC-20': 1300, 'AC-25': 1350,
    'SMA': 1400, 'ATB': 1100, '沥青碎石': 95, '乳化沥青': 8, '粘层油': 6,
    '封层': 5, '透层': 4, '稀浆封层': 12, '微表处': 15,
    '水泥': 480, '混凝土': 580, '基层': 85, '底基层': 65, '垫层': 55, '面层': 120,
    '浆砌片石': 180, '片石': 150, 'M10': 210, 'M7.5': 180, 'M12.5': 240,
    '砂浆': 120, '抹面': 25, 'SNS': 280, '护栏': 350, '锚杆': 85,
    '框架梁': 420, '拱形骨架': 280, '实体护坡': 180, '护面墙': 220,
    '挡墙': 220, '护肩': 85, '护坡': 180, '泄水孔': 45, 'PVC泄水': 35,
    '排水管': 65, 'HDPE': 95, 'PVC排水': 55, '波纹管': 80, '双壁波纹管': 95,
    '检查井': 580, '集水井': 420, '沉井': 680, '排水沟': 85,
    '边沟': 75, '截水沟': 80, '急流槽': 120, '跌水': 95,
    '盖板涵': 680, '圆管涵': 520, '钢波纹管': 850, '管涵': 480,
    '八字墙': 420, '一字墙': 380, '锥坡': 150, '洞口': 280,
    '钻孔桩': 1200, '挖孔桩': 850, '桩基': 980,
    '钢筋': 5950, 'HPB300': 5800, 'HRB400': 5950, '螺纹钢': 6100,
    'C20': 520, 'C25': 580, 'C30': 640, 'C35': 700, 'C40': 760,
    '预应力': 8500, '钢绞线': 7800, '锚具': 85, '模板': 45,
    '支座': 320, '桥面': 180, '防撞护栏': 350,
    '梁': 680, '板': 580, '湿接缝': 120, '绞缝': 95,
    '碎石': 95, '砂': 65, '砾石': 55, '石屑': 45, '石粉': 35, '石灰': 280, '粉煤灰': 85,
    '防水层': 35, '保温层': 120, '隔离剂': 8, '凿除': 85, '拆除': 65, '破除': 95,
}

def classify(text):
    text = text.lower()
    if any(k in text for k in ['路面', '沥青', '面层', '基层']): return '路面'
    if any(k in text for k in ['防护', '护坡', '挡墙', '护面', '护栏']): return '防护'
    if any(k in text for k in ['排水', '边沟']): return '排水'
    if any(k in text for k in ['涵洞', '盖板', '圆管']): return '涵洞'
    if any(k in text for k in ['桥梁', '中桥', '小桥', '桥面']): return '桥梁'
    if any(k in text for k in ['路基', '土方', '开挖', '填方', '低填', '浅挖']): return '路基'
    return '其他'

def get_unit(text):
    if 'm³' in text or 'm3' in text.lower() or '立方' in text: return 'm³'
    if 'm²' in text or 'm2' in text.lower() or '平方' in text: return 'm²'
    if 'm' in text and len(text) < 10: return 'm'
    return 'm³'

def get_price(text):
    for key, price in PRICES.items():
        if key in text:
            return price
    return None

def extract_from_pdf(pdf_path):
    """从单个PDF提取工程量"""
    pdf_name = os.path.basename(pdf_path)
    results = []
    
    try:
        # 使用pdf_reader提取表格
        data = extract_pdf(pdf_path, mode="tables")
        
        if data.get('error'):
            print(f'  Error: {data["error"]}')
            return results
        
        tables = data.get('tables', [])
        
        for table in tables:
            for row in table:
                if not row:
                    continue
                
                # 清理行数据
                clean_row = [str(x).strip() if x else '' for x in row]
                
                # 查找包含数字的行
                nums = []
                text_parts = []
                for cell in clean_row:
                    cell_nums = re.findall(r'[\d.]+', cell)
                    if cell_nums:
                        nums.extend([float(n) for n in cell_nums if float(n) > 0])
                    if cell.strip():
                        text_parts.append(cell.strip())
                
                if not nums:
                    continue
                
                # 提取桩号
                stake = ''
                for part in text_parts:
                    if re.search(r'K\d+\+\d+', part):
                        stake = re.search(r'K\d+\+\d+[^\n]*', part).group()[:30]
                        break
                
                # 查找工程名称（在数字附近的汉字）
                item_name = ''
                for part in text_parts:
                    if re.search(r'[\u4e00-\u9fff]', part) and len(part) > 1:
                        if not re.match(r'^[\d.\s]+$', part):
                            item_name = part[:50]
                            break
                
                if item_name:
                    cat = classify(pdf_name + item_name)
                    unit = get_unit(item_name)
                    price = get_price(item_name)
                    
                    # 取最大的数字作为工程量
                    qty = max(nums) if nums else None
                    
                    if qty and qty > 10:  # 过滤掉太小的数字
                        results.append({
                            'source': pdf_name,
                            'category': cat,
                            'item': item_name,
                            'unit': unit,
                            'quantity': round(qty, 2),
                            'price': price,
                            'stake': stake
                        })
    
    except Exception as e:
        print(f'  Exception: {e}')
    
    return results

def process_batch(pdfs, batch_num):
    """处理一批PDF"""
    print(f'\n=== Batch {batch_num}: Processing {len(pdfs)} PDFs ===', flush=True)
    all_results = []
    
    for i, pdf_path in enumerate(pdfs):
        name = os.path.basename(pdf_path)[:40]
        try:
            results = extract_from_pdf(pdf_path)
            all_results.extend(results)
            print(f'  [{i+1}/{len(pdfs)}] {name}: {len(results)} items', flush=True)
        except Exception as e:
            print(f'  [{i+1}/{len(pdfs)}] {name}: Error - {e}', flush=True)
    
    return all_results

def aggregate_results(all_data):
    """聚合结果"""
    print('\n=== Aggregating results ===', flush=True)
    
    # 按类别和工程名称聚合
    aggregated = defaultdict(lambda: {'qty': 0, 'price': None, 'sources': set(), 'stakes': []})
    
    for item in all_data:
        key = (item['category'], item['item'], item['unit'])
        aggregated[key]['qty'] += item['quantity']
        if item['price']:
            aggregated[key]['price'] = item['price']
        aggregated[key]['sources'].add(item['source'])
        if item['stake']:
            aggregated[key]['stakes'].append(item['stake'])
    
    # 转换为列表
    result_list = []
    for (cat, item, unit), data in aggregated.items():
        result_list.append({
            '类别': cat,
            '工程名称': item,
            '单位': unit,
            '同口径数量': round(data['qty'], 2),
            '单价(元)': data['price'] if data['price'] else '',
            '来源': '; '.join(list(data['sources'])[:3]),
            '备注': '; '.join(data['stakes'][:5])
        })
    
    return result_list

def create_output(result_list):
    """创建输出文件"""
    print('\n=== Creating output ===', flush=True)
    
    # 按类别排序
    cat_order = {'路基': 1, '路面': 2, '防护': 3, '排水': 4, '涵洞': 5, '桥梁': 6, '其他': 7}
    result_list.sort(key=lambda x: (cat_order.get(x['类别'], 99), x['工程名称']))
    
    # 添加序号和清单编号
    cat_counters = {}
    final_rows = []
    
    for i, row in enumerate(result_list, 1):
        cat = row['类别']
        if cat not in cat_counters:
            cat_counters[cat] = 0
        
        # 清单编号前缀
        prefix_map = {'路基': '301', '路面': '201', '防护': '501', '排水': '401', '涵洞': '601', '桥梁': '701', '其他': '901'}
        prefix = prefix_map.get(cat, '901')
        cat_counters[cat] += 1
        bill_no = f'{prefix}-{cat_counters[cat]:02d}'
        
        qty = row['同口径数量']
        price = row['单价(元)']
        total = round(qty * price, 2) if qty and price else ''
        
        final_rows.append({
            '序号': i,
            '类别': cat,
            '清单编号': bill_no,
            '工程名称': row['工程名称'],
            '单位': row['单位'],
            '同口径数量': qty,
            '单价(元)': price,
            '同口径单价(元)': price,
            '报价合计': total,
            '综合单价': price,
            '合计': total,
            '来源PDF': row['来源'],
            '备注': row['备注']
        })
    
    # 创建DataFrame
    df = pd.DataFrame(final_rows)
    
    # 保存到Excel
    with pd.ExcelWriter(OUTPUT_FILE, engine='xlsxwriter') as writer:
        df.to_excel(writer, sheet_name='竣工工程量清单', index=False)
        
        # 各类别分表
        for cat in ['路基', '路面', '防护', '排水', '涵洞', '桥梁', '其他']:
            cat_df = df[df['类别'] == cat]
            if len(cat_df) > 0:
                cat_df.to_excel(writer, sheet_name=cat, index=False)
    
    print(f'Saved to {OUTPUT_FILE}', flush=True)
    return df

def main():
    # 获取所有PDF
    pdfs = []
    for root, dirs, files in os.walk(PDF_DIR):
        for f in files:
            if f.lower().endswith('.pdf'):
                pdfs.append(os.path.join(root, f))
    
    print(f'Total PDFs found: {len(pdfs)}')
    
    # 分批处理
    all_data = []
    for i in range(0, len(pdfs), BATCH_SIZE):
        batch = pdfs[i:i+BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1
        results = process_batch(batch, batch_num)
        all_data.extend(results)
        print(f'  Progress: {len(all_data)} items collected so far', flush=True)
    
    print(f'\nTotal items extracted: {len(all_data)}')
    
    if not all_data:
        print('No data extracted!')
        return
    
    # 聚合
    result_list = aggregate_results(all_data)
    print(f'After aggregation: {len(result_list)} unique items')
    
    # 输出
    df = create_output(result_list)
    
    print('\n=== Summary by category ===')
    for cat, cnt in df.groupby('类别').size().items():
        print(f'  {cat}: {cnt} items')
    
    print('\nDone!')

if __name__ == '__main__':
    main()
