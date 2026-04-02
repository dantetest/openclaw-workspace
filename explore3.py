import os
import sys
import subprocess

# Set encoding for Windows
subprocess.run('chcp 65001', shell=True)

base = r"D:\workspace\竣工图"
print(f"Contents of {base}:")
for item in os.listdir(base):
    print(f"  {item}")

# Find the actual directory name that contains 竣工
actual_dir = None
for item in os.listdir(base):
    try:
        if '竣工' in item:
            actual_dir = os.path.join(base, item)
            break
    except:
        continue

if actual_dir:
    print(f"\n📁 Found directory: {actual_dir}")
    print("\nContents:")
    for item in os.listdir(actual_dir):
        print(f"  {item}")
    
    # List all files recursively
    print("\n=== All files ===")
    for root, dirs, files in os.walk(actual_dir):
        level = root.replace(actual_dir, '').count(os.sep)
        indent = ' ' * 2 * level
        print(f"{indent}{os.path.basename(root)}/")
        subindent = ' ' * 2 * (level + 1)
        for file in files[:5]:  # Limit files shown per dir
            print(f"{subindent}{file}")
        if len(files) > 5:
            print(f"{subindent}... and {len(files) - 5} more files")
