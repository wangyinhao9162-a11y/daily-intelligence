'use strict';
const byId = id => document.getElementById(id);
const labels={pending:'待审核',processing:'审核中',passed:'GPT 审核通过',warning:'待核验',conflict:'模型分歧',failed:'审核失败',manual_review:'待人工确认'};
const domains={grid_digital:'电网数字化',vpp_energy:'虚拟电厂与能源',market:'全球财经',ai_tech:'AI 与科技'};
function element(tag, text, cls){const n=document.createElement(tag); if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function sourceLink(url,label){const a=element('a',label);if(/^https?:\/\//i.test(url)){a.href=url;a.target='_blank';a.rel='noopener noreferrer';}return a;}
async function reviewCenter(){
  const response=await fetch('reports/workbench.json');if(!response.ok)throw Error('审核索引不可用');
  const data=await response.json(), records=data.reviews||[], usage=(data.model_usage||[]).filter(e=>e.provider==='openai');
  const current=data.editions[0]?.date;
  for(const date of [...new Set(records.map(r=>r.date))].sort().reverse()) byId('review-date').append(new Option(date,date));
  for(const domain of [...new Set(records.map(r=>r.domain).filter(Boolean))]) byId('review-domain').append(new Option(domains[domain]||domain,domain));
  byId('review-date').value=current||'';
  function render(){
    const day=byId('review-date').value;
    const today=records.filter(r=>r.date===(day||current));
    const metrics=[['DeepSeek 初筛', data.editions.find(e=>e.date===(day||current))?.screened ?? '—'],['今日待审核',today.filter(r=>['pending','processing'].includes(r.status)).length],['GPT 已审核',today.filter(r=>['passed','warning','conflict'].includes(r.status)&&r.reviewed_at).length],['审核通过',today.filter(r=>r.status==='passed').length],['待核验 / 人工',today.filter(r=>['warning','manual_review'].includes(r.status)).length],['模型分歧',today.filter(r=>r.status==='conflict').length],['审核失败',today.filter(r=>r.status==='failed').length]];
    byId('review-kpis').replaceChildren(...metrics.map(([label,count])=>{const card=element('article',undefined,'wb-panel');card.append(element('h3',label),element('div',String(count),'wb-kpi'));return card;}));
    const daily=usage.filter(r=>r.day===(day||current));
    const spent=daily.reduce((n,r)=>n+(r.cost_usd??0),0),reserved=daily.reduce((n,r)=>n+(r.cost_usd===null?r.reserved_usd:0),0),tokens=daily.reduce((n,r)=>n+(r.input_tokens||0)+(r.output_tokens||0),0);
    const limit=data.review_budget?.automatic;
    const input=daily.reduce((n,r)=>n+(r.input_tokens||0),0),output=daily.reduce((n,r)=>n+(r.output_tokens||0),0);
    const deepseek=(data.model_usage||[]).filter(r=>r.day===(day||current)&&r.provider==='deepseek').length;
    const percent=limit>0?Math.min(100,(spent+reserved)/limit*100):null;
    byId('review-budget').textContent='所选期 GPT Token '+tokens+' · 已记录费用 $'+spent.toFixed(6)+' · 未结算预留 $'+reserved.toFixed(6)+' · 研判剩余 $'+(limit>0?Math.max(0,limit-spent-reserved).toFixed(6):'不可用')+(limit>0&&spent+reserved>=limit*.8?' · 预算预警':'');
    byId('model-stats').textContent='DeepSeek 调用 '+deepseek+' 次 · GPT 输入 '+input+' Token · GPT 输出 '+output+' Token · 累计费用 $'+(data.openai_cumulative_cost_usd??0).toFixed(6)+' · 预算使用 '+(percent===null?'不可用':percent.toFixed(1)+'%');
    byId('review-meter').style.width=(percent??0)+'%';
    byId('review-status').textContent='最新归档 '+(current||'—')+' · 历史审核状态按实际记录显示';
    const filtered=records.filter(r=>(!day||r.date===day)&&(!byId('review-filter').value||r.status===byId('review-filter').value)&&(!byId('review-grade').value||r.source_grade===byId('review-grade').value)&&(!byId('review-domain').value||r.domain===byId('review-domain').value));
    byId('review-list').replaceChildren(...filtered.map(r=>{
      const card=element('article',undefined,'wb-panel');
      card.append(element('p',r.date+' · 信源 '+r.source_grade+' · '+(labels[r.status]||r.status),'wb-muted'),element('h3',r.title),sourceLink(r.url,'原始信源 ↗'));
      for(const [label,value] of [['原文获取',r.article_status==='captured'?'已取得':r.article_status?'未取得或未完成验证':'未记录'],['原文证据',r.excerpt||r.quote],['初筛',r.deepseek_conclusion],['GPT 审核',r.gpt_review],['GPT 最终判断',r.status==='passed'?r.final_judgment:''],['摘要',r.summary],['事实可信度',r.review_grade],['产业关联',r.relevance],['商业价值',r.business_value],['项目线索',r.project_lead],['后续跟踪',r.next_steps],['证据边界',r.final_conclusion],['冲突',r.conflicts?.join('；')],['待办',r.pending||r.error]])if(value)card.append(element('p',label+' · '+value));
      if(r.reviewed_at)card.append(element('p','审核 '+r.reviewed_at+' · '+r.model+(r.reused?' · 复用历史审核':'')+(r.input_tokens!==null&&r.input_tokens!==undefined?' · 批次 Token '+(r.input_tokens+r.output_tokens):'')+(r.cost_usd!==null&&r.cost_usd!==undefined?' · 批次费用 $'+Number(r.cost_usd).toFixed(6):''),'wb-muted'));
      for(const other of r.independent_sources||[])card.append(sourceLink(other.url,'独立证据 · '+other.source_name));
      return card;
    }));
    if(!filtered.length)byId('review-list').append(element('p','暂无符合条件的审核记录。'));
  }
  ['review-date','review-filter','review-grade','review-domain'].forEach(id=>byId(id).addEventListener('change',render));render();
}
reviewCenter().catch(e=>byId('review-status').textContent=e.message);
