#!/usr/bin/env python3
"""Minimal PDF extractor test"""
import pdfplumber
from pathlib import Path

BASE = Path(r"D:\workspace\竣工图\竣工图")
pdfs = list(BASE.glob("**/*.pdf"))[:5]

results = []
for pf in pdfs:
    print(f"Processing: {pf.name}")
    r = {'name': pf.name, 'pages': 0, 'tables': 0, 'rows': 0}
    try:
        with pdfplumber.open(pf) as pdf:
            r['pages'] = len(pdf)
            for page in pdf.pages:
                tables = page.extract_tables()
                r['tables'] += len(tables) if tables else 0
                for t in (tables or []):
                    if len(t) > 2:
                        r['rows'] += len(t) - 2
    except Exception as e:
        r['error'] = str(e)
    results.append(r)
    print(f"  pages={r['pages']}, tables={r['tables']}, rows={r['rows']}")

print("Done")
for r in results:
    print(r)
