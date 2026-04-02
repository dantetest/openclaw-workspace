import os

base = r"D:\workspace\竣工图"

# Find actual directory with 竣工
actual_dir = None
for item in os.listdir(base):
    if '竣工' in item:
        actual_dir = os.path.join(base, item)
        break

if actual_dir:
    print(f"Found: {actual_dir}\n")
    
    # List top level
    for item in os.listdir(actual_dir):
        full = os.path.join(actual_dir, item)
        if os.path.isdir(full):
            count = len(os.listdir(full))
            print(f"  [DIR]  {item} ({count} items)")
        else:
            print(f"  [FILE] {item}")
    
    # Walk through
    print("\n=== File listing ===")
    for root, dirs, files in os.walk(actual_dir):
        # Show relative path
        rel = os.path.relpath(root, actual_dir)
        if rel == '.':
            rel = '(root)'
        print(f"\n📁 {rel}")
        for f in files[:10]:
            print(f"   - {f}")
        if len(files) > 10:
            print(f"   ... and {len(files)-10} more")
else:
    print("Directory not found")
