#!/usr/bin/env python3
"""测试单个PDF提取"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import pdfplumber
from pathlib import Path

# 测试一个涵洞PDF
test_pdf = Path(r"D:\workspace\竣工图\竣工图\第3分册-第5子分册-第1小册（涵洞竣工图）\明涵工程数量表.pdf")

print(f"测试文件: {test_pdf.name}")

with pdfplumber.open(test_pdf) as pdf:
    print(f"页数: {len(pdf.pages)}")
    
    for i, page in enumerate(pdf.pages):
        print(f"\n--- 第{i+1}页 ---")
        
        # 提取表格
        tables = page.extract_tables()
        print(f"发现 {len(tables)} 个表格")
        
        for t_idx, table in enumerate(tables):
            print(f"\n表格{t_idx+1} (前3行):")
            for row_idx, row in enumerate(table[:3]):
                print(f"  行{row_idx}: {[str(c)[:30] if c else '' for c in row]}")
