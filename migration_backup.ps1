# OpenClaw 快速迁移脚本
# 用法: 右键用 PowerShell 运行

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  OpenClaw 迁移包生成工具" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 源目录
$SourceDir = "C:\Users\dante\.openclaw"
# 备份目标
$Date = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupDir = "D:\openclaw_backup_$Date"
$ZipFile = "D:\openclaw_migration_$Date.zip"

Write-Host "[1/6] 创建备份目录: $BackupDir" -ForegroundColor Yellow
New-Item -ItemType Directory -Path $BackupDir -Force | Out-Null

Write-Host "[2/6] 复制配置文件..." -ForegroundColor Yellow
Copy-Item "$SourceDir\openclaw.json" "$BackupDir\" -Force
Copy-Item "$SourceDir\openclaw.json.bak*" "$BackupDir\" -Force -ErrorAction SilentlyContinue

Write-Host "[3/6] 复制工作区 (workspace)..." -ForegroundColor Yellow
Copy-Item "$SourceDir\workspace" "$BackupDir\" -Recurse -Force

Write-Host "[4/6] 复制记忆文件 (memory)..." -ForegroundColor Yellow
Copy-Item "$SourceDir\memory" "$BackupDir\" -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "[5/6] 复制 agents 和 skills..." -ForegroundColor Yellow
Copy-Item "$SourceDir\agents" "$BackupDir\" -Recurse -Force -ErrorAction SilentlyContinue
Copy-Item "$SourceDir\skills" "$BackupDir\" -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "[6/6] 打包并导出 Python 依赖..." -ForegroundColor Yellow
pip freeze | Out-File "$BackupDir\requirements.txt" -Encoding UTF8

# 打包
Write-Host ""
Write-Host "[打包中...]" -ForegroundColor Yellow
Compress-Archive -Path "$BackupDir\*" -DestinationPath "$ZipFile" -Force

# 计算大小
$ZipSize = (Get-Item $ZipFile).Length / 1MB
$BackupSize = (Get-ChildItem $BackupDir -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  ✅ 迁移包生成完成！" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "📦 压缩包: $ZipFile" -ForegroundColor Cyan
Write-Host "   大小: $([math]::Round($ZipSize, 2)) MB" -ForegroundColor Gray
Write-Host ""
Write-Host "📁 备份目录: $BackupDir" -ForegroundColor Cyan
Write-Host "   大小: $([math]::Round($BackupSize, 2)) MB" -ForegroundColor Gray
Write-Host ""
Write-Host "📋 包含内容:" -ForegroundColor Yellow
Get-ChildItem $BackupDir -Recurse -Depth 1 | ForEach-Object {
    $size = if ($_.PSIsContainer) { "目录" } else { "$([math]::Round($_.Length/1KB, 1)) KB" }
    Write-Host "   $($_.Name) ($size)" -ForegroundColor Gray
}
Write-Host ""
Write-Host "🚀 下一步: 将 ZipFile 复制到服务器并解压" -ForegroundColor Magenta
Write-Host ""
