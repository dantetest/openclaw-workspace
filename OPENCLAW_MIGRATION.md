# OpenClaw 迁移指南
> 从本地电脑迁移到公司服务器

---

## 迁移清单

### ✅ 需要迁移的文件

| 文件/目录 | 说明 | 大小参考 |
|----------|------|---------|
| `openclaw.json` | 主配置文件 | ~3KB |
| `agents/` | Agent会话数据 | 视情况 |
| `memory/` | 记忆文件 | 视情况 |
| `skills/` | 自定义技能 | 视情况 |
| `workspace/` | 工作区（代码/脚本） | 视情况 |
| `identity/` | 身份配置 | 小 |
| `extensions/` | 插件（含微信) | ~100MB+ |

### ⚠️ 需要重装的服务/依赖

| 依赖 | 安装命令 |
|------|---------|
| Node.js | 官网下载 LTS 版本 |
| OpenClaw | `npm install -g openclaw` |
| Python 包 | 见下方requirements.txt |

---

## Python依赖清单 (requirements.txt)

```
python-pptx>=1.0.0
pdfplumber>=0.11.0
ezdxf>=1.4.0
pandas>=2.0.0
openpyxl>=3.1.0
Pillow>=10.0.0
numpy>=1.24.0
```

---

## 详细迁移步骤

### Step 1: 本地电脑 - 打包配置

在本地电脑上执行：

```powershell
# 1. 复制配置文件到迁移目录
$BackupDir = "D:\openclaw_backup_$(Get-Date -Format 'yyyyMMdd')"
New-Item -ItemType Directory -Path $BackupDir -Force

# 2. 复制核心配置
Copy-Item "C:\Users\dante\.openclaw\openclaw.json" "$BackupDir\"

# 3. 复制工作区（最重要！）
Copy-Item "C:\Users\dante\.openclaw\workspace" "$BackupDir\" -Recurse -Force

# 4. 复制记忆文件
Copy-Item "C:\Users\dante\.openclaw\memory" "$BackupDir\" -Recurse -Force

# 5. 复制agents配置
Copy-Item "C:\Users\dante\.openclaw\agents" "$BackupDir\" -Recurse -Force

# 6. 复制skills（如果有自定义）
Copy-Item "C:\Users\dante\.openclaw\skills" "$BackupDir\" -Recurse -Force

# 7. 复制identity
Copy-Item "C:\Users\dante\.openclaw\identity" "$BackupDir\" -Recurse -Force

# 8. 复制extensions（含微信插件）
Copy-Item "C:\Users\dante\.openclaw\extensions" "$BackupDir\" -Recurse -Force

# 9. 导出Python依赖
pip freeze > "$BackupDir\requirements.txt"

# 10. 打包
Compress-Archive -Path "$BackupDir\*" -DestinationPath "D:\openclaw_migration.zip"

Write-Host "✅ 迁移包已生成: D:\openclaw_migration.zip"
```

### Step 2: 服务器 - 安装环境

在服务器上执行：

```bash
# 1. 安装 Node.js (18.x 或 20.x LTS)
# 从 https://nodejs.org 下载安装

# 2. 安装 OpenClaw
npm install -g openclaw

# 3. 验证安装
openclaw --version

# 4. 安装 Python (3.10+)
# 从 https://www.python.org 下载

# 5. 安装 Python 依赖
pip install -r requirements.txt
```

### Step 3: 服务器 - 恢复配置

```powershell
# 1. 解压迁移包
Expand-Archive -Path "D:\openclaw_migration.zip" -DestinationPath "C:\Users\YourServer\.openclaw"

# 2. 修改 openclaw.json 中的路径
# 将 "workspace": "C:\\Users\\dante\\.openclaw\\workspace"
# 改为服务器实际路径，如 "D:\\openclaw\\workspace"
```

### Step 4: 修改关键配置

编辑 `openclaw.json`：

```json
{
  "agents": {
    "defaults": {
      "workspace": "D:\\openclaw\\workspace"  // 改成服务器路径
    }
  },
  "gateway": {
    "port": 18789,
    "mode": "local",           // 改成 "network" 如果需要外网访问
    "bind": "loopback"         // 改成 "0.0.0.0" 如果需要外网访问
  }
}
```

---

## 迁移后验证

```bash
# 1. 启动 OpenClaw Gateway
openclaw gateway start

# 2. 检查状态
openclaw status

# 3. 检查Python依赖
python -c "import pptx, pdfplumber, ezdxf; print('✅ Python依赖正常')"

# 4. 测试运行脚本
python C:\Users\YourServer\.openclaw\workspace\dwg_reader.py
```

---

## 常见问题

### Q1: 迁移后记忆丢失？
**A:** 确保复制了 `memory/` 目录。OpenClaw 的记忆存储在两个地方：
- `memory/` - 日记和长期记忆
- `agents/main/sessions/` - 对话历史

### Q2: 微信插件失效？
**A:** 需要重新配置微信：
1. 复制 `extensions/openclaw-weixin/` 目录
2. 在 `openclaw.json` 中检查插件配置
3. 可能需要重新扫码登录

### Q3: API Key 需要改吗？
**A:** `openclaw.json` 中的 `MINIMAX_API_KEY` 是你自己的，直接复制即可。

### Q4: 服务器没有公网IP怎么办？
**A:** 
- 使用 Tailscale（OpenClaw 内置支持）
- 或使用内网穿透（如 frp、ngrok）

### Q5: 如何后台运行 OpenClaw？
**A:** 
```bash
# Windows 服务器
openclaw gateway start  # 前台运行

# 后台运行用 sc 命令创建服务
sc create OpenClaw binPath= "C:\path\to\openclaw.exe gateway start"

# 或使用 PM2 (Node.js)
npm install -g pm2
pm2 start openclaw -- gateway start
```

---

## 迁移检查清单

```
□ 打包本地 .openclaw 目录
□ 安装服务器 Node.js
□ 安装服务器 OpenClaw
□ 安装 Python 依赖
□ 恢复配置文件
□ 修改工作区路径
□ 启动并验证
□ 测试 AI 对话
□ 测试文件读取
□ 测试定时任务
□ 测试微信插件（如有）
```

---

## 重要提醒

1. **API Key** 是你自己的，直接复制有效
2. **微信插件** 需要重新授权
3. **文件路径** 必须修改为服务器实际路径
4. **防火墙** 需要开放 18789 端口（如果外网访问）
5. **定期备份** 迁移完成后建议设置自动备份

---

_文档由玉米AI生成 🌽_
