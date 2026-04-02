import ezdxf
from pathlib import Path

# Find DWG files
base = Path(r"D:\workspace\竣工图\竣工图")

print("=== DWG文件列表 ===")
dwg_files = list(base.glob("**/*.dwg"))
print(f"找到 {len(dwg_files)} 个DWG文件\n")

for f in dwg_files[:5]:
    print(f"  {f.parent.name}/{f.name}")

print("\n=== 尝试读取第一个DWG ===")
if dwg_files:
    test_file = dwg_files[0]
    print(f"\n文件: {test_file}")
    print(f"大小: {test_file.stat().st_size / 1024:.1f} KB")
    
    try:
        doc = ezdxf.readfile(str(test_file))
        print(f"DWG版本: {doc.dxfversion}")
        print(f"图层数量: {len(doc.layers)}")
        print(f"图层列表: {[l.dxf.name for l in doc.layers][:10]}")
        
        msp = doc.modelspace()
        print(f"\n模型空间实体数量: {len(msp)}")
        
        # 统计实体类型
        entity_types = {}
        for entity in msp:
            etype = entity.dxftype()
            entity_types[etype] = entity_types.get(etype, 0) + 1
        
        print("\n实体类型统计:")
        for etype, count in sorted(entity_types.items(), key=lambda x: -x[1])[:15]:
            print(f"  {etype}: {count}")
        
        # 提取文字
        print("\n=== 提取的文字内容（前50条）===")
        texts = []
        for entity in msp:
            if entity.dxftype in ['TEXT', 'MTEXT']:
                text = entity.text if entity.dxftype == 'TEXT' else entity.text
                if text and len(text) > 1:
                    texts.append(text)
        
        for t in texts[:50]:
            print(f"  {t[:80]}")
        
        print(f"\n共提取文字: {len(texts)} 条")
        
    except Exception as e:
        print(f"读取失败: {e}")
        import traceback
        traceback.print_exc()
