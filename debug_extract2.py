#!/usr/bin/env python3
"""Debug extraction - no print"""
import pdfplumber, re
from pathlib import Path

pf = Path(r"D:\workspace\竣工图\竣工图\第3分册-第5子分册-第1小册（涵洞竣工图）\明涵工程数量表.pdf")

with pdfplumber.open(pf) as pdf:
    page = pdf.pages[0]
    tables = page.extract_tables()
    
    if tables:
        t = tables[0]
        print(f"Table rows: {len(t)}")
        
        # Row 0 and 1 are headers, row 2 is sub-header, rows 3+ are data
        # Let's check each row
        for i, row in enumerate(t):
            # Check if this row has any numbers
            nums = [c for c in row if c and str(c).strip().replace('.','').isdigit()]
            if nums:
                print(f"Row {i}: has numbers: {nums[:5]}")
            
            # Check for pile numbers
            row_str = ' '.join(str(c or '') for c in row)
            if 'K1' in row_str or 'K2' in row_str:
                # Find the K pattern
                idx = row_str.find('K')
                if idx >= 0:
                    snippet = row_str[idx:idx+20]
                    print(f"Row {i}: found K pattern: {snippet}")
