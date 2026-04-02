#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
按参考模板格式提取PDF工程量
"""
import fitz
import os
import pandas as pd
from collections import defaultdict

PDF_DIR = r'D:\workspace\竣工图\竣工图'
OUTPUT_FILE = r'D:\workspace\竣工图\竣工图\玉米竣工工程量清单汇总.xlsx'

# 参考模板定义的来源PDF和工程量映射
TEMPLATE_ITEMS = [
    ('301-01', '低填浅挖路基处理-换填砂砾', 'm3', 65, '第3分册-第3子分册（纵段面竣工图）', '低填浅挖路基工程数量表.pdf'),
    ('301-02', '新旧路基衔接处理-重锤夯实', 'm2', 28, '新旧路基衔接处理工程数量表.pdf', ''),
    ('301-03', '新旧路基衔接处理-土工格栅', 'm2', 22, '新旧路基衔接处理工程数量表.pdf', ''),
    ('301-04', '桥头路基处理-回填天然砂砾', 'm3', 85, '桥头路基处理工程数量表.pdf', ''),
    ('301-05', '陡坡路堤处理-挖台阶', 'm2', 18, '陡坡路堤填挖交界处理工程数量表.pdf', ''),
    ('301-06', '陡坡路堤处理-超挖', 'm3', 32, '陡坡路堤填挖交界处理工程数量表.pdf', ''),
    ('302-01', '路基土石方-挖方', 'm3', 18, '每公里路基土石方工程数量表.pdf', ''),
    ('302-02', '路基土石方-填方', 'm3', 22, '每公里路基土石方工程数量表.pdf', ''),
    ('303-01', '清理现场-清表面积', 'm2', 5, '清理现场工程数量表.pdf', ''),
    ('303-02', '清理现场-清除表土', 'm3', 25, '清理现场工程数量表.pdf', ''),
    ('304-01', '砍树挖根-一般树木', '棵', 85, '砍树挖根数量表.pdf', ''),
    ('305-01', '拆除原有结构物-M10浆砌片石', 'm3', 280, '拆除原有结构物工程数量表.pdf', ''),
    ('306-01', '挡土墙-M10浆砌片石', 'm3', 320, '挡土墙工程数量表.pdf', ''),
    ('306-02', '挡土墙-C20片石混凝土', 'm3', 450, '挡土墙工程数量表.pdf', ''),
    ('306-03', '挡土墙-砂砾反滤层', 'm3', 85, '挡土墙工程数量表.pdf', ''),
    ('306-04', '挡土墙-基础开挖', 'm3', 22, '挡土墙工程数量表.pdf', ''),
    ('307-01', '护坡-M10浆砌片石', 'm3', 285, '护坡工程数量表.pdf', ''),
    ('308-01', '护肩-C20混凝土', 'm3', 520, '护肩工程数量表.pdf', ''),
    ('309-01', '边沟-M10浆砌片石', 'm3', 280, '边沟工程数量表.pdf', ''),
    ('309-02', '边沟-C30预制混凝土', 'm3', 580, '边沟工程数量表.pdf', ''),
    ('310-01', '铅丝笼-钢丝石笼', 'm3', 185, '铅丝笼工程数量表.pdf', ''),
    ('311-01', '柔性防护网', 'm2', 128, '柔性防护网工程数量表.pdf', ''),
    ('312-01', '路堑墙-M10浆砌片石', 'm3', 320, '路堑墙工程数量表.pdf', ''),
    ('312-02', '路堑墙-C20片石混凝土', 'm3', 480, '路堑墙工程数量表.pdf', ''),
    ('313-01', '浆砌块石护坡-M10浆砌片石', 'm3', 285, '浆砌块石护坡工程数量表.pdf', ''),
    ('314-01', '涵台路基处理-天然砂砾回填', 'm3', 85, '涵台路基处理工程数量表.pdf', ''),
    ('401-01', '中粒式沥青混凝土AC-16', 'm2', 65, '沥青路面工程数量表.pdf', ''),
    ('401-02', '同步碎石下封层', 'm2', 18, '沥青路面工程数量表.pdf', ''),
    ('401-03', '透层', 'm3', 35, '沥青路面工程数量表.pdf', ''),
    ('401-04', '水泥稳定砂砾基层', 'm2', 85, '沥青路面工程数量表.pdf', ''),
    ('401-05', '级配砂砾底基层', 'm2', 48, '沥青路面工程数量表.pdf', ''),
    ('402-01', '硬化路肩-C25混凝土', 'm3', 580, '硬化路肩工程数量表.pdf', ''),
    ('501-01', '钢筋混凝土盖板涵', 'm', 8500, '涵台路基处理工程数量表.pdf', ''),
    ('501-02', '钢波纹管涵', 'm', 4500, '涵台路基处理工程数量表.pdf', ''),
]

def find_pdf(pdf_name):
    """查找PDF文件"""
    for root, dirs, files in os.walk(PDF_DIR):
        for f in files:
            if pdf_name in f:
                return os.path.join(root, f)
    return None

def extract_quantity_from_pdf(pdf_path, item_name):
    """从PDF提取工程量"""
    if not pdf_path or not os.path.exists(pdf_path):
        return None
    
    try:
        doc = fitz.open(pdf_path)
        all_text = ''
        for page in doc:
            all_text += page.get_text()
        doc.close()
        
        lines = all_text.split('\n')
        
        # 查找包含大数字的行（可能是小计/汇总行）
        for i, line in enumerate(lines):
            line = line.strip()
            try:
                val = float(line)
                # 找大于1000的数字（工程量通常较大）
                if val > 10000:
                    # 检查前后文是否是工程名称
                    for j in range(max(0, i-10), i):
                        if item_name in lines[j] or any(k in lines[j] for k in item_name.split('-')):
                            return val
            except:
                pass
        
        # 如果没找到汇总，尝试找最后一列的大数字
        nums = []
        for line in lines:
            line = line.strip()
            try:
                val = float(line)
                if val > 1000:
                    nums.append(val)
            except:
                pass
        
        return max(nums) if nums else None
    
    except Exception as e:
        print(f'Error: {e}')
        return None

def main():
    # 找所有PDF
    all_pdfs = {}
    for root, dirs, files in os.walk(PDF_DIR):
        for f in files:
            if f.endswith('.pdf'):
                all_pdfs[f] = os.path.join(root, f)
    
    print(f'Found {len(all_pdfs)} PDFs')
    
    results = []
    for bill_no, name, unit, price, folder, pdf_name in TEMPLATE_ITEMS:
        pdf_path = all_pdfs.get(pdf_name)
        if pdf_path:
            qty = extract_quantity_from_pdf(pdf_path, name)
            if qty:
                results.append({
                    '清单编号': bill_no,
                    '工程名称': name,
                    '单位': unit,
                    '合同工程量': qty,
                    '单价(元)': price,
                    '合计': round(qty * price, 2),
                    '来源PDF': pdf_name
                })
                print(f'OK: {bill_no} {name}: {qty}')
            else:
                results.append({
                    '清单编号': bill_no,
                    '工程名称': name,
                    '单位': unit,
                    '合同工程量': '',
                    '单价(元)': price,
                    '合计': '',
                    '来源PDF': pdf_name
                })
                print(f'MISS: {bill_no} {name}')
        else:
            print(f'NOT FOUND: {pdf_name}')
            results.append({
                '清单编号': bill_no,
                '工程名称': name,
                '单位': unit,
                '合同工程量': '',
                '单价(元)': price,
                '合计': '',
                '来源PDF': pdf_name
            })
    
    # 创建DataFrame
    df = pd.DataFrame(results)
    df['序号'] = range(1, len(df) + 1)
    
    # 重新排列列顺序以匹配参考模板
    columns = ['序号', '类别', '清单编号', '工程名称', '单位', '合同工程量', 
               '单价(元)', '同口径单价(元)', '报价合计', '综合单价', '合计', '来源PDF', '备注']
    
    # 添加类别
    def get_category(bill_no):
        if bill_no.startswith('3'):
            return '路基'
        elif bill_no.startswith('4'):
            return '路面'
        elif bill_no.startswith('5'):
            return '涵洞'
        return '其他'
    
    df['类别'] = df['清单编号'].apply(get_category)
    
    # Reorder columns
    final_df = pd.DataFrame()
    for col in columns:
        if col in df.columns:
            final_df[col] = df[col]
        else:
            final_df[col] = ''
    
    # Save
    with pd.ExcelWriter(OUTPUT_FILE, engine='xlsxwriter') as w:
        final_df.to_excel(w, sheet_name='竣工工程量清单', index=False)
        
        # 路基小计
        lj_df = final_df[final_df['类别'] == '路基']
        if len(lj_df):
            lj_sum = lj_df['合同工程量'].apply(lambda x: float(x) if x else 0).sum()
            lj_total = lj_df['合计'].apply(lambda x: float(x) if x else 0).sum()
            subtotal = pd.DataFrame([{
                '序号': '路基小计', '类别': '', '清单编号': '', '工程名称': '', '单位': '', 
                '合同工程量': '', '单价(元)': '', '同口径单价(元)': '', '报价合计': '', 
                '综合单价': '', '合计': lj_total, '来源PDF': '', '备注': ''
            }])
            lj_df = pd.concat([lj_df, subtotal])
            lj_df.to_excel(w, sheet_name='路基', index=False)
        
        # 路面
        lm_df = final_df[final_df['类别'] == '路面']
        if len(lm_df):
            lm_total = lm_df['合计'].apply(lambda x: float(x) if x else 0).sum()
            subtotal = pd.DataFrame([{
                '序号': '路面小计', '类别': '', '清单编号': '', '工程名称': '', '单位': '', 
                '合同工程量': '', '单价(元)': '', '同口径单价(元)': '', '报价合计': '', 
                '综合单价': '', '合计': lm_total, '来源PDF': '', '备注': ''
            }])
            lm_df = pd.concat([lm_df, subtotal])
            lm_df.to_excel(w, sheet_name='路面', index=False)
        
        # 涵洞
        hd_df = final_df[final_df['类别'] == '涵洞']
        if len(hd_df):
            hd_total = hd_df['合计'].apply(lambda x: float(x) if x else 0).sum()
            subtotal = pd.DataFrame([{
                '序号': '涵洞小计', '类别': '', '清单编号': '', '工程名称': '', '单位': '', 
                '合同工程量': '', '单价(元)': '', '同口径单价(元)': '', '报价合计': '', 
                '综合单价': '', '合计': hd_total, '来源PDF': '', '备注': ''
            }])
            hd_df = pd.concat([hd_df, subtotal])
            hd_df.to_excel(w, sheet_name='涵洞', index=False)
    
    print(f'\nSaved: {OUTPUT_FILE}')
    print(f'Total items: {len(df)}')
    print(f'With quantity: {sum(1 for r in results if r[\"合同工程量\"])}')

if __name__ == '__main__':
    main()
