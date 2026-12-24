"""Build a compact, public historical index from existing editions."""
import json
import hashlib
from pathlib import Path
from evidence import source_grade
from collect_news import safe_url, title_key


def build_index(base, entries):
    config_path = base / 'config/sources.json'
    if not config_path.exists():
        return
    config = json.loads(config_path.read_text())
    watchlist = json.loads((base / 'config/watchlist.json').read_text())
    news, projects, editions = [], {}, []
    for day, report in reversed(entries):
        editions.append({'date': day, 'headline': report.get('headline', ''), 'summary': report.get('executive_summary', ''), 'url': f'reports/{day}/index.html'})
        for row in report.get('news_items', []):
            url = safe_url(row.get('source_url', ''))
            if not url:
                continue
            news.append({'date': day, 'title': row.get('title', ''), 'domain': row.get('domain_id', row.get('domain', '')), 'source': row.get('source_name', ''), 'url': url, 'summary': row.get('summary', ''), 'analysis': row.get('analysis', ''), 'risk': row.get('risk', ''), 'next_step': row.get('next_step', ''), 'grade': source_grade(row, config)})
        for row in report.get('opportunities', []):
            url = safe_url(row.get('source', ''))
            title = row.get('project', '')
            if not url or not title:
                continue
            key = hashlib.sha256(title_key(title).encode()).hexdigest()[:16]
            project = projects.setdefault(key, {'id': key, 'timeline': []})
            project.update({k: row.get(k, '待核验') for k in ('project', 'region', 'owner', 'stage', 'budget', 'fit', 'tier_code')})
            project.update(date=day, url=url, grade=source_grade(row, config))
            project['timeline'].append({'date': day, 'stage': project['stage'], 'url': url})
    data = {'editions': editions[::-1], 'news': news[::-1], 'projects': list(projects.values()), 'companies': [name for key, names in watchlist.items() if key.endswith('_entities') for name in names]}
    (base / 'reports/workbench.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n')
