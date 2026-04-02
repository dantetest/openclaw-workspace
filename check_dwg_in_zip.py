import zipfile
import os
from pathlib import Path

base = Path(r"D:\workspace\竣工图\竣工图")

# Find all ZIP files
print("=== 检查ZIP压缩包（可能含DWG）===")
zip_files = []
for root, dirs, files in os.walk(base):
    for f in files:
        if f.lower().endswith('.zip'):
            full_path = os.path.join(root, f)
            zip_files.append(full_path)
            size = os.path.getsize(full_path) / 1024
            print(f"  {full_path} ({size:.0f} KB)")

# Check contents of ZIP files
for zf_path in zip_files[:3]:
    print(f"\n📦 {os.path.basename(zf_path)} 内容:")
    try:
        with zipfile.ZipFile(zf_path, 'r') as z:
            for name in z.namelist()[:20]:
                ext = os.path.splitext(name)[1].lower()
                marker = "📄" if ext == '.pdf' else "📐" if ext == '.dwg' else "📁"
                print(f"    {marker} {name}")
            if len(z.namelist()) > 20:
                print(f"    ... 还有 {len(z.namelist())-20} 个文件")
    except Exception as e:
        print(f"    无法读取: {e}")

# Also list what's in the 2子册 directory specifically
print("\n=== 第2分册-总体竣工图 目录内容 ===")
for root, dirs, files in os.walk(base):
    if '第2分册' in root or '总体' in root:
        print(f"\n📁 {root}")
        for f in files[:10]:
            print(f"   {f}")
        if len(files) > 10:
            print(f"   ... 还有 {len(files)-10} 个文件")
