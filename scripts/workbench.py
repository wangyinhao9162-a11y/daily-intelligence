"""Build a compact, public historical index from existing editions."""
import json
from pathlib import Path
import sqlite3
from evidence import source_grade
from collect_news import safe_url
from project_identity import identity, update_project
from review_store import STATUS_LABELS
from model_ledger import price_table
from review_limits import review_limits, openai_partitions, CONFIG_ERRORS
import hashlib


def build_index(base, entries):
    config_path = base / 'config/sources.json'
    if not config_path.exists():
        return
    config = json.loads(config_path.read_text())
    watchlist = json.loads((base / 'config/watchlist.json').read_text())
    news, projects, editions, reviews = [], {}, [], []
    for day, report in reversed(entries):
        editions.append({'date': day, 'screened': len(report.get('news_items', [])) if (report.get('generation') or {}).get('provider') == 'deepseek' else None, 'headline': report.get('headline', ''), 'summary': report.get('executive_summary', ''), 'url': f'reports/{day}/index.html'})
        recorded = {r.get('news_id'):r for r in report.get('evidence_reviews', []) if r.get('status') in STATUS_LABELS}
        for row in report.get('news_items', []):
            url = safe_url(row.get('source_url', ''))
            if not url:
                continue
            audit = recorded.get(row.get('id'), {})
            news_id = row.get('id') or 'legacy-' + hashlib.sha256((day+url+row.get('title','')).encode()).hexdigest()[:16]
            review_status = audit.get('status', 'pending')
            reviews.append({'date':day,'news_id':news_id,'title':row.get('title',''),'url':url,'domain':row.get('domain_id',row.get('domain','')),'source_grade':source_grade(row,config),'status':review_status,**audit})
            news.append({'review_status':review_status,'review_evidence':audit.get('quote',''),'gpt_judgment':audit.get('final_judgment','') if review_status=='passed' else '', 'date': day, 'title': row.get('title', ''), 'domain': row.get('domain_id', row.get('domain', '')), 'source': row.get('source_name', ''), 'url': url, 'summary': row.get('summary', ''), 'analysis': row.get('analysis', ''), 'risk': row.get('risk', ''), 'next_step': row.get('next_step', ''), 'grade': source_grade(row, config)})
        for row in report.get('opportunities', []):
            url = safe_url(row.get('source', ''))
            title = row.get('project', '')
            if not url or not title:
                continue
            key = identity(row)
            project = projects.setdefault(key, {'id': key, 'timeline': []})
            update_project(project, row, day, url, source_grade(row, config))
            if project.get('url') == url:
                project['verification'] = row.get('verification','pending')
    data = {'editions': editions[::-1], 'news': news[::-1], 'projects': list(projects.values()), 'companies': [name for key, names in watchlist.items() if key.endswith('_entities') for name in names]}
    db = base / 'data/intelligence.db'
    data['model_usage'] = []
    data['reviews'] = reviews[::-1]
    price=price_table()['openai']
    try:
        budget = float(review_limits(price).budget)
        total, _, consultation = map(float, openai_partitions(price))
    except CONFIG_ERRORS:
        budget = total = consultation = None
    data['review_budget'] = {'total':total,'automatic':budget,'interaction':consultation}
    data['openai_cumulative_cost_usd'] = 0
    data['daily_model_totals'] = []
    if db.is_file():
        with sqlite3.connect(f'file:{db}?mode=ro', uri=True) as conn:
            conn.row_factory = sqlite3.Row
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='review_records'").fetchone():
                by_id = {(r['date'],r['news_id']):r for r in data['reviews']}
                for entry in conn.execute('SELECT report_date,record_json FROM review_records'):
                    record = json.loads(entry['record_json']); record['date']=entry['report_date']
                    by_id[(record['date'],record['news_id'])]=record
                data['reviews']=sorted(by_id.values(),key=lambda r:r['date'],reverse=True)
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='model_usage'").fetchone():
                data["openai_cumulative_cost_usd"] = conn.execute("SELECT COALESCE(SUM(cost_usd),0) FROM model_usage WHERE provider='openai'").fetchone()[0]
                data['daily_model_totals'] = [dict(row) for row in conn.execute("""
                    SELECT day, provider, scenario, COUNT(*) AS calls,
                           SUM(input_tokens) AS input_tokens, SUM(output_tokens) AS output_tokens,
                           SUM(CASE WHEN status='success' THEN 0 ELSE MAX(reserved_usd-COALESCE(cost_usd,0),0) END) AS unresolved_usd,
                           SUM(cost_usd) AS cost_usd, COUNT(cost_usd) AS settled,
                           SUM(CASE WHEN status='success' AND cost_usd BETWEEN 0 AND reserved_usd THEN 0 ELSE 1 END) AS abnormal
                    FROM model_usage GROUP BY day, provider, scenario ORDER BY day DESC
                """)]
                data['model_usage'] = [dict(row) for row in conn.execute("SELECT day, requested_at, provider, model, scenario, input_tokens, cached_tokens, output_tokens, price_json, reserved_usd, cost_usd, status FROM model_usage ORDER BY requested_at DESC LIMIT 200")]
    by_url={(r['date'],r['url']):r for r in data['reviews']}
    for row in data['news']:
        audit=by_url.get((row['date'],row['url']),{})
        row['review_status']=audit.get('status','pending')
        row['review_evidence']=audit.get('quote','')
        row['gpt_judgment']=audit.get('final_judgment','') if row['review_status']=='passed' else ''
    (base / 'reports/workbench.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n')
