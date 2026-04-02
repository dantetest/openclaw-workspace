#!/usr/bin/env python3
"""
AI技术产业调研 PPT 生成器 - 使用 python-pptx
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pathlib import Path

# ========== 幻灯片内容 ==========

SLIDES = [
    {
        "title": "2025-2026 AI大模型技术产业调研",
        "subtitle": "最新技术趋势与中小企业商业化路径",
        "layout": "title"
    },
    {
        "title": "目录",
        "content": [
            "一、全球AI大模型技术最新进展",
            "二、国际大厂竞争格局",
            "三、中国AI产业动态",
            "四、AI Agent 智能体爆发",
            "五、中小企业商业化路径",
            "六、典型创业案例分析",
            "七、工具链与基础设施",
            "八、趋势预判与建议"
        ],
        "layout": "toc"
    },
    {
        "title": "一、全球AI大模型技术最新进展",
        "content": [
            "🔬 多模态融合",
            "  • GPT-4o/Gemini/Claude全面支持文本/图像/音频/视频",
            "  • 端到端原生多模态成为标配",
            "",
            "🧠 长上下文窗口",
            "  • 100K-1M token上下文已成主流",
            "  • 海量文档理解、长程推理能力突破",
            "",
            "⚡ 推理效率革命",
            "  • DeepSeek-R1等模型刷新推理效率",
            "  • 量化压缩技术使大模型本地部署成为可能",
            "",
            "🎯 专业领域优化",
            "  • 数学、代码、法律、医学等专业模型涌现",
            "  • 垂直领域微调成为差异化竞争点"
        ],
        "layout": "content"
    },
    {
        "title": "二、国际大厂竞争格局",
        "content": [
            "🇺🇸 OpenAI (ChatGPT/GPT-4o)",
            "  • GPT-4o原生多模态、实时语音交互",
            "  • Sora视频生成、Operator代理",
            "",
            "🇺🇸 Anthropic (Claude)",
            "  • Claude 3.5长上下文、数学推理领先",
            "  • 2026年：Claude可控制Mac/电脑操作",
            "",
            "🇺🇸 Google (Gemini)",
            "  • Gemini 2.0多模态原生架构",
            "  • 超级计算机集群TPU v5",
            "",
            "🇺🇸 Meta (Llama)",
            "  • Llama 3开源生态蓬勃发展",
            "  • 微软/AMD基于Llama商业化",
            "",
            "🇺🇸 xAI (Grok)",
            "  • Grok-2实时信息获取",
            "  • 最大GPU集群训练"
        ],
        "layout": "content"
    },
    {
        "title": "三、中国AI产业动态",
        "content": [
            "🏠 国内头部玩家",
            "  • 百度文心一言 → ERNIE 4.0 多模态",
            "  • 阿里通义千问 → Qwen2.5 开源生态",
            "  • 字节豆包 → 抖音/飞书深度集成",
            "  • 智谱ChatGLM → 国产开源标杆",
            "  • DeepSeek → 推理效率突破，性价比极高",
            "",
            "💰 资本动向",
            "  • 2025年AI领域融资超200亿美元",
            "  • 应用层创业公司获投最多",
            "",
            "🏭 产业落地",
            "  • 政务、金融、医疗、制造加速渗透",
            "  • 国产算力替代加速（华为昇腾）"
        ],
        "layout": "content"
    },
    {
        "title": "四、AI Agent 智能体爆发",
        "content": [
            "🤖 Agent = 大模型 + 工具 + 记忆 + 规划",
            "",
            "📰 2025-2026 关键里程碑",
            "  • Anthropic Claude Code：命令行编程Agent",
            "  • OpenAI Operator：自主操作电脑/浏览器",
            "  • 微软Copilot Studio：企业级Agent平台",
            "  • Cloudflare Workers AI：100x加速AI推理",
            "",
            "🏢 企业应用场景",
            "  • 自动化办公（RPA+AI）",
            "  • 智能客服（7x24零成本）",
            "  • 代码开发（GitHub Copilot）",
            "  • 数据分析（对话式BI）",
            "",
            "⚠️ 核心挑战",
            "  • 可靠性（80-90%自治率是生产瓶颈）",
            "  • 安全边界（自主决策的风险控制）"
        ],
        "layout": "content"
    },
    {
        "title": "五、中小企业商业化路径",
        "content": [
            "📌 路径一：API调用层（最轻量）",
            "  • 调用GPT-4/Claude/国产API",
            "  • 套壳应用：聊天机器人、内容生成工具",
            "  • 月成本：$500-5000 | 适合：验证PMF",
            "",
            "📌 路径二：垂直领域SaaS",
            "  • 行业Know-how + 大模型能力",
            "  • 法律/医疗/金融/教育垂直SaaS",
            "  • 月成本：$2000-20000 | 适合：产品PMF后",
            "",
            "📌 路径三：开源微调（差异化）",
            "  • 基于Llama/Qwen微调自有模型",
            "  • 数据壁垒 + 领域专业知识",
            "  • 月成本：$5000-50000 | 适合：有数据积累",
            "",
            "📌 路径四：Agent产品（高壁垒）",
            "  • 端到端自动化工作流",
            "  • 替代人工、提升效率10x+",
            "  • 月成本：$10000+ | 适合：技术实力强"
        ],
        "layout": "content"
    },
    {
        "title": "六、典型创业案例分析",
        "content": [
            "📚 案例1：AI法律助手（Harvey AI）",
            "  • 垂直领域：法律合同分析/检索",
            "  • 商业模式：企业SaaS订阅，年 ARR 1亿+美元",
            "  • 核心壁垒：法律语料微调 + 用户数据飞轮",
            "",
            "📊 案例2：AI编程助手（Cursor/GitHub Copilot）",
            "  • 垂直领域：代码补全/重构/Bug修复",
            "  • 商业模式：个人$20/月，企业$39/人/月",
            "  • 核心壁垒：IDE集成 + 开发者生态",
            "",
            "🎓 案例3：AI教育（Khanmigo/Duolingo）",
            "  • 垂直领域：个性化AI辅导",
            "  • 商业模式：B2C订阅 / B2B学校授权",
            "  • 核心壁垒：教育学原理 + AI结合",
            "",
            "🏥 案例4：AI医疗（Abridge/微软Nuance）",
            "  • 垂直领域：医疗记录语音转写",
            "  • 商业模式：医院SaaS，年收入数亿美元",
            "  • 核心壁垒：HIPAA合规 + 医疗术语"
        ],
        "layout": "content"
    },
    {
        "title": "七、工具链与基础设施",
        "content": [
            "🔧 模型训练/微调",
            "  • Hugging Face：开源模型生态",
            "  • Weights & Biases：训练监控",
            "  • LangSmith：LLM应用调试",
            "",
            "☁️ 推理部署",
            "  • 云端：AWS SageMaker / Azure AI / 阿里云PAI",
            "  • 本地：Ollama / LM Studio / vLLM",
            "  • 边缘：Cloudflare Workers AI",
            "",
            "📊 应用框架",
            "  • LangChain / LlamaIndex：RAG应用",
            "  • CrewAI / AutoGen：多Agent协作",
            "  • Dify / FastGPT：可视化编排",
            "",
            "💡 开发平台",
            "  • Cursor / Copilot：AI代码开发",
            "  • Replit Agent：AI原生IDE"
        ],
        "layout": "content"
    },
    {
        "title": "八、趋势预判与建议",
        "content": [
            "🔮 2026-2027 关键趋势",
            "  • Agent从「工具」变成「同事」",
            "  • 多模态原生渗透所有应用",
            "  • 开源模型性能逼近闭源",
            "  • 推理成本持续下降（10x/年的摩尔定律）",
            "",
            "💡 给中小企业的建议",
            "  1. 先用API验证PMF，不要过早自研",
            "  2. 数据壁垒 > 模型壁垒",
            "  3. 垂直深耕 > 泛化平台",
            "  4. Agent产品化是差异化关键",
            "  5. 关注合规（数据安全/版权）",
            "",
            "⚡ 立即可行动项",
            "  • 用GPT-4o/Claude做最小可行产品",
            "  • 3个月内验证付费意愿",
            "  • 6个月内积累数据壁垒"
        ],
        "layout": "content"
    },
    {
        "title": "谢谢观看",
        "subtitle": "Q & A",
        "content": [
            "📧 联系我们获取完整报告",
            "🔗 相关资源：",
            "  • Hugging Face: huggingface.co",
            "  • AI News: venturebeat.com/category/ai",
            "  • 行业报告: similarweb.com"
        ],
        "layout": "end"
    }
]


def hex_rgb(hex_str):
    """将hex字符串转为RGBColor"""
    return RGBColor.from_string(hex_str)


def add_title_text(slide, text, top, font_size=44, bold=True, color_hex="1F4E79"):
    """添加标题文本框"""
    left = Inches(0.5)
    width = Inches(12.33)
    height = Inches(0.8)

    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = hex_rgb(color_hex)
    p.alignment = PP_ALIGN.CENTER
    return txBox


def add_content_text(slide, lines, top):
    """添加内容文本框"""
    left = Inches(0.5)
    width = Inches(12.33)
    height = Inches(6.0)

    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True

    emoji_headers = ["🔬", "🧠", "⚡", "🎯", "🇺🇸", "🏠", "💰", "🏭", "🤖", "📰", "🏢", "⚠️", "📌", "💡", "🔮", "🔧", "☁️", "📊", "📚", "🎓", "🏥", "📌", "🤖"]

    for i, line in enumerate(lines):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()

        p.text = line

        if line.startswith("  "):
            p.level = 1
            p.font.size = Pt(13)
            p.font.color.rgb = hex_rgb("444444")
        elif line == "":
            p.text = ""
            p.font.size = Pt(6)
        elif any(line.startswith(e) for e in emoji_headers):
            p.font.size = Pt(16)
            p.font.bold = True
            p.font.color.rgb = hex_rgb("4472C4")
        else:
            p.font.size = Pt(14)
            p.font.color.rgb = hex_rgb("333333")

        p.font.name = "Microsoft YaHei"

    return txBox


def create_presentation():
    """创建PPT"""
    prs = Presentation()
    prs.slide_width = Inches(13.33)
    prs.slide_height = Inches(7.5)

    blank_layout = prs.slide_layouts[6]  # 空白布局

    for idx, slide_data in enumerate(SLIDES):
        slide = prs.slides.add_slide(blank_layout)

        # 白色背景
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = hex_rgb("FFFFFF")
        bg.line.fill.background()

        layout = slide_data.get("layout", "content")

        if layout == "title":
            add_title_text(slide, slide_data["title"], Inches(2.5), 44)
            if "subtitle" in slide_data:
                add_title_text(slide, slide_data["subtitle"], Inches(3.8), 24, False, "4472C4")
            txBox = slide.shapes.add_textbox(Inches(0.5), Inches(6.2), Inches(12), Inches(0.5))
            tf = txBox.text_frame
            p = tf.paragraphs[0]
            p.text = "调研时间：2026年3月 | 数据来源：公开研报与行业动态"
            p.font.size = Pt(12)
            p.font.color.rgb = hex_rgb("888888")
            p.alignment = PP_ALIGN.CENTER

        elif layout == "toc":
            add_title_text(slide, "目录", Inches(0.3), 36)
            add_content_text(slide, slide_data["content"], Inches(1.2))

        elif layout == "end":
            add_title_text(slide, slide_data["title"], Inches(2.5), 44)
            if "subtitle" in slide_data:
                add_title_text(slide, slide_data["subtitle"], Inches(3.5), 28, False, "4472C4")
            add_content_text(slide, slide_data["content"], Inches(4.8))

        else:
            add_title_text(slide, slide_data["title"], Inches(0.2), 32)
            if "content" in slide_data:
                add_content_text(slide, slide_data["content"], Inches(1.1))

        # 页码
        page_num = slide.shapes.add_textbox(Inches(12.0), Inches(7.0), Inches(1.0), Inches(0.3))
        tf = page_num.text_frame
        p = tf.paragraphs[0]
        p.text = f"{idx + 1} / {len(SLIDES)}"
        p.font.size = Pt(10)
        p.font.color.rgb = hex_rgb("888888")
        p.alignment = PP_ALIGN.RIGHT

    return prs


if __name__ == "__main__":
    output_dir = Path(__file__).parent
    output_file = output_dir / "AI技术产业调研_2026.pptx"

    print("正在生成PPT...")
    prs = create_presentation()
    prs.save(str(output_file))

    print(f"✅ PPT已生成: {output_file}")
    print(f"   共 {len(SLIDES)} 页幻灯片")
