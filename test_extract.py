#!/usr/bin/env python3
"""Test with targeted PDFs"""
import pdfplumber
from pathlib import Path

BASE = Path(r"D:\workspace\竣工图\竣工图")

# Test specific PDFs we know are good
test_files = [
    "第3分册-第5子分册-第1小册（涵洞竣工图）\\明涵工程数量表.pdf",
    "第3分册-第5子分册-第1小册（涵洞竣工图）\\暗涵工程数量表.pdf",
]

for fname in test_files:
    pf = BASE / fname
    print(f"Testing: {pf.name}")
    try:
        with pdfplumber.open(pf) as pdf:
            print(f"  Pages: {len(pdf.pages)}")
            for page in pdf.pages:
                tables = page.extract_tables()
                print(f"  Tables on page: {len(tables)}")
                if tables:
                    t = tables[0]
                    print(f"  First table: {len(t)} rows")
                    for row in t[:3]:
                        print(f"    {row[:5]}")
    except Exception as e:
        print(f"  Error: {e}")
    print()
