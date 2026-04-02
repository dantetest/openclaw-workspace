import pdfplumber
from pathlib import Path

base = Path(r"D:\workspace\竣工图\竣工图")

# Sample PDFs from different categories
sample_pdfs = [
    # 涵洞
    base / "第3分册-第5子分册-第1小册（涵洞竣工图）" / "明涵工程数量表.pdf",
    base / "第3分册-第5子分册-第1小册（涵洞竣工图）" / "暗涵工程数量表.pdf",
    # 路基路面
    base / "第3分册-第4子分册（路基，路面竣工图）" / "挡土墙工程数量表.pdf",
    base / "第3分册-第4子分册（路基，路面竣工图）" / "护坡工程数量表.pdf",
    # 纵断面
    base / "第3分册-第3子分册（纵段面竣工图）" / "每公里路基土石方工程数量表.pdf",
    base / "第3分册-第3子分册（纵段面竣工图）" / "低填浅挖路基工程数量表.pdf",
]

for pdf_path in sample_pdfs:
    if pdf_path.exists():
        print(f"\n{'='*70}")
        print(f"📄 {pdf_path.name}")
        print('='*70)
        try:
            with pdfplumber.open(pdf_path) as pdf:
                print(f"页数: {len(pdf.pages)}")
                for i, page in enumerate(pdf.pages[:3]):  # 只读前3页
                    print(f"\n--- 第{i+1}页 ---")
                    text = page.extract_text()
                    if text:
                        # 打印前60行
                        lines = text.split('\n')
                        for j, line in enumerate(lines[:60]):
                            if line.strip():
                                print(f"  {line[:100]}")
                    else:
                        print("  (无文字内容)")
                    
                    tables = page.extract_tables()
                    if tables:
                        print(f"\n  发现 {len(tables)} 个表格:")
                        for t_idx, table in enumerate(tables[:2]):
                            print(f"  表格{t_idx+1}:")
                            for row in table[:5]:
                                print(f"    {row}")
        except Exception as e:
            print(f"  Error: {e}")
