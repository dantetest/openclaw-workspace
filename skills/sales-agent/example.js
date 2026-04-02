/**
 * 示例：在 OpenClaw Agent 中调用 sales-agent
 * 
 * 这个文件展示如何在 Agent 的 system prompt 中使用 sales-agent 工具
 */

// ===================== 场景1：处理客户消息 =====================

/**
 * 当微信收到客户消息时，调用这个流程：
 * 
 * 在 Agent 的 systemPrompt 中加入类似这样的指令：
 * 
 * ---
 * 收到客户消息时，按以下步骤处理：
 * 1. 调用 classify_intent(message) 识别意图
 * 2. 调用 score_lead(customer_id, message, context) 评分
 * 3. 根据分数决定：
 *    - cold/warm: 调用 auto_reply(intent, customer_id) 获取回复
 *    - hot: 先调用 notify_sales(customer_id, message) 通知销售，再回复客户
 * 4. 调用 update_crm(customer_id, { intent, score, ... }) 存档
 * 5. 将 auto_reply 的内容发送给客户
 * ---
 */

// 示例调用：
const { handle_customer_message } = require('./agent');

async function processWeChatMessage(customer_id, message) {
  const result = await handle_customer_message(customer_id, message);
  
  console.log(`意图: ${result.intent}`);
  console.log(`分数: ${result.score} (${result.level})`);
  console.log(`回复: ${result.reply}`);
  console.log(`需通知销售: ${result.should_notify_sales}`);
  
  return result;
}

// ===================== 场景2：定时检查高意向客户 =====================

/**
 * 每天早上9点检查一次 hot leads，发微信提醒：
 * 
 * cron 配置：
 * {
 *   "schedule": { "kind": "cron", "expr": "0 9 * * *", "tz": "Asia/Shanghai" },
 *   "payload": { "kind": "agentTurn", "message": "执行销售检查" },
 *   "sessionTarget": "isolated"
 * }
 */

const { get_hot_leads, get_customers_by_level } = require('./agent');

async function dailySalesCheck() {
  const hot = get_hot_leads();
  const warm = get_customers_by_level('warm');
  
  const report = `
📊 销售漏斗日报

🔥 高意向（${hot.length}组）:
${hot.map(c => `• ${c.customer_id} | ${c.score}分 | ${c.products_asked.join(',')}`).join('\n') || '无'}

�ewarm 培育中（${warm.length}组）:
${warm.slice(0, 5).map(c => `• ${c.customer_id} | ${c.score}分 | 最后联系: ${new Date(c.last_contact).toLocaleString('zh-CN')}`).join('\n') || '无'}
`;
  
  console.log(report);
  return { hot, warm, report };
}

// ===================== 场景3：销售交接 =====================

/**
 * 客户多次触发 hot，人工介入后更新状态
 */

const { update_crm, get_customer } = require('./agent');

async function markContacted(customer_id, notes) {
  const result = await update_crm(customer_id, {
    tags: ['已联系'],
    sales_notes: notes,
    contacted_at: new Date().toISOString()
  });
  return result;
}

// ===================== 运行测试 =====================

async function runDemo() {
  console.log('=== 销售 Agent 演示 ===\n');
  
  // 模拟客户交互序列
  const customer = 'wx_test_lisi';
  const messages = [
    '你好，你们有什么产品？',
    'AI客服机器人多少钱？',
    '能试用吗？',
    '好的，我想试用一下，怎么开通？',
  ];
  
  for (const msg of messages) {
    console.log(`\n客户: ${msg}`);
    const result = await handle_customer_message(customer, msg);
    console.log(`意图: ${result.intent} | 分数: ${result.score} | 等级: ${result.level}`);
    console.log(`回复: ${result.reply.substring(0, 60)}...`);
    if (result.should_notify_sales) {
      console.log('🚨 已触发销售通知！');
    }
  }
  
  console.log('\n=== 最终客户记录 ===');
  const finalCustomer = get_customer(customer);
  console.log(JSON.stringify(finalCustomer, null, 2));
}

runDemo().catch(console.error);
