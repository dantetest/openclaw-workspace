$outDir = "C:\Users\dante\.openclaw\workspace\daily_reports"
$dateStr = Get-Date -Format "yyyy-MM-dd"
$outFile = Join-Path $outDir "$dateStr.md"
if (-not (Test-Path $outDir)) { New-Item -Path $outDir -ItemType Directory -Force | Out-Null }
$df = Get-Date -Format "yyyy年MM月dd日 HH:mm"
$ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$lines = New-Object System.Collections.ArrayList
$null = $lines.Add("# AI 资讯日报 - " + $df)
$null = $lines.Add("")
$null = $lines.Add("> 由玉米AI自动生成 | " + $ts)
$null = $lines.Add("")
$null = $lines.Add("## 今日AI行业动态")
$null = $lines.Add("")
$null = $lines.Add("（自动生成中...）")
$null = $lines.Add("")
$null = $lines.Add("---")
$null = $lines.Add("")
$null = $lines.Add("## 行业痛点与AI解决方案")
$null = $lines.Add("")
$null = $lines.Add("### 制造业")
$null = $lines.Add("[痛点] 设备预测性维护不足、能耗管理粗放、质量检测依赖人工")
$null = $lines.Add("[AI方案] 计算机视觉质检、预测性维护模型、能耗优化AI")
$null = $lines.Add("")
$null = $lines.Add("### 政务服务")
$null = $lines.Add("[痛点] 公文写作效率低、审批流程繁琐")
$null = $lines.Add("[AI方案] 智能公文写作、自动化审批")
$null = $lines.Add("")
$null = $lines.Add("### 农业/粮储")
$null = $lines.Add("[痛点] 粮库安全监管难、病虫害预警滞后")
$null = $lines.Add("[AI方案] AI视觉监控、环境传感器+AI预警")
$null = $lines.Add("")
$null = $lines.Add("### 教育")
$null = $lines.Add("[痛点] 个性化教学难、作业批改繁重")
$null = $lines.Add("[AI方案] 自适应学习系统、AI批改")
$null = $lines.Add("")
$null = $lines.Add("### 医疗")
$null = $lines.Add("[痛点] 影像诊断依赖经验、病例数据孤岛")
$null = $lines.Add("[AI方案] AI辅助诊断、知识图谱、RAG")
$null = $lines.Add("")
$null = $lines.Add("### 金融")
$null = $lines.Add("[痛点] 风控滞后、文档处理效率低")
$null = $lines.Add("[AI方案] 智能风控、RPA+文档自动化")
$null = $lines.Add("")
$null = $lines.Add("---")
$null = $lines.Add("玉米AI | 每天早上10点自动生成")

$content = $lines -join [Environment]::NewLine
$content | Out-File -FilePath $outFile -Encoding UTF8
Write-Output "Report saved:"
Write-Output $outFile