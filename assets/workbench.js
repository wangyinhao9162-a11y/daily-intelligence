'use strict';
const el = id => document.getElementById(id);
function node(tag, text, cls) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (cls) element.className = cls;
  return element;
}
function link(url, title) {
  const a = node('a', title);
  if (/^https?:\/\//i.test(url)) { a.href = url; a.target = '_blank'; a.rel = 'noopener noreferrer'; }
  return a;
}
function card(title, lines) {
  const box = node('article', undefined, 'wb-panel');
  box.append(node('h3', title), ...lines.map(line => node('p', line)));
  return box;
}
async function init() {
  const response = await fetch('reports/workbench.json');
  if (!response.ok) throw new Error('历史索引不可用');
  const data = await response.json();
  const last = data.editions[0]?.date;
  function options(id, values) {
    [...new Set(values)].sort().forEach(value => { if (value) el(id).append(new Option(value, value)); });
  }
  options('company', data.companies);
  options('province', data.projects.map(p => p.province || p.region));
  options('industry', data.projects.map(p => p.industry));
  options('stage', data.projects.map(p => p.stage));
  // Province tile positions are schematic, not project coordinates.
  const provinceTiles = [
    ['新疆',1,2],['西藏',1,4],['青海',2,3],['甘肃',3,3],['内蒙古',4,1],['宁夏',4,3],
    ['黑龙江',7,1],['吉林',7,2],['辽宁',6,3],['北京',5,2],['天津',6,2],['河北',5,3],
    ['山西',4,4],['陕西',3,4],['山东',6,4],['河南',5,5],['江苏',7,5],['上海',8,5],
    ['安徽',6,6],['浙江',7,6],['湖北',5,6],['重庆',4,6],['四川',3,5],['贵州',4,7],
    ['云南',3,7],['湖南',5,7],['江西',6,7],['福建',7,7],['广西',4,8],['广东',5,8],
    ['海南',4,9],['香港',6,8],['澳门',5,9],['台湾',8,8]
  ];
  function renderMap(projects) {
    const map = el('province-map'); map.replaceChildren();
    for (const [name,x,y] of provinceTiles) {
      const count = projects.filter(p=>p.province===name).length;
      const button = node('button', name+' '+count, 'province-tile');
      button.type='button'; button.style.gridColumn=x; button.style.gridRow=y;
      button.dataset.count=count; button.setAttribute('aria-pressed', String(el('province').value===name));
      button.onclick=()=>{if (!Array.from(el('province').options).some(o=>o.value===name)) el('province').append(new Option(name,name));el('province').value=el('province').value===name?'':name;render();};
      map.append(button);
    }
  }
  function render() {
    const cutoff = new Date(last + 'T00:00:00Z');
    const range = el('range').value;
    const allHistory = range === 'all';
    if (!allHistory) cutoff.setUTCDate(cutoff.getUTCDate() - Number(range) + 1);
    const query = (el('query').value + ' ' + el('company').value).trim().toLowerCase().split(/\s+/).filter(Boolean);
    const includesTerms = row => {
      const text = Object.values(row).join(' ').toLowerCase();
      return query.every(term => text.includes(term));
    };
    const matches = row => (allHistory || row.date >= cutoff.toISOString().slice(0, 10)) && includesTerms(row);
    const rows = data.news.filter(matches);
    const eligible = data.projects.filter(p => matches({...p,date:p.last_seen || p.date}) && (!el('industry').value || p.industry === el('industry').value) && (!el('stage').value || p.stage === el('stage').value));
    const projects = eligible.filter(p => !el('province').value || (p.province || p.region) === el('province').value);
    renderMap(eligible);
    el('status').textContent = '截至 ' + last + ' · 归档实际记录';
    el('kpis').replaceChildren(...[['新闻', rows.length], ['官方信源 S/A', rows.filter(r => ['S','A'].includes(r.grade)).length], ['项目线索', projects.length]].map(([label,count]) => { const box = card(label, []); box.append(node('div', String(count), 'wb-kpi')); return box; }));
    const counts = {};
    rows.forEach(r => counts[r.domain || '其他'] = (counts[r.domain || '其他'] || 0) + 1);
    el('trends').replaceChildren(node('p', '归档新闻数量（条） · 来源：历史日报 · ' + (allHistory ? '全部历史' : range + ' 天')));
    for (const [domain, count] of Object.entries(counts)) {
      const bar = node('div', undefined, 'wb-bar'); bar.style.width = (100 * count / rows.length) + '%';
      el('trends').append(node('p', domain + ' · ' + count), bar);
    }
    if (!allHistory) {
      const start = cutoff.toISOString().slice(0, 10);
      const prior = new Date(cutoff);
      prior.setUTCDate(prior.getUTCDate() - Number(range));
      const previousCount = data.news.filter(r => r.date >= prior.toISOString().slice(0,10) && r.date < start && includesTerms(r)).length;
      el('trends').append(node('p', '前一等长窗口 '+previousCount+' 条 · 本窗口 '+rows.length+' 条', 'wb-muted'));
    }
    if (!rows.length) el('trends').append(node('p','无匹配数据'));
    el('projects').replaceChildren(...projects.map(p => {
      const box = card(p.project, [({verified:'已验证机会',invalid:'已失效项目'}[p.verification]||'待核验线索')+' · '+p.region + ' · ' + p.stage, '业主 ' + p.owner, '预算 ' + p.budget, '信源 ' + p.grade + ' · 机会 ' + p.tier_code, '更新 ' + p.date, p.fit]);
      box.append(link(p.url,'查看信源'));
      const timeline = node('details'); timeline.append(node('summary','项目时间线'));
      p.timeline.forEach(t => { const line = node('p', t.date + ' · ' + t.stage + ' '); line.append(link(t.url,'来源')); timeline.append(line); });
      box.append(timeline); return box;
    }));
    if (!projects.length) el('projects').append(node('p','暂无匹配项目'));
    el('news').replaceChildren(...rows.map(r => {
      const box = node('article'); box.append(node('h3',r.title),node('p',r.date+' · '+r.source+' · 信源 '+r.grade,'wb-muted'),node('p',r.summary || r.analysis || '待原文核验'),link(r.url,'原始信源')); return box;
    }));
    if (!rows.length) el('news').append(node('p','暂无匹配历史新闻'));
  }
  ['range','query','company','province','industry','stage'].forEach(id => el(id).addEventListener('input', render)); render();
}
init().catch(error => el('status').textContent = error.message);
