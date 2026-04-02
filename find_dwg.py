import os
from pathlib import Path

# Walk through the actual directory
base = Path(r"D:\workspace\竣工图\竣工图")

print("=== 目录结构（包含文件）===")
for root, dirs, files in os.walk(base):
    rel = os.path.relpath(root, base)
    if rel == '.':
        rel = '(root)'
    
    # Show DWG files
    dwg_files = [f for f in files if f.lower().endswith('.dwg')]
    if dwg_files:
        print(f"\n📁 {rel}")
        for f in dwg_files:
            full = os.path.join(root, f)
            size = os.path.getsize(full) / 1024
            print(f"   {f} ({size:.0f} KB)")
    
    # Show ZIP files (might contain DWG)
    zip_files = [f for f in files if f.lower().endswith('.zip')]
    if zip_files:
        for f in zip_files[:3]:
            full = os.path.join(root, f)
            size = os.path.getsize(full) / 1024
            print(f"   📦 {f} ({size:.0f} KB)")
    
    # Show directories
    if rel == '(root)' or (len(rel) < 100 and 'pdf2cad' not in rel.lower()):
        for d in dirs[:5]:
            print(f"   📂 {d}/")
