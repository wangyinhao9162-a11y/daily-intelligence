'use strict';
const $ = id => document.getElementById(id);
let last = '', busy = false;
function message(role, text, sources = []) {
  const box = document.createElement('article'); box.className = 'wb-message wb-panel';
  const title = document.createElement('h3'); title.textContent = role;
  const content = document.createElement('p'); content.textContent = text;
  box.append(title, content);
  sources.forEach(source => {
    if (!/^https?:\/\//i.test(source.url)) return;
    const p = document.createElement('p'), a = document.createElement('a');
    a.href = source.url; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.textContent = source.title; p.append(a); box.append(p);
  });
  const copy = document.createElement('button'); copy.type = 'button'; copy.className = 'secondary'; copy.textContent = '复制'; copy.onclick = () => navigator.clipboard.writeText(text); box.append(copy);
  $('messages').append(box);
}
function retrieve(data, question) {
  const terms = ['虚拟电厂','电网','储能','采购','招标','算电','AI','能源', ...data.companies].filter(t => question.toLowerCase().includes(t.toLowerCase()));
  const date = question.match(/\d{4}-\d{2}-\d{2}/)?.[0];
  const days = Number(question.match(/(7|30|90)天/)?.[1] || 7);
  const cutoff = new Date(data.editions[0].date + 'T00:00:00Z'); cutoff.setUTCDate(cutoff.getUTCDate() - days + 1);
  return data.news.filter(r => (date ? r.date === date : r.date >= cutoff.toISOString().slice(0,10)) && (!terms.length || terms.some(t => (r.title+r.domain+r.summary).includes(t)))).sort((a,b)=>Number(b.review_status==='passed')-Number(a.review_status==='passed')).slice(0,8);
}
async function ask(question) {
  if (busy || !question.trim()) return;
  busy = true; $('submit').disabled = true; last = question; message('你',question);
  try {
    const data = await fetch('reports/workbench.json').then(r => { if (!r.ok) throw Error('历史索引不可用'); return r.json(); });
    const rows = retrieve(data, question);
    const dates = [...new Set(question.match(/\d{4}-\d{2}-\d{2}/g) || [])];
    const comparison = dates.length > 1
      ? data.editions.filter(edition => dates.includes(edition.date)).map(edition => edition.date+' · '+edition.headline+'\n'+edition.summary).join('\n\n')
      : '';
    const answer = rows.length ? '历史资料检索结果，请结合原始信源核验。\n' + rows.map(r => r.date+' · '+r.title+'（信源 '+r.grade+' · '+(r.review_status==='passed'?'GPT 已审核':'待复核')+'）'+((r.gpt_judgment||r.summary)?'\n'+(r.gpt_judgment||r.summary):'')).join('\n') : '暂无匹配历史资料。';
    message('产业情报助手',[comparison,answer].filter(Boolean).join('\n\n'),rows);
  } catch (error) { message('服务提示',error.message); }
  finally { busy = false; $('submit').disabled = false; }
}
$('chat').addEventListener('submit',event=>{event.preventDefault();const value=$('question').value;$('question').value='';ask(value);});
$('suggestions').addEventListener('click',event=>{if(event.target.tagName==='BUTTON') ask(event.target.textContent);});
$('retry').onclick=()=>ask(last);
$('clear').onclick=()=>{if(!busy){last='';$('messages').replaceChildren();}};
