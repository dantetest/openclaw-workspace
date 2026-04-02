#!/usr/bin/env python3
"""
玉米AI工程量清单批量提取工具
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import pdfplumber
import pandas as pd
import re
import os
from pathlib import Path
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

BASE_DIR = Path(r"D:\workspace\竣工图\竣工图")
OUTPUT_FILE = BASE_DIR / "玉米AI工程量清单.xlsx"

# 分类关键词
CATEGORY_MAP = {
    '涵洞': ['涵洞', '盖板涵', '钢波纹管', '铸铁管'],
    '小桥': ['小桥', '曲扩儿'],
    '中桥': ['中桥', '大桥', '悬出', '隆子曲', '烈岭'],
    '路基': ['路基', '土石方', '每公里'],
    '防护': ['挡土墙', '护坡', '护肩', '挡墙', '柔性防护'],
    '排水': ['排水', '边沟'],
    '路面': ['路面'],
    '交叉': ['交叉', '平交道'],
}

def classify(filename):
    fn = filename.lower()
    for cat, keywords in CATEGORY_MAP.items():
        for kw in keywords:
            if kw in fn:
                return cat
    return '其他'

def parse_station(text):
    """解析桩号 K1158+029"""
    pattern = r'K?(\d+)\+(\d+(?:\.\d+)?)'
    matches = re.findall(pattern, str(text))
    results = []
    for m in matches:
        km = int(m[0]) + float(m[1]) / 1000
        results.append({'km': km, 'display': f"K{m[0]}+{m[1]}"})
    return results

def extract_numbers(text):
    """提取数值+单位"""
    results = []
    for m in re.finditer(r'(\d+\.?\d*)\s*m³', str(text)):
        results.append({'value': float(m.group(1)), 'unit': 'm³'})
    for m in re.finditer(r'(\d+\.?\d*)\s*m²', str(text)):
        results.append({'value': float(m.group(1)), 'unit': 'm²'})
    for m in re.finditer(r'(\d+\.?\d*)\s*kg', str(text)):
        results.append({'value': float(m.group(1)), 'unit': 'kg'})
    for m in re.finditer(r'(\d+\.?\d*)\s*m(?!\²|\³)', str(text)):
        results.append({'value': float(m.group(1)), 'unit': 'm'})
    return results

def process_pdf(pdf_path):
    """处理单个PDF"""
    result = {
        'filename': pdf_path.name,
        'category': classify(pdf_path.name),
        'success': False,
        'tables': 0,
        'rows': 0,
        'data': [],
        'error': None
    }
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            result['pages'] = len(pdf)
            
            for page_num, page in enumerate(pdf.pages, 1):
                tables = page.extract_tables()
                
                for table in tables:
                    if not table or len(table) < 2:
                        continue
                    
                    result['tables'] += 1
                    
                    # 跳过表头行
                    for row_idx, row in enumerate(table[2:], 2):
                        if not row:
                            continue
                        
                        row_text = ' '.join([str(c) if c else '' for c in row])
                        
                        # 跳过汇总行
                        if any(x in row_text for x in ['小计', '合计', '编制', '复核', '监理']):
                            continue
                        
                        stations = parse_station(row_text)
                        numbers = extract_numbers(row_text)
                        
                        if stations or numbers:
                            result['rows'] += 1
                            result['data'].append({
                                '页码': page_num,
                                '桩号': stations[0]['display'] if stations else '',
                                '原始行': row_text[:200],
                                '数值': numbers
                            })
            
            result['success'] = True
            
    except Exception as e:
        result['error'] = str(e)
    
    return result

def main():
    print("=" * 50)
    print("  玉米AI工程量清单提取")
    print("=" * 50)
    
    # 扫描PDF
    print("\n[1/3] 扫描PDF文件...")
    pdf_files = list(BASE_DIR.glob("**/*.pdf"))
    print(f"   找到 {len(pdf_files)} 个PDF文件")
    
    # 按类别统计
    categories = {}
    for f in pdf_files:
        cat = classify(f.name)
        categories[cat] = categories.get(cat, 0) + 1
    for cat, cnt in sorted(categories.items(), key=lambda x: -x[1]):
        print(f"   - {cat}: {cnt}个")
    
    # 处理PDF
    print(f"\n[2/3] 处理PDF文件...")
    all_results = []
    
    for i, pdf_file in enumerate(pdf_files, 1):
        if i % 10 == 0:
            print(f"   进度: {i}/{len(pdf_files)}")
        
        result = process_pdf(pdf_file)
        all_results.append(result)
        
        if result['success'] and result['rows'] > 0:
            print(f"   ✅ {result['filename']}: {result['rows']}行")
        elif result['error']:
            print(f"   ❌ {result['filename']}: {result['error'][:30]}")
    
    # 生成Excel
    print(f"\n[3/3] 生成Excel...")
    
    # 准备数据
    all_data = []
    for result in all_results:
        for item in result['data']:
            row = {
                '来源文件': result['filename'],
                '类型': result['category'],
                '页码': item['页码'],
                '桩号': item['桩号'],
                '原始数据': item['原始行'],
            }
            # 提取各类型数值
            for num in item['数值']:
                col = f"数值_{num['unit']}"
                if col not in row:
                    row[col] = 0
                row[col] = num['value']
            all_data.append(row)
    
    print(f"   提取数据: {len(all_data)} 行")
    
    # 保存Excel
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    with pd.ExcelWriter(OUTPUT_FILE, engine='openpyxl') as writer:
        # 汇总
        summary = [{
            '文件名': r['filename'],
            '类型': r['category'],
            '页数': r.get('pages', 0),
            '表格数': r['tables'],
            '数据行': r['rows'],
            '状态': '成功' if r['success'] else f'失败:{r["error"]}'
        } for r in all_results]
        pd.DataFrame(summary).to_excel(writer, sheet_name='文件汇总', index=False)
        
        # 原始数据
        if all_data:
            df = pd.DataFrame(all_data)
            df.to_excel(writer, sheet_name='工程量数据', index=False)
        
        # 按类型分页
        for cat in ['涵洞', '小桥', '中桥', '路基', '防护', '排水', '路面', '交叉', '其他']:
            cat_data = [r['data'] for r in all_results if r['category'] == cat]
            if not cat_data:
                continue
            
            rows = []
            for item_list in cat_data:
                for item in item_list:
                    row = {
                        '桩号': item['桩号'],
                        '原始数据': item['原始数据'][:100],
                    }
                    for num in item['数值']:
                        row[f"{num['unit']}"] = num['value']
                    rows.append(row)
            
            if rows:
                pd.DataFrame(rows).to_excel(writer, sheet_name=cat[:10], index=False)
    
    # 统计
    success = sum(1 for r in all_results if r['success'])
    total_rows = sum(r['rows'] for r in all_results)
    
    print(f"\n{'='*50}")
    print(f"  ✅ 完成！")
    print(f"  处理成功: {success}/{len(all_results)}")
    print(f"  提取数据: {total_rows} 行")
    print(f"  输出文件: {OUTPUT_FILE}")
    print(f"{'='*50}")

if __name__ == "__main__":
    main()
