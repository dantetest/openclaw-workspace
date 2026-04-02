#!/usr/bin/env python3
"""
批量提取PDF工程量清单 → 汇总Excel
玉米AI工程量清单提取工具
"""

import pdfplumber
import pandas as pd
import re
import os
import json
from pathlib import Path
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor, as_completed
import warnings
warnings.filterwarnings('ignore')

# ========== 配置 ==========

BASE_DIR = Path(r"D:\workspace\竣工图\竣工图")
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_FILE = OUTPUT_DIR / "玉米AI工程量清单.xlsx"

# 并行处理数量
MAX_WORKERS = 4

# ========== 数据结构定义 ==========

# 工程类型分类
CATEGORY_KEYWORDS = {
    '涵洞': ['涵洞', '盖板涵', '钢波纹管涵', '铸铁管灌溉涵'],
    '小桥': ['小桥', '曲扩儿'],
    '中桥': ['中桥', '大桥', '悬出', '隆子曲', '烈岭'],
    '路基': ['路基', '低填浅挖', '陡坡', '土石方', '每公里'],
    '防护': ['挡土墙', '护坡', '护肩', '挡墙', '柔性防护网'],
    '排水': ['排水', '边沟', '涵台'],
    '路面': ['路面', '路面结构'],
    '交叉': ['交叉', '平交道口'],
}

# 字段提取规则
FIELD_PATTERNS = {
    '桩号': [r'K\d+\+\d+(?:\.\d+)?', r'\d+\+\d+(?:\.\d+)'],
    '起始桩号': [r'K?(\d+\+\d+(?:\.\d+)?)\s*[～~-]'],
    '终止桩号': [r'[～~-]\s*K?(\d+\+\d+(?:\.\d+)?)'],
    '长度_m': [r'(\d+\.?\d*)\s*(?:m|米)', r'长度[：:\s]*(\d+\.?\d*)'],
    '宽度_m': [r'宽[度]*[：:\s]*(\d+\.?\d*)', r'(\d+\.?\d*)\s*[×x]\s*\d+\.?\d*\s*m'],
    '厚度_cm': [r'(\d+\.?\d*)\s*(?:cm|厘米|厚)', r'厚[度]*[：:\s]*(\d+\.?\d*)'],
    '混凝土_m3': [r'(\d+\.?\d*)\s*(?:m³|m3|立方米)', r'混凝土[：:\s]*(\d+\.?\d*)'],
    '钢筋_kg': [r'(\d+\.?\d*)\s*(?:kg|千克)', r'钢筋[：:\s]*(\d+\.?\d*)'],
    '片石_m3': [r'(\d+\.?\d*)\s*(?:m³|m3).*片石', r'片石[：:\s]*(\d+\.?\d*)'],
    '挖方_m3': [r'挖[方]*[：:\s]*(\d+\.?\d*)', r'挖方\s*(\d+\.?\d*)'],
    '填方_m3': [r'填[方]*[：:\s]*(\d+\.?\d*)', r'填方\s*(\d+\.?\d*)'],
}


# ========== 工具函数 ==========

def classify_drawing(filename):
    """根据文件名分类图纸"""
    filename_lower = filename.lower()
    
    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in filename_lower:
                return category
    return '其他'


def parse_station_number(text):
    """解析桩号"""
    # 匹配模式: K1158+029 或 1158+029
    pattern = r'K?(\d+)\+(\d+(?:\.\d+)?)'
    matches = re.findall(pattern, str(text))
    
    results = []
    for m in matches:
        km = int(m[0]) + float(m[1]) / 1000
        results.append({
            'km': km,
            'display': f"K{m[0]}+{m[1]}",
            'raw': f"{m[0]}+{m[1]}"
        })
    return results


def parse_station_range(text):
    """解析桩号区间 K1158+029 ~ K1159+214"""
    pattern = r'K?(\d+)\+(\d+(?:\.\d+)?)\s*[～~-]\s*K?(\d+)\+(\d+(?:\.\d+)?)'
    matches = re.findall(pattern, str(text))
    
    results = []
    for m in matches:
        start_km = int(m[0]) + float(m[1]) / 1000
        end_km = int(m[2]) + float(m[3]) / 1000
        results.append({
            'start_km': start_km,
            'end_km': end_km,
            'start_display': f"K{m[0]}+{m[1]}",
            'end_display': f"K{m[2]}+{m[3]}",
            'length_km': end_km - start_km,
        })
    return results


def extract_numbers_with_unit(text):
    """从文本中提取数值+单位"""
    results = []
    
    # 体积 m³
    for m in re.finditer(r'(\d+\.?\d*)\s*m³', str(text)):
        results.append({'value': float(m.group(1)), 'unit': 'm³', 'raw': m.group(0)})
    for m in re.finditer(r'(\d+\.?\d*)\s*立方米', str(text)):
        results.append({'value': float(m.group(1)), 'unit': 'm³', 'raw': m.group(0)})
    
    # 面积 m²
    for m in re.finditer(r'(\d+\.?\d*)\s*m²', str(text)):
        results.append({'value': float(m.group(1)), 'unit': 'm²', 'raw': m.group(0)})
    for m in re.finditer(r'(\d+\.?\d*)\s*平方米', str(text)):
        results.append({'value': float(m.group(1)), 'unit': 'm²', 'raw': m.group(0)})
    
    # 长度 m
    for m in re.finditer(r'(\d+\.?\d*)\s*m(?!\²|\³)', str(text)):
        results.append({'value': float(m.group(1)), 'unit': 'm', 'raw': m.group(0)})
    
    # 重量 kg
    for m in re.finditer(r'(\d+\.?\d*)\s*kg', str(text)):
        results.append({'value': float(m.group(1)), 'unit': 'kg', 'raw': m.group(0)})
    for m in re.finditer(r'(\d+\.?\d*)\s*吨', str(text)):
        results.append({'value': float(m.group(1)) * 1000, 'unit': 'kg', 'raw': m.group(0)})
    
    return results


def clean_table_data(table):
    """清理表格数据"""
    if not table:
        return []
    
    cleaned = []
    for row in table:
        # 过滤空行
        if not row or not any(cell for cell in row if cell and str(cell).strip()):
            continue
        
        # 清理每个单元格
        cleaned_row = []
        for cell in row:
            if cell is None:
                cleaned_row.append('')
            else:
                cell_str = str(cell).strip()
                cell_str = re.sub(r'\s+', ' ', cell_str)
                cleaned_row.append(cell_str)
        
        cleaned.append(cleaned_row)
    
    return cleaned


def find_header_row(table, keywords):
    """查找表头行"""
    for i, row in enumerate(table):
        row_text = ' '.join(str(c) for c in row if c)
        for keyword in keywords:
            if keyword in row_text:
                return i
    return 0


def extract_quantity_from_table(table, drawing_type):
    """从表格中提取工程量"""
    if not table or len(table) < 2:
        return []
    
    quantities = []
    table = clean_table_data(table)
    
    if not table:
        return []
    
    # 根据图纸类型选择提取策略
    if drawing_type == '涵洞':
        # 涵洞表格：序号、桩号、跨径、涵长、混凝土、钢筋
        for i, row in enumerate(table[2:], 2):  # 跳过前两行表头
            if len(row) < 6:
                continue
            
            # 尝试提取桩号
            full_text = ' '.join(str(c) for c in row)
            stations = parse_station_number(full_text)
            station = stations[0]['display'] if stations else ''
            
            # 尝试提取数值
            numbers = extract_numbers_with_unit(full_text)
            
            if numbers or station:
                quantities.append({
                    '序号': row[0] if len(row) > 0 else '',
                    '桩号': station,
                    '跨径': row[2] if len(row) > 2 else '',  # 通常第3列
                    '涵长': row[5] if len(row) > 5 else '',
                    '数据行': full_text[:100],
                    '所有数值': numbers,
                })
    
    elif drawing_type in ['路基', '防护']:
        # 路基/防护表格：序号、桩号区间、工程名称、数量
        for i, row in enumerate(table[2:], 2):
            if len(row) < 4:
                continue
            
            full_text = ' '.join(str(c) for c in row)
            ranges = parse_station_range(full_text)
            
            numbers = extract_numbers_with_unit(full_text)
            
            quantities.append({
                '序号': row[0] if len(row) > 0 else '',
                '起始桩号': ranges[0]['start_display'] if ranges else '',
                '终止桩号': ranges[0]['end_display'] if ranges else '',
                '工程名称': row[2] if len(row) > 2 else '',
                '长度': row[4] if len(row) > 4 else '',
                '数据行': full_text[:100],
                '所有数值': numbers,
            })
    
    else:
        # 通用提取：找所有数字+单位
        for i, row in enumerate(table):
            full_text = ' '.join(str(c) for c in row)
            stations = parse_station_number(full_text)
            numbers = extract_numbers_with_unit(full_text)
            
            if numbers:
                quantities.append({
                    '行号': i + 1,
                    '桩号': stations[0]['display'] if stations else '',
                    '数据行': full_text[:150],
                    '所有数值': numbers,
                })
    
    return quantities


# ========== PDF处理函数 ==========

def process_single_pdf(pdf_path):
    """处理单个PDF文件"""
    filename = pdf_path.name
    category = classify_drawing(filename)
    
    result = {
        'filename': filename,
        'category': category,
        'success': False,
        'tables_found': 0,
        'rows_extracted': 0,
        'data': [],
        'summary': {},
        'error': None
    }
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            page_count = len(pdf.pages)
            result['page_count'] = page_count
            
            all_rows = []
            
            for page_num, page in enumerate(pdf.pages, 1):
                # 提取表格
                tables = page.extract_tables()
                
                for table in tables:
                    if table and len(table) > 1:
                        result['tables_found'] += 1
                        
                        # 根据图纸类型提取
                        extracted = extract_quantity_from_table(table, category)
                        
                        for item in extracted:
                            item['页码'] = page_num
                            item['来源文件'] = filename
                            item['类型'] = category
                            all_rows.append(item)
            
            result['rows_extracted'] = len(all_rows)
            result['data'] = all_rows
            result['success'] = True
            
            # 生成汇总
            if all_rows:
                result['summary'] = {
                    '总行数': len(all_rows),
                    '桩号列表': list(set(item.get('桩号', '') for item in all_rows if item.get('桩号')))[:10],
                    '主要数值类型': list(set(n['unit'] for item in all_rows for n in item.get('所有数值', [])))
                }
    
    except Exception as e:
        result['error'] = str(e)
    
    return result


def scan_pdfs():
    """扫描所有PDF文件"""
    pdf_files = list(BASE_DIR.glob("**/*.pdf"))
    
    categorized = {}
    for pdf in pdf_files:
        category = classify_drawing(pdf.name)
        if category not in categorized:
            categorized[category] = []
        categorized[category].append(pdf)
    
    return pdf_files, categorized


def generate_excel(all_results, output_path):
    """生成汇总Excel"""
    
    # 确保输出目录存在
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        
        # ===== Sheet 1: 汇总 =====
        summary_data = []
        for result in all_results:
            summary_data.append({
                '文件名': result['filename'],
                '类型': result['category'],
                '页数': result.get('page_count', 0),
                '表格数': result['tables_found'],
                '提取行数': result['rows_extracted'],
                '状态': '成功' if result['success'] else f'失败:{result["error"]}'
            })
        
        df_summary = pd.DataFrame(summary_data)
        df_summary.to_excel(writer, sheet_name='文件汇总', index=False)
        
        # ===== Sheet 2-9: 按类型分页 =====
        for category in ['涵洞', '小桥', '中桥', '路基', '防护', '排水', '路面', '其他']:
            cat_results = [r for r in all_results if r['category'] == category]
            
            if not cat_results:
                continue
            
            # 收集该类型所有数据
            all_data = []
            for result in cat_results:
                for item in result['data']:
                    row = {
                        '文件名': item.get('来源文件', ''),
                        '页码': item.get('页码', ''),
                        '序号': item.get('序号', ''),
                        '桩号': item.get('桩号', ''),
                        '起始桩号': item.get('起始桩号', ''),
                        '终止桩号': item.get('终止桩号', ''),
                        '跨径/规格': item.get('跨径', ''),
                        '长度(m)': item.get('长度', ''),
                        '工程名称': item.get('工程名称', ''),
                    }
                    
                    # 提取数值
                    for num_item in item.get('所有数值', []):
                        unit_col = f"数值({num_item['unit']})"
                        if unit_col not in row:
                            row[unit_col] = []
                        row[unit_col] = num_item['value']
                    
                    # 简化数值列
                    for num_item in item.get('所有数值', []):
                        col_name = f"数值_{num_item['unit']}"
                        if col_name not in row:
                            row[col_name] = ''
                        row[col_name] = f"{num_item['value']} {num_item['unit']}"
                    
                    all_data.append(row)
            
            if all_data:
                # 去重
                df = pd.DataFrame(all_data)
                df = df.drop_duplicates(subset=['文件名', '桩号', '起始桩号'], keep='first')
                
                # 截断sheet名称
                sheet_name = category[:15]
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        # ===== Sheet: 原始数据 =====
        raw_data = []
        for result in all_results:
            for item in result['data']:
                raw_data.append({
                    '文件名': item.get('来源文件', ''),
                    '类型': item.get('类型', ''),
                    '页码': item.get('页码', ''),
                    '桩号': item.get('桩号', ''),
                    '起始桩号': item.get('起始桩号', ''),
                    '终止桩号': item.get('终止桩号', ''),
                    '数据摘要': str(item.get('数据行', ''))[:200]
                })
        
        if raw_data:
            df_raw = pd.DataFrame(raw_data)
            df_raw.to_excel(writer, sheet_name='原始数据', index=False)
    
    return output_path


# ========== 主流程 ==========

def main():
    print("=" * 60)
    print("  🌽 玉米AI工程量清单提取工具")
    print("=" * 60)
    
    # Step 1: 扫描PDF
    print("\n[1/4] 扫描PDF文件...")
    pdf_files, categorized = scan_pdfs()
    print(f"   找到 {len(pdf_files)} 个PDF文件")
    
    for cat, files in categorized.items():
        print(f"   - {cat}: {len(files)} 个")
    
    # Step 2: 批量处理
    print(f"\n[2/4] 批量提取工程量 ({MAX_WORKERS} 并行)...")
    results = []
    
    with ProcessPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(process_single_pdf, pdf): pdf for pdf in pdf_files}
        
        completed = 0
        for future in as_completed(futures):
            completed += 1
            result = future.result()
            results.append(result)
            
            if completed % 10 == 0:
                print(f"   已处理: {completed}/{len(pdf_files)}")
            
            if result['success'] and result['rows_extracted'] > 0:
                print(f"   ✅ {result['filename']} -> {result['rows_extracted']}行")
    
    # Step 3: 生成Excel
    print(f"\n[3/4] 生成汇总Excel...")
    output_file = generate_excel(results, OUTPUT_FILE)
    print(f"   已保存: {output_file}")
    
    # Step 4: 统计
    print(f"\n[4/4] 提取统计:")
    total_tables = sum(r['tables_found'] for r in results)
    total_rows = sum(r['rows_extracted'] for r in results)
    success_count = sum(1 for r in results if r['success'])
    
    print(f"   - 处理成功: {success_count}/{len(results)} 个文件")
    print(f"   - 发现表格: {total_tables} 个")
    print(f"   - 提取数据: {total_rows} 行")
    
    # 按类型统计
    print("\n   按类型统计:")
    for cat in ['涵洞', '小桥', '中桥', '路基', '防护', '排水', '路面', '其他']:
        cat_results = [r for r in results if r['category'] == cat and r['success']]
        if cat_results:
            total = sum(r['rows_extracted'] for r in cat_results)
            print(f"   - {cat}: {len(cat_results)}个文件, {total}行数据")
    
    print(f"\n{'='*60}")
    print(f"  ✅ 提取完成！")
    print(f"  📁 输出文件: {OUTPUT_FILE}")
    print(f"{'='*60}")
    
    return results


if __name__ == "__main__":
    results = main()
