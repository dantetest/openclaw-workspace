import os
import sys

# List the workspace directory
workspace = r"D:\workspace"
print("Contents of D:\\workspace:")
for item in os.listdir(workspace):
    print(f"  {item}")

# Try to find the actual directory name
for item in os.listdir(workspace):
    try:
        item.encode('gbk')
        if '竣工' in item:
            print(f"\nFound: {item}")
    except:
        pass
