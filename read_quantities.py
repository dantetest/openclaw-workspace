import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

def read_xlsx(filepath):
    """读取xlsx文件内容"""
    print(f"\n{'='*60}")
    print(f"📊 Excel: {Path(filepath).name}")
    print('='*60)
    
    try:
        with zipfile.ZipFile(filepath, 'r') as z:
            # 读取共享字符串
            shared_strings = []
            if 'xl/sharedStrings.xml' in z.namelist():
                with z.open('xl/sharedStrings.xml') as f:
                    tree = ET.parse(f)
                    root = tree.getroot()
                    ns = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
                    for si in root.findall('ns:si', ns):
                        texts = si.findall('.//ns:t', ns)
                        shared_strings.append(''.join(t.text or '' for t in texts))
            
            # 读取sheet1
            with z.open('xl/worksheets/sheet1.xml') as f:
                tree = ET.parse(f)
                root = tree.getroot()
                ns = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
                
                rows_data = []
                for row in root.findall('.//ns:row', ns):
                    row_cells = []
                    for cell in row.findall('ns:c', ns):
                        t = cell.get('t', '')
                        v = cell.find('ns:v', ns)
                        if v is not None and v.text is not None:
                            if t == 's':
                                idx = int(v.text)
                                row_cells.append(shared_strings[idx] if idx < len(shared_strings) else '')
                            else:
                                row_cells.append(v.text)
                        else:
                            row_cells.append('')
                    rows_data.append(row_cells)
                
                # 打印前20行
                for i, row in enumerate(rows_data[:25]):
                    if any(cell.strip() for cell in row):  # 只打印非空行
                        print(' | '.join(str(c)[:20].ljust(20) for c in row[:8]))
                
                return rows_data
    except Exception as e:
        print(f"Error: {e}")
        return []

# 读取Excel文件
base = Path(r"D:\workspace\竣工图\竣工图")

excel_files = [
    base / "工程量清单汇总.xlsx",
    base / "竣工工程量清单汇总.xlsx",
]

for f in excel_files:
    if f.exists():
        read_xlsx(f)
