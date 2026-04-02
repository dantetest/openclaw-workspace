---
name: sales-agent
description: 销售客服机器人 + 客户意向追踪 CRM。自动回复客户咨询、识别购买意向、打分并追踪客户进度，高意向客户自动通知销售负责人。触发场景：收到客户消息、需要自动客服、需要追踪销售进度。
---

# Sales Agent - 销售客服机器人

自动处理客户咨询、识别购买意向、打分追踪，配合微信即时通知销售。

## 核心功能

| 功能 | 说明 |
|------|------|
| 意图识别 | 分析客户消息，判断属于哪类意图 |
| 意向评分 | 根据行为维度打分（0~100） |
| 自动回复 | 根据意图返回对应模板回复 |
| CRM 记录 | 全程记录客户轨迹，不丢失任何上下文 |
| 人工介入 | 高意向客户自动微信通知 |

## 核心函数

### `classify_intent(message, context?)`

**参数：**
- `message`: 客户发送的原始消息
- `context`: 可选，上下文对象 `{history: [], customer_id: ""}`

**返回：**
```json
{
  "intent": "price_inquiry|comparison|trial_request|complaint|general",
  "confidence": 0.85,
  "keywords": ["价格", "多少钱", "套餐"],
  "product": "AI客服机器人"
}
```

### `score_lead(customer_id, message, context?)`

**参数：**
- `customer_id`: 客户唯一标识（微信 ID / 手机号 / 邮箱）
- `message`: 当前消息
- `context`: 可选，上下文对象

**返回：**
```json
{
  "score": 72,
  "level": "warm",
  "delta": 15,
  "reasons": ["主动询问价格", "提到竞品对比"],
  "recommended_action": "安排销售跟进"
}
```

评分维度（可配置）：
- `price_inquiry`: +15
- `trial_request`: +20
- `comparison`: -10（多家对比，警惕）
- `complaint`: -20
- `留联系方式`: +25
- `发文件/需求清单`: +20

### `auto_reply(intent, customer_id, context?)`

**参数：**
- `intent`: classify_intent 返回的意图类型
- `customer_id`: 客户标识
- `context`: 可选，上下文

**返回：**
```json
{
  "reply": "感谢您的咨询！我们的AI客服机器人套餐分为三档...",
  "delay_ms": 1200
}
```

### `update_crm(customer_id, data)`

**参数：**
- `customer_id`: 客户标识
- `data`: 要更新的字段（部分更新，merge 模式）

**返回：**
```json
{
  "success": true,
  "record": { ...完整记录... }
}
```

### `get_customer(customer_id)`

读取指定客户的完整 CRM 记录。

**返回：**
```json
{
  "customer_id": "wx_zhangsan",
  "score": 72,
  "level": "warm",
  "intent_history": [...],
  "conversation_summary": "...",
  "last_contact": "2026-04-03T10:00:00Z",
  "sales_owner": "包先生"
}
```

### `notify_sales(customer_id, message)`

当客户达到高意向阈值时，自动通知销售负责人（通过微信）。

**参数：**
- `customer_id`: 客户标识
- `message`: 通知内容（含客户概要 + 建议行动）

---

## 评分等级

| 等级 | 分数区间 | 含义 | 自动动作 |
|------|----------|------|----------|
| `cold` | 0~30 | 初期了解，暂无购买意向 | 发送资料，持续培育 |
| `warm` | 31~70 | 有兴趣，在评估中 | 定期跟进，提供案例 |
| `hot` | 71~100 | 高意向，马上要买 | 立即微信通知销售 |

---

## 评分规则配置 (config.json)

```json
{
  "scoring": {
    "price_inquiry": 15,
    "trial_request": 20,
    "comparison": -10,
    "complaint": -20,
    "contact_shared": 25,
    "file_received": 20,
    "re_visit": 5
  },
  "thresholds": {
    "hot": 71,
    "warm": 31,
    "cold": 0
  },
  "reply_delay_ms": 1500,
  "hot_notify_immediately": true
}
```

---

## 自动回复模板 (replies.js)

按意图分类，每类可配置多个模板，随机选择。

---

## CRM 数据结构

```json
{
  "customer_id": "wx_zhangsan",
  "level": "warm",
  "score": 72,
  "products_asked": ["AI客服机器人", "清单助手"],
  "intent_history": [
    { "time": "2026-04-01T10:00:00Z", "intent": "general", "message": "你们有什么产品？" },
    { "time": "2026-04-03T09:30:00Z", "intent": "price_inquiry", "message": "AI客服多少钱？" }
  ],
  "conversation_summary": "客户对AI客服感兴趣，问了价格，想要试用",
  "last_contact": "2026-04-03T09:30:00Z",
  "created_at": "2026-04-01T10:00:00Z",
  "sales_owner": "包先生",
  "tags": ["AI客服", "有意向"]
}
```

---

## 最佳实践

1. **冷启动**：新客户先打 10 分（基础分），避免 0 分客户完全无记录
2. **对比购买**：识别到 `comparison` 意图时，自动标记"警惕"，提醒销售关注竞品
3. **汇总摘要**：每次对话结束自动更新 `conversation_summary`，方便销售接手
4. **热度阈值**：超过 71 分立即微信通知，不要等到下次心跳检查

---

## 环境要求

- Node.js 18+
- 无外部依赖（纯 JS，内置 SQLite 可选）

---

## 快速开始

```javascript
const { classify_intent, score_lead, auto_reply, update_crm } = require('./agent');

// 处理客户消息
const intent = classify_intent("AI客服机器人多少钱？");
const result = score_lead("wx_zhangsan", "AI客服机器人多少钱？", { intent });
const reply = auto_reply(intent.intent, "wx_zhangsan");
await update_crm("wx_zhangsan", { last_message: "...", intent: intent.intent });
```
