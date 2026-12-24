"""Build a compact, public historical index from existing editions."""
import json
from pathlib import Path
import sqlite3
from evidence import source_grade
from collect_news import safe_url
from project_identity import identity, update_project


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
            key = identity(row)
            project = projects.setdefault(key, {'id': key, 'timeline': []})
            update_project(project, row, day, url, source_grade(row, config))
    data = {'editions': editions[::-1], 'news': news[::-1], 'projects': list(projects.values()), 'companies': [name for key, names in watchlist.items() if key.endswith('_entities') for name in names]}
    db = base / 'data/intelligence.db'
    data['model_usage'] = []
    if db.is_file():
        with sqlite3.connect(f'file:{db}?mode=ro', uri=True) as conn:
            conn.row_factory = sqlite3.Row
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='model_usage'").fetchone():
                data['model_usage'] = [dict(row) for row in conn.execute("SELECT day, requested_at, provider, model, scenario, input_tokens, cached_tokens, output_tokens, price_json, reserved_usd, cost_usd, status FROM model_usage ORDER BY requested_at DESC LIMIT 200")]
    (base / 'reports/workbench.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n')
