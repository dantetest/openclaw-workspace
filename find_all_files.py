import os
from pathlib import Path

base = Path(r"D:\workspace\竣工图\竣工图")

# Get ALL files recursively
all_files = []
for root, dirs, files in os.walk(base):
    for f in files:
        all_files.append(os.path.join(root, f))

# Group by extension
by_ext = {}
for f in all_files:
    ext = os.path.splitext(f)[1].lower()
    if ext not in by_ext:
        by_ext[ext] = []
    by_ext[ext].append(f)

print("=== 文件类型统计 ===")
for ext, files in sorted(by_ext.items(), key=lambda x: -len(x[1])):
    print(f"  {ext}: {len(files)} 个")

print("\n=== DWG文件详情 ===")
for f in by_ext.get('.dwg', []):
    size = os.path.getsize(f) / 1024
    rel = os.path.relpath(f, base)
    print(f"  {rel} ({size:.0f} KB)")

print("\n=== ZIP文件详情 ===")
for f in by_ext.get('.zip', []):
    size = os.path.getsize(f) / 1024
    rel = os.path.relpath(f, base)
    print(f"  {rel} ({size:.0f} KB)")
