# Sales Agent - 销售客服机器人

> 自动回复 + 意向追踪 + 成交漏斗管理

## 📦 安装

复制到 OpenClaw workspace skills 目录：

```
C:\Users\dante\.openclaw\workspace\skills\sales-agent\
```

## 🔧 OpenClaw 接入配置

在 `openclaw.json` 中为微信渠道添加这个 skill：

```json
{
  "channels": {
    "openclaw-weixin": {
      "enabled": true,
      "config": {}
    }
  },
  "agents": {
    "weixin-sales": {
      "model": "minimax/MiniMax-M2.7",
      "workspace": "C:\\Users\\dante\\.openclaw\\workspace\\agents\\weixin-sales",
      "systemPrompt": "你是销售客服助手。收到客户消息后调用 sales-agent 的 handle_customer_message 处理。"
    }
  }
}
```

## 🚀 快速使用

### Node.js 调用

```javascript
const { handle_customer_message, get_customer, get_hot_leads } = require('./agent');

// 处理一条客户消息
const result = await handle_customer_message('wx_zhangsan', 'AI客服多少钱？');
console.log(result);
// {
//   intent: 'price_inquiry',
//   score: 25,
//   level: 'cold',
//   reply: '感谢您的咨询！我们的AI客服机器人套餐有三个版本...',
//   should_notify_sales: false,
//   score_delta: 15
// }

// 查看高意向客户
const hotLeads = get_hot_leads();
console.log(hotLeads);

// 查看指定客户
const customer = get_customer('wx_zhangsan');
console.log(customer);
```

### OpenClaw Skill 调用

在 skill 配置后，OpenClaw 会自动识别以下工具：

```
classify_intent(message, context?)  → 意图识别
score_lead(customer_id, message, context?)  → 意向评分
auto_reply(intent, customer_id, context?)  → 生成自动回复
update_crm(customer_id, data)  → 更新客户记录
get_customer(customer_id)  → 读取客户信息
notify_sales(customer_id, message)  → 通知销售负责人
```

## 📊 CRM 数据文件

CRM 数据存储在 `crm.json`，示例：

```json
{
  "wx_zhangsan": {
    "customer_id": "wx_zhangsan",
    "score": 72,
    "level": "warm",
    "products_asked": ["AI客服机器人"],
    "intent_history": [
      { "time": "2026-04-01T10:00:00Z", "intent": "general", "message": "你们有什么产品？", "score_delta": 0 }
    ],
    "conversation_summary": "客户对AI客服感兴趣，想了解价格",
    "last_contact": "2026-04-03T10:00:00Z",
    "sales_owner": "包先生",
    "tags": ["AI客服"]
  }
}
```

## 🔄 意向评分流程

```
客户消息
   ↓
classify_intent() → 识别意图类型
   ↓
score_lead() → 根据意图加分/减分，更新CRM
   ↓
auto_reply() → 返回对应模板回复
   ↓
如果 score >= 71（hot）→ notify_sales() → 微信通知销售
   ↓
回复客户
```

## 📁 文件结构

```
sales-agent/
├── SKILL.md          # 技能定义（本文档）
├── agent.js          # 核心逻辑（意图识别、评分、CRM）
├── replies.js        # 自动回复模板
├── config.json       # 评分规则配置
└── README.md         # 使用说明
```

## ⚙️ 自定义配置

修改 `config.json` 调整评分规则：

```json
{
  "scoring": {
    "price_inquiry": 15,    // 问价格 +15分
    "trial_request": 20,    // 要试用 +20分
    "purchase_intent": 30,  // 直接要买 +30分
    "comparison": -10       // 对比多家 -10分
  },
  "thresholds": {
    "hot": 71,   // >=71 触发微信通知
    "warm": 31   // >=31 进入培育池
  }
}
```

## 🔒 注意事项

1. **数据备份**：`crm.json` 是客户数据，每周备份一次
2. **并发安全**：当前版本为单文件 JSON，高并发场景建议换 SQLite
3. **通知渠道**：微信通知依赖 `openclaw-weixin` 插件正常运行
4. **冷启动分**：新客户默认 10 分，避免 0 分完全无迹可循
