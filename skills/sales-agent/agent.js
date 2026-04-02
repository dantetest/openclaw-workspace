/**
 * Sales Agent - 核心逻辑
 * 意图识别 + 意向评分 + 自动回复 + CRM 操作
 */

const fs = require('fs');
const path = require('path');
const { auto_reply } = require('./replies');

// ===================== CRM 底层 =====================

const CRM_PATH = path.join(__dirname, 'crm.json');

function loadCRM() {
  if (!fs.existsSync(CRM_PATH)) return {};
  return JSON.parse(fs.readFileSync(CRM_PATH, 'utf8'));
}

function saveCRM(data) {
  fs.writeFileSync(CRM_PATH, JSON.stringify(data, null, 2), 'utf8');
}

function getCustomer(customer_id) {
  const crm = loadCRM();
  return crm[customer_id] || null;
}

function initCustomer(customer_id, overrides = {}) {
  const now = new Date().toISOString();
  return {
    customer_id,
    score: 10,          // 冷启动基础分
    level: 'cold',
    products_asked: [],
    intent_history: [],
    conversation_summary: '',
    last_contact: now,
    created_at: now,
    sales_owner: '包先生',
    tags: [],
    ...overrides
  };
}

async function update_crm(customer_id, data) {
  const crm = loadCRM();
  if (!crm[customer_id]) {
    crm[customer_id] = initCustomer(customer_id);
  }
  // merge
  crm[customer_id] = { ...crm[customer_id], ...data, last_contact: new Date().toISOString() };
  saveCRM(crm);
  return { success: true, record: crm[customer_id] };
}

// ===================== 意图识别 =====================

const INTENT_PATTERNS = {
  price_inquiry: {
    keywords: ['价格', '多少钱', '报价', '收费', '套餐', '费用', '多少', '价位', '收费', '贵不贵', 'price', '报价', '收费'],
    weight: 0.9
  },
  trial_request: {
    keywords: ['试用', '体验', '演示', 'demo', '试试', '先试试', '预约', '免费试用', '领取'],
    weight: 0.85
  },
  comparison: {
    keywords: ['对比', '和xx比较', '哪家', '其他家', '区别', '差异', '比一比', '怎么样', '相比', '比较'],
    weight: 0.7
  },
  complaint: {
    keywords: ['没用', '不行', '太差', '骗子', '投诉', '很差', '垃圾', '烂', 'bug', '问题', '故障'],
    weight: 0.8
  },
  contact_share: {
    keywords: ['微信', '电话', '手机', '邮箱', '发给你', '给你', '联系', 'v', '加我', '加微信'],
    weight: 0.6
  },
  file_received: {
    keywords: ['发文件', '发给你', '看这个', '清单', '需求', '附件', '表格'],
    weight: 0.6
  },
  purchase_intent: {
    keywords: ['买', '购买', '下单', '合作', '签约', '开通', '付费', '要了', '搞定'],
    weight: 0.95
  },
  general: {
    keywords: ['?', '吗', '呢', '？', '什么', '怎么', '如何', '有没有', '可以', '能'],
    weight: 0.3
  }
};

function classify_intent(message, context = {}) {
  const text = message;
  const scores = {};

  for (const [intent, pattern] of Object.entries(INTENT_PATTERNS)) {
    let matchCount = 0;
    for (const kw of pattern.keywords) {
      if (text.includes(kw)) matchCount++;
    }
    scores[intent] = matchCount > 0 ? pattern.weight * Math.min(matchCount / 2, 1) : 0;
  }

  // 取最高分
  let topIntent = 'general';
  let topScore = 0;
  for (const [intent, score] of Object.entries(scores)) {
    if (score > topScore) { topScore = score; topIntent = intent; }
  }

  const confidence = Math.min(topScore, 1);
  const matchedKeywords = INTENT_PATTERNS[topIntent].keywords.filter(k => text.includes(k));

  return {
    intent: topIntent,
    confidence,
    keywords: matchedKeywords,
    all_scores: scores
  };
}

// ===================== 意向评分 =====================

const SCORING_RULES = {
  price_inquiry: 15,
  trial_request: 20,
  comparison: -10,
  complaint: -20,
  contact_share: 25,
  file_received: 20,
  purchase_intent: 30,
  re_visit: 5,       // 重复访问
};

const THRESHOLDS = { hot: 71, warm: 31, cold: 0 };

function getLevel(score) {
  if (score >= THRESHOLDS.hot) return 'hot';
  if (score >= THRESHOLDS.warm) return 'warm';
  return 'cold';
}

function score_lead(customer_id, message, context = {}) {
  const intent = context.intent || classify_intent(message, context);
  const record = getCustomer(customer_id) || initCustomer(customer_id);

  // 计算本次得分
  const baseScore = SCORING_RULES[intent.intent] || 0;

  // 重复访问加分（不要太频繁）
  const now = new Date();
  let reVisitBonus = 0;
  if (record.last_contact) {
    const last = new Date(record.last_contact);
    const hoursSince = (now - last) / 3600000;
    if (hoursSince > 24) reVisitBonus = SCORING_RULES.re_visit;
  }

  const delta = baseScore + reVisitBonus;
  let newScore = Math.max(0, Math.min(100, record.score + delta));
  const level = getLevel(newScore);

  // 记录历史
  const intentEntry = {
    time: now.toISOString(),
    intent: intent.intent,
    message: message.substring(0, 200),
    score_delta: delta
  };

  // 更新 CRM
  const products = [...(record.products_asked || [])];
  if (intent.intent === 'price_inquiry' || intent.intent === 'purchase_intent') {
    // 从消息中尝试提取产品名（简化版：关键字匹配）
    const productKw = ['AI客服', '清单', '机器人', '客服机器人', '助手'];
    for (const p of productKw) {
      if (message.includes(p) && !products.includes(p)) products.push(p);
    }
  }

  const summaryParts = record.conversation_summary
    ? [record.conversation_summary, `[${now.toLocaleString('zh-CN')}] ${intent.intent}: ${message.substring(0, 50)}`]
    : [`[${now.toLocaleString('zh-CN')}] ${intent.intent}: ${message.substring(0, 50)}`];

  const newRecord = {
    ...record,
    score: newScore,
    level,
    products_asked: products,
    intent_history: [...(record.intent_history || []), intentEntry].slice(-20), // 保留最近20条
    conversation_summary: summaryParts.join(' | ')
  };

  // 写回 CRM（同步版本）
  const crm = loadCRM();
  crm[customer_id] = newRecord;
  fs.writeFileSync(path.join(__dirname, 'crm.json'), JSON.stringify(crm, null, 2), 'utf8');

  const recommendedAction = level === 'hot'
    ? '立即微信通知销售负责人，高意向客户！'
    : level === 'warm'
    ? '安排销售定期跟进，提供案例资料'
    : '发送产品资料，持续培育';

  return {
    score: newScore,
    level,
    delta,
    reasons: [intent.intent, ...(reVisitBonus > 0 ? ['重复访问(+5)'] : [])],
    recommended_action: recommendedAction,
    is_hot: level === 'hot'
  };
}

// ===================== 通知销售 =====================

/**
 * 通知销售负责人（通过微信）
 * OpenClaw 微信插件会在下一跳自动推送
 */
async function notify_sales(customer_id, message) {
  const record = getCustomer(customer_id);
  const notifyText = `🔥 高意向客户！

客户ID: ${customer_id}
当前分数: ${record?.score || '?'}
产品兴趣: ${(record?.products_asked || []).join(', ') || '未知'}
最新动态: ${message.substring(0, 100)}
建议行动: ${record?.recommended_action || '立即跟进'}`

  // 写入通知队列，OpenClaw 微信插件会读取并推送
  const notifyPath = path.join(__dirname, 'notifications.json');
  const queue = fs.existsSync(notifyPath) ? JSON.parse(fs.readFileSync(notifyPath, 'utf8')) : [];
  queue.push({ customer_id, message: notifyText, time: new Date().toISOString() });
  fs.writeFileSync(notifyPath, JSON.stringify(queue, null, 2), 'utf8');

  return { success: true, notifyText };
}

// ===================== 主流程：处理客户消息 =====================

async function handle_customer_message(customer_id, message, context = {}) {
  // 1. 意图识别
  const intent = classify_intent(message, context);

  // 2. 意向评分（会更新 CRM）
  const scoreResult = score_lead(customer_id, message, { ...context, intent });

  // 3. 自动回复
  const reply = auto_reply(intent.intent, customer_id, { ...context, intent });

  // 4. 高意向立即通知销售
  if (scoreResult.is_hot) {
    await notify_sales(customer_id, message);
  }

  return {
    intent: intent.intent,
    score: scoreResult.score,
    level: scoreResult.level,
    reply: reply.reply,
    should_notify_sales: scoreResult.is_hot,
    score_delta: scoreResult.delta
  };
}

// ===================== 工具函数 =====================

function get_all_customers() {
  return loadCRM();
}

function get_customers_by_level(level) {
  const crm = loadCRM();
  return Object.values(crm).filter(r => r.level === level);
}

function get_hot_leads() {
  return get_customers_by_level('hot');
}

module.exports = {
  classify_intent,
  score_lead,
  auto_reply,
  update_crm,
  get_customer,
  notify_sales,
  handle_customer_message,
  get_all_customers,
  get_customers_by_level,
  get_hot_leads
};
