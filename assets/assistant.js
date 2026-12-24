'use strict';
const $ = id => document.getElementById(id);
let history = [], last = '', busy = false;
// Administrator-controlled, exact endpoint. Blank disables remote chat; never accept a user URL.
const WORKER_ENDPOINT = ''; // Set only after deploying and reviewing the trusted Worker.
function trustedEndpoint() {
  if (!WORKER_ENDPOINT) return '';
  const url = new URL(WORKER_ENDPOINT);
  if (url.protocol !== 'https:' || url.username || url.password || url.search || url.hash) throw Error('管理员服务地址无效');
  return url.href;
}
async function authorizedRequest(payload) {
  const endpoint = trustedEndpoint();
  if (!endpoint || !$('token').value) throw Error('GPT 服务未配置或未授权');
  return fetch(endpoint, {method:'POST',redirect:'error',credentials:'omit',headers:{'Content-Type':'application/json','Authorization':'Bearer '+$('token').value},body:JSON.stringify(payload)});
}
if (!trustedEndpoint()) $('token').disabled = true;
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
    const endpoint = trustedEndpoint();
    let answer = rows.length ? '历史资料检索结果，请结合原始信源核验。\n' + rows.map(r => r.date+' · '+r.title+'（信源 '+r.grade+' · '+(r.review_status==='passed'?'GPT 已审核':'待复核')+'）').join('\n') : '暂无匹配历史资料。';
    if (endpoint && $('token').value) {
      const response = await authorizedRequest({question,history:history.slice(-4),evidence:rows.map(r=>({title:r.title,url:r.url,date:r.date,grade:r.grade,summary:r.summary,review_status:r.review_status,review_evidence:r.review_evidence,gpt_judgment:r.gpt_judgment}))});
      const result = await response.json();
      if (!response.ok) throw Error(result.error || 'GPT 请求失败');
      answer = result.answer; $('usage').textContent = result.model+' · Token '+result.tokens+' · 费用 $'+result.cost.toFixed(6)+' · 今日剩余 $'+result.remaining.toFixed(6);
    }
    message('产业情报助手',answer,rows); history.push({question,answer:answer.slice(0,1000)});
  } catch (error) { message('服务提示',error.message); }
  finally { busy = false; $('submit').disabled = false; }
}
$('chat').addEventListener('submit',event=>{event.preventDefault();const value=$('question').value;$('question').value='';ask(value);});
$('suggestions').addEventListener('click',event=>{if(event.target.tagName==='BUTTON') ask(event.target.textContent);});
$('retry').onclick=()=>ask(last);
$('clear').onclick=()=>{if(!busy){history=[];last='';$('messages').replaceChildren();}};
$('show-ledger').onclick = async () => {
  const resultBox=$('chat-ledger');
  resultBox.textContent='正在读取授权费用账本…';
  try {
    const response=await authorizedRequest({action:'ledger'});
    const data=await response.json();
    if(!response.ok)throw Error(data.error||'账本暂不可用');
    resultBox.textContent=data.day+' · 剩余 $'+data.remaining.toFixed(6);
    for(const record of data.records){const row=document.createElement('p');row.textContent=record.time+' · '+record.model+' · '+record.status+' · '+(record.cost===undefined?'预留 $'+record.reserved.toFixed(6):'费用 $'+record.cost.toFixed(6));resultBox.append(row);}
  }catch(error){resultBox.textContent=error.message;}
};
