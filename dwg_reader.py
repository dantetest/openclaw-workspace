#!/usr/bin/env python3
"""
DWG工程图纸读取器 - 使用ezdxf库
功能：提取文字、标注、图层信息、几何数据
"""

import ezdxf
from ezdxf import colors
from pathlib import Path
import re
import json

# ========== 配置 ==========

class DWGReaderConfig:
    """DWG读取配置"""
    
    # 文字编码（中文CAD常用）
    ENCODING = 'utf-8'
    
    # 要提取的图层（为空则提取所有）
    LAYER_FILTER = [
        'TEXT', 'MTEXT', '标注', '文字', '图框',
        'DIMS', 'DIM', 'TEXT_ENG', 'TXT',
        'SHEET', 'TITLE', 'BORDER'
    ]
    
    # 要忽略的图层
    LAYER_IGNORE = [
        'DEFPOINTS', '0', 'OFF',
        'HIDDEN', 'PHANTOM', 'CENTER'
    ]
    
    # 几何精度（小数位数）
    GEOMETRY_PRECISION = 3
    
    # 最小文字长度
    MIN_TEXT_LENGTH = 1
    
    # 提取实体类型
    ENTITY_TYPES = [
        'TEXT', 'MTEXT',           # 单行/多行文字
        'LINE', 'LWPOLYLINE',      # 直线/多段线
        'CIRCLE', 'ARC',           # 圆/圆弧
        'INSERT',                  # 块引用
        'DIMENSION',               # 标注
        'HATCH',                   # 填充
    ]


class DWGReader:
    """DWG图纸读取器"""
    
    def __init__(self, config=None):
        self.config = config or DWGReaderConfig()
        self.doc = None
        self.filename = None
        self.text_entities = []
        self.geometric_entities = []
        self.blocks = {}
        self.layers = {}
    
    def open(self, filepath):
        """打开DWG文件"""
        self.filename = Path(filepath).name
        print(f"📂 打开: {self.filename}")
        
        try:
            # 尝试不同编码打开
            self.doc = ezdxf.readfile(str(filepath))
            print(f"   版本: {self.doc.dxfversion}")
            print(f"   编码: {self.doc.encoding if hasattr(self.doc, 'encoding') else 'UTF-8'}")
            return True
        except Exception as e:
            print(f"   ❌ 打开失败: {e}")
            return False
    
    def extract_layers(self):
        """提取图层信息"""
        if not self.doc:
            return
        
        print("\n📋 图层信息:")
        for layer in self.doc.layers:
            name = layer.dxf.name
            if name not in self.config.LAYER_IGNORE:
                self.layers[name] = {
                    'name': name,
                    'color': str(layer.dxf.color) if hasattr(layer.dxf, 'color') else None,
                    'lineweight': layer.dxf.lineweight if hasattr(layer.dxf, 'lineweight') else None,
                    'linetype': layer.dxf.linetype if hasattr(layer.dxf, 'linetype') else None,
                }
        
        # 显示前20个图层
        for i, (name, info) in enumerate(list(self.layers.items())[:20]):
            color = info.get('color', '?')
            print(f"   {name} (颜色:{color})")
        
        if len(self.layers) > 20:
            print(f"   ... 还有 {len(self.layers) - 20} 个图层")
    
    def extract_text(self):
        """提取文字实体"""
        if not self.doc:
            return []
        
        print("\n📝 提取文字:")
        self.text_entities = []
        
        msp = self.doc.modelspace()
        
        for entity in msp:
            if entity.dxftype() not in ['TEXT', 'MTEXT']:
                continue
            
            # 获取文字内容
            if entity.dxftype() == 'TEXT':
                text = entity.text
            else:  # MTEXT
                text = entity.text
            
            # 过滤
            if not text or len(text.strip()) < self.config.MIN_TEXT_LENGTH:
                continue
            
            # 获取位置
            try:
                if entity.dxftype() == 'TEXT':
                    location = entity.dxf.insert
                else:
                    location = entity.dxf.insert
            except:
                location = (0, 0, 0)
            
            # 获取图层
            layer = entity.dxf.layer
            
            # 创建记录
            text_record = {
                'type': entity.dxftype(),
                'text': text.strip(),
                'layer': layer,
                'location': {
                    'x': round(location[0], 3) if location else 0,
                    'y': round(location[1], 3) if location else 0,
                    'z': round(location[2], 3) if len(location) > 2 else 0,
                },
                'height': entity.dxf.height if hasattr(entity.dxf, 'height') else None,
                'angle': entity.dxf.rotation if hasattr(entity.dxf, 'rotation') else 0,
            }
            
            self.text_entities.append(text_record)
        
        # 按Y坐标排序（从上到下）
        self.text_entities.sort(key=lambda x: -x['location']['y'])
        
        # 显示前30条
        for i, t in enumerate(self.text_entities[:30]):
            layer_tag = f"[{t['layer']}]" if t['layer'] != '0' else ''
            print(f"   {t['type']} {layer_tag} {t['location']['x']:.1f},{t['location']['y']:.1f}: {t['text'][:50]}")
        
        print(f"   ... 共 {len(self.text_entities)} 条文字")
        
        return self.text_entities
    
    def extract_dimensions(self):
        """提取标注"""
        if not self.doc:
            return []
        
        print("\n📏 提取标注:")
        dims = []
        
        msp = self.doc.modelspace()
        
        for entity in msp:
            if entity.dxftype() != 'DIMENSION':
                continue
            
            try:
                # 尝试获取标注文字
                dim_text = entity.dxf.text if hasattr(entity.dxf, 'text') else ''
                
                # 获取标注位置
                if hasattr(entity.dxf, 'defpoint'):
                    loc = entity.dxf.defpoint
                elif hasattr(entity.dxf, 'insert'):
                    loc = entity.dxf.insert
                else:
                    loc = (0, 0, 0)
                
                dim_record = {
                    'type': 'DIMENSION',
                    'text': str(dim_text),
                    'layer': entity.dxf.layer,
                    'location': {
                        'x': round(loc[0], 3) if loc else 0,
                        'y': round(loc[1], 3) if loc else 0,
                    },
                }
                dims.append(dim_record)
                
            except Exception as e:
                continue
        
        for d in dims[:20]:
            print(f"   [{d['layer']}] {d['text']}")
        
        print(f"   ... 共 {len(dims)} 个标注")
        
        return dims
    
    def extract_geometry(self):
        """提取几何数据（直线、多段线等）"""
        if not self.doc:
            return []
        
        print("\n📐 提取几何数据:")
        geometry = []
        
        msp = self.doc.modelspace()
        
        for entity in msp:
            etype = entity.dxftype()
            
            if etype == 'LINE':
                try:
                    start = entity.dxf.start
                    end = entity.dxf.end
                    geometry.append({
                        'type': 'LINE',
                        'layer': entity.dxf.layer,
                        'start': (round(start[0], 3), round(start[1], 3)),
                        'end': (round(end[0], 3), round(end[1], 3)),
                        'length': round(((start[0]-end[0])**2 + (start[1]-end[1])**2)**0.5, 3),
                    })
                except:
                    pass
            
            elif etype == 'LWPOLYLINE':
                try:
                    points = [(round(p[0], 3), round(p[1], 3)) for p in entity.get_points()]
                    geometry.append({
                        'type': 'LWPOLYLINE',
                        'layer': entity.dxf.layer,
                        'points': points,
                        'point_count': len(points),
                    })
                except:
                    pass
            
            elif etype == 'CIRCLE':
                try:
                    center = entity.dxf.center
                    radius = entity.dxf.radius
                    geometry.append({
                        'type': 'CIRCLE',
                        'layer': entity.dxf.layer,
                        'center': (round(center[0], 3), round(center[1], 3)),
                        'radius': round(radius, 3),
                    })
                except:
                    pass
        
        # 统计
        type_counts = {}
        for g in geometry:
            t = g['type']
            type_counts[t] = type_counts.get(t, 0) + 1
        
        for t, count in type_counts.items():
            print(f"   {t}: {count} 个")
        
        return geometry
    
    def extract_blocks(self):
        """提取块引用"""
        if not self.doc:
            return {}
        
        print("\n🧱 提取块引用:")
        blocks = {}
        
        msp = self.doc.modelspace()
        
        for entity in msp:
            if entity.dxftype() == 'INSERT':
                try:
                    block_name = entity.dxf.name
                    location = entity.dxf.insert
                    
                    if block_name not in blocks:
                        blocks[block_name] = []
                    
                    blocks[block_name].append({
                        'location': (round(location[0], 3), round(location[1], 3)),
                        'scale': entity.dxf.xscale if hasattr(entity.dxf, 'xscale') else 1,
                        'rotation': entity.dxf.rotation if hasattr(entity.dxf, 'rotation') else 0,
                    })
                except:
                    pass
        
        for block_name, instances in list(blocks.items())[:10]:
            print(f"   {block_name}: {len(instances)} 个")
        
        if len(blocks) > 10:
            print(f"   ... 还有 {len(blocks) - 10} 种块")
        
        self.blocks = blocks
        return blocks
    
    def extract_pile_numbers(self):
        """专门提取桩号（工程图纸特征）"""
        text = self.extract_text()
        
        print("\n🔢 提取桩号:")
        pile_numbers = []
        
        # 桩号模式: K数字+数字 或 K数字+K数字
        pile_pattern = re.compile(r'K(\d+)\+(\d+(?:\.\d+)?)')
        range_pattern = re.compile(r'K(\d+)\+(\d+(?:\.\d+)?)\s*[～~]\s*K(\d+)\+(\d+(?:\.\d+)?)')
        
        for t in text:
            content = t['text']
            
            # 匹配桩号区间
            for match in range_pattern.finditer(content):
                start_k = int(match.group(1))
                start_m = float(match.group(2))
                end_k = int(match.group(3))
                end_m = float(match.group(4))
                pile_numbers.append({
                    'type': 'range',
                    'start': f"K{start_k}+{start_m}",
                    'end': f"K{end_k}+{end_m}",
                    'start_km': start_k + start_m / 1000,
                    'end_km': end_k + end_m / 1000,
                })
            
            # 匹配单个桩号
            for match in pile_pattern.finditer(content):
                k = int(match.group(1))
                m = float(match.group(2))
                pile_numbers.append({
                    'type': 'single',
                    'value': f"K{k}+{m}",
                    'km': k + m / 1000,
                })
        
        # 去重
        seen = set()
        unique_piles = []
        for p in pile_numbers:
            key = p.get('value', p.get('start', ''))
            if key not in seen:
                seen.add(key)
                unique_piles.append(p)
        
        # 按里程排序
        unique_piles.sort(key=lambda x: x.get('km', 0))
        
        print(f"   找到 {len(unique_piles)} 个桩号")
        for p in unique_piles[:15]:
            if p['type'] == 'range':
                print(f"   {p['start']} ~ {p['end']}")
            else:
                print(f"   {p['value']}")
        
        return unique_piles
    
    def extract_quantities(self):
        """提取工程量数据（数值+单位）"""
        text = self.extract_text()
        
        print("\n📊 提取工程量:")
        quantities = []
        
        # 工程量模式: 数字 + 单位
        qty_patterns = [
            (r'(\d+\.?\d*)\s*(?:m³|m3|立方米)', 'volume'),
            (r'(\d+\.?\d*)\s*(?:m²|m2|平方米)', 'area'),
            (r'(\d+\.?\d*)\s*(?:m|米|公里)', 'length'),
            (r'(\d+\.?\d*)\s*(?:kg|千克|吨)', 'weight'),
            (r'(\d+\.?\d*)\s*(?:个|座|孔|棵|株)', 'count'),
        ]
        
        for t in text:
            content = t['text']
            
            for pattern, qtype in qty_patterns:
                for match in re.finditer(pattern, content):
                    value = float(match.group(1))
                    quantities.append({
                        'type': qtype,
                        'value': value,
                        'unit': match.group(0).replace(str(value), '').strip(),
                        'source_text': content[:100],
                        'location': t['location'],
                    })
        
        # 按类型统计
        type_counts = {}
        for q in quantities:
            t = q['type']
            type_counts[t] = type_counts.get(t, 0) + 1
        
        for t, count in type_counts.items():
            print(f"   {t}: {count} 个")
        
        return quantities
    
    def export_json(self, output_path):
        """导出为JSON"""
        data = {
            'filename': self.filename,
            'layers': self.layers,
            'text_entities': self.text_entities,
            'blocks': self.blocks,
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"\n✅ 已导出JSON: {output_path}")
        
        return data
    
    def full_extract(self, filepath):
        """完整提取流程"""
        if not self.open(filepath):
            return None
        
        self.extract_layers()
        self.extract_text()
        self.extract_dimensions()
        self.extract_geometry()
        self.extract_blocks()
        self.extract_pile_numbers()
        self.extract_quantities()
        
        return {
            'text_count': len(self.text_entities),
            'layer_count': len(self.layers),
            'block_count': sum(len(v) for v in self.blocks.values()),
        }


def batch_process_dwg(folder_path, output_folder=None):
    """批量处理文件夹下的所有DWG文件"""
    folder = Path(folder_path)
    
    if output_folder:
        output = Path(output_folder)
        output.mkdir(parents=True, exist_ok=True)
    else:
        output = folder / 'extracted'
        output.mkdir(parents=True, exist_ok=True)
    
    dwg_files = list(folder.glob("**/*.dwg"))
    
    if not dwg_files:
        print(f"❌ 未找到DWG文件: {folder}")
        return
    
    print(f"📂 找到 {len(dwg_files)} 个DWG文件")
    
    results = []
    
    for dwg_file in dwg_files:
        print("\n" + "="*60)
        
        reader = DWGReader()
        result = reader.full_extract(dwg_file)
        
        if result:
            # 导出JSON
            json_path = output / f"{dwg_file.stem}_extracted.json"
            reader.export_json(json_path)
            results.append({
                'file': dwg_file.name,
                'result': result,
                'json_path': str(json_path)
            })
    
    print("\n" + "="*60)
    print(f"✅ 批量处理完成！共 {len(results)} 个文件")
    
    return results


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
        reader = DWGReader()
        reader.full_extract(filepath)
    else:
        print("用法: python dwg_reader.py <dwg文件路径>")
        print("   或: python dwg_reader.py <文件夹路径>  # 批量处理")
