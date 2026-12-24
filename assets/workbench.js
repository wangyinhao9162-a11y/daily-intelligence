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
  options('province', data.projects.map(p => p.region));
  options('stage', data.projects.map(p => p.stage));
  function render() {
    const cutoff = new Date(last + 'T00:00:00Z');
    cutoff.setUTCDate(cutoff.getUTCDate() - Number(el('range').value) + 1);
    const query = (el('query').value + ' ' + el('company').value).trim().toLowerCase().split(/\s+/).filter(Boolean);
    const matches = row => row.date >= cutoff.toISOString().slice(0, 10) && query.every(q => Object.values(row).join(' ').toLowerCase().includes(q));
    const rows = data.news.filter(matches);
    const projects = data.projects.filter(p => matches(p) && (!el('province').value || p.region === el('province').value) && (!el('stage').value || p.stage === el('stage').value));
    el('status').textContent = '截至 ' + last + ' · 归档实际记录';
    el('kpis').replaceChildren(...[['新闻', rows.length], ['官方信源 S/A', rows.filter(r => ['S','A'].includes(r.grade)).length], ['项目线索', projects.length]].map(([label,count]) => { const box = card(label, []); box.append(node('div', String(count), 'wb-kpi')); return box; }));
    const counts = {};
    rows.forEach(r => counts[r.domain || '其他'] = (counts[r.domain || '其他'] || 0) + 1);
    el('trends').replaceChildren(node('p', '归档新闻数量（条） · 来源：历史日报 · ' + el('range').value + ' 天'));
    for (const [domain, count] of Object.entries(counts)) {
      const bar = node('div', undefined, 'wb-bar'); bar.style.width = (100 * count / rows.length) + '%';
      el('trends').append(node('p', domain + ' · ' + count), bar);
    }
    if (!rows.length) el('trends').append(node('p','无匹配数据'));
    el('projects').replaceChildren(...projects.map(p => {
      const box = card(p.project, [p.region + ' · ' + p.stage, '业主 ' + p.owner, '预算 ' + p.budget, '信源 ' + p.grade + ' · 机会 ' + p.tier_code, '更新 ' + p.date, p.fit]);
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
  ['range','query','company','province','stage'].forEach(id => el(id).addEventListener('input', render)); render();
}
init().catch(error => el('status').textContent = error.message);
