#!/usr/bin/env python3
"""Debug extraction"""
import pdfplumber, re
from pathlib import Path

pf = Path(r"D:\workspace\竣工图\竣工图\第3分册-第5子分册-第1小册（涵洞竣工图）\明涵工程数量表.pdf")

with pdfplumber.open(pf) as pdf:
    page = pdf.pages[0]
    tables = page.extract_tables()
    print(f"Tables: {len(tables)}")
    
    if tables:
        t = tables[0]
        print(f"Table rows: {len(t)}")
        
        # Check row 2 onwards (skip header)
        for i, row in enumerate(t[2:5], 2):
            print(f"\n--- Row {i} ---")
            txt = ' '.join(str(c or '') for c in row)
            print(f"Text: {txt[:100]}")
            
            # Try regex
            ms = re.findall(r'K(\d+)\+(\d+(?:\.\d+)?)', txt)
            print(f"Piles found: {ms}")
            
            # Try numbers
            ns = re.findall(r'(\d+\.?\d*)\s*m', txt)
            print(f"Numbers with m: {ns}")
