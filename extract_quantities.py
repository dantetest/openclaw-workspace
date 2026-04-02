import pdfplumber
import os
import pandas as pd
import sys

# Read PDF list
pdf_list_file = r'C:\Users\dante\.openclaw\workspace\pdf_list.txt'
with open(pdf_list_file, 'r', encoding='utf-8') as f:
    all_pdfs = [line.strip() for line in f if line.strip()]

print(f"Total PDFs: {len(all_pdfs)}", flush=True)

all_rows = []
total = len(all_pdfs)

for i, pdf_path in enumerate(all_pdfs):
    name = os.path.basename(pdf_path).replace('.pdf', '')
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                tables = page.extract_tables()
                for table in tables:
                    for row in table:
                        # Only keep non-empty rows
                        if row and any(str(c).strip() for c in row if c):
                            all_rows.append([name] + list(row))
    except Exception as e:
        print(f"Error {name}: {e}", flush=True)
    
    if (i+1) % 10 == 0 or i+1 == total:
        print(f"{i+1}/{total}: {len(all_rows)} rows", flush=True)

print(f"Final: {len(all_rows)} rows", flush=True)

if all_rows:
    # Pad rows to same column count
    max_cols = max(len(r) for r in all_rows) if all_rows else 1
    cols = ['来源'] + [f'列{i+1}' for i in range(max_cols-1)]
    
    df = pd.DataFrame(all_rows, columns=cols)
    out = r'D:\workspace\竣工图\竣工图\玉米AI工程量清单.xlsx'
    df.to_excel(out, index=False, engine='openpyxl')
    print(f"Saved to {out}", flush=True)
else:
    print("No data found!", flush=True)