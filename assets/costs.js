'use strict';
const byId = id => document.getElementById(id);
const money = n => Number.isFinite(n) ? '$' + n.toFixed(6) : '—';
const number = n => Number.isFinite(n) ? n.toLocaleString('zh-CN') : '—';
function element(tag, text) {
  const result = document.createElement(tag);
  if (text !== undefined) result.textContent = text;
  return result;
}
async function showCosts() {
  const response = await fetch('reports/workbench.json');
  if (!response.ok) throw Error('账本暂不可用');
  const data = await response.json();
  const now = new Date();
  const parts = new Intl.DateTimeFormat('en', {timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(now);
  const day = ['year','month','day'].map(type=>parts.find(part=>part.type===type).value).join('-');
  const today = (data.daily_model_totals || []).filter(row=>row.provider==='openai' && row.day===day);
  const sum = (rows,key) => rows.reduce((n,row)=>n+(row[key]||0),0);
  const spent = sum(today,'cost_usd'), held = sum(today,'unresolved_usd');
  const budget = data.review_budget || {};
  const unknown = today.some(row=>row.calls!==row.settled || row.unresolved_usd>0 || row.abnormal>0);
  const knownTotal = Number.isFinite(budget.total);
  const remaining = knownTotal ? Math.max(0,budget.total-spent-held) : null;
  const entries = [
    ['每日总预算',money(budget.total)], ['已结算费用',money(spent)], ['可用额度',unknown ? '暂停 · 待结算' : money(remaining)],
    ['自动审核 · 费用 / 分配',money(sum(today.filter(row=>row.scenario==='review'),'cost_usd'))+' / '+money(budget.automatic)],
    ['人工咨询 · 费用 / 分配',money(sum(today.filter(row=>row.scenario==='consultation'),'cost_usd'))+' / '+money(budget.interaction)],
    ['今日输入 / 输出 Token',number(sum(today,'input_tokens'))+' / '+number(sum(today,'output_tokens'))],
    ['今日调用',number(sum(today,'calls'))], ['待结算预留',money(held)],
    ['OpenAI 累计费用',money(data.openai_cumulative_cost_usd)]
  ];
  byId('cost-kpis').replaceChildren(...entries.map(([label,value])=>{
    const card=element('article');card.className='wb-panel';
    const amount=element('p',value);amount.className='metric-value';
    card.append(element('h2',label),amount);return card;
  }));
  byId('cost-status').textContent='预算日 '+day+' · 最新归档 '+(data.editions[0]?.date||'—')+(unknown?' · 账本存在待核对调用':'');
  const rows = byId('cost-rows');
  const labels={review:'自动审核',consultation:'人工咨询',daily:'日报初筛',chat:'历史咨询'};
  for (const item of data.model_usage || []) {
    const tr=element('tr');
    for (const value of [item.requested_at,item.model,labels[item.scenario]||item.scenario,number(item.input_tokens),number(item.output_tokens),money(item.cost_usd),item.status]) tr.append(element('td',value));
    rows.append(tr);
  }
  if (!rows.children.length) {
    const tr=element('tr'), td=element('td','暂无已记录模型调用。');td.colSpan=7;tr.append(td);rows.append(tr);
  }
}
showCosts().catch(()=>{byId('cost-status').textContent='暂时无法读取账本，请刷新后重试。';});
