"""One-shot verification of the pre-existing DeepSeek lead from 2026-12-04."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from article_evidence import capture_article
from evidence import source_grade
from model_ledger import Ledger
from openai_review import review
from publication_gate import PATTERNS, credentials
from review_store import archive_reviews, init_review_db

URL = 'https://www.ndrc.gov.cn/xxgk/zcfb/tz/202612/t20261201_1409184_ext.html'


def main():
    if not os.environ.get('OPENAI_API_KEY'):
        print('No existing OpenAI credential available; no calls made.')
        raise SystemExit(2)
    base = Path(__file__).resolve().parents[1]
    settings = json.loads((base / 'config/sources.json').read_text())
    data = json.loads((base / 'reports/2026-12-04/report.json').read_text())
    assert data['generation']['provider'] == 'deepseek'
    news, = [n for n in data['news_items'] if n.get('source_id') == 'S17']
    assert '两部门发文推动虚拟电厂常态化规模化入市交易' in news['title']
    original = {'url': URL, 'title': '关于印发《虚拟电厂参与电力市场交易工作指引》的通知', 'source_kind': '官方直链'}
    with TemporaryDirectory() as temp:
        captured = capture_article(original, settings, temp)
    text = captured.get('text', '')
    assert captured['article_status'] == 'captured' and captured['article_url'] == URL
    assert all(s in text for s in ('国家发展改革委办公厅','国家能源局综合司','发改办能源〔2026〕814号',
                                   '2026年11月20日','常态化规模化参与电力市场'))
    source = {**original, 'id': 'S17', 'published_at':'2026-12-01',
              'article_status':'captured', 'article_sha256':captured['article_sha256'], 'article_excerpt':text[:900]}
    assert source_grade(source, settings) == 'S'
    data.update(sources=[source], news_items=[{**news,'source_url':URL,
                'source_name':'国家发展改革委办公厅、国家能源局综合司','published_at':'2026-12-01'}], opportunities=[])
    output = Path(os.environ['RUNNER_TEMP']) / 'review-once-output'
    output.mkdir(exist_ok=False)
    ledger = Ledger(output / 'audit.db', enforce_clock=True)
    updated = review(data, settings, ledger=ledger)
    with ledger.connect() as conn:
        init_review_db(conn)
        archive_reviews(conn, updated)
        assert conn.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    requests = ledger.rows()
    assert len(requests) <= 2
    usage = [{k:row[k] for k in ('model','status','input_tokens','cached_tokens','output_tokens','cost_usd','reserved_usd')} for row in requests]
    result = {'source':URL,'archived_candidate':'2026-12-04/S17','source_grade':'S',
              'evidence':updated.get('evidence_reviews', []),'final_synthesis':bool(updated.get('gpt_final')),
              'usage':usage,'sqlite_integrity':'ok'}
    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
    for path in output.iterdir():
        content = path.read_bytes()
        if any(p.search(content) for p in PATTERNS) or any(value in content for value in credentials()):
            raise SystemExit('Credential scan blocked trial artifacts')
    evidence = result['evidence']
    print(json.dumps({'source':URL,'audit_status':[r.get('status') for r in evidence],
                      'final_synthesis':result['final_synthesis'],'usage':usage,'sqlite_integrity':'ok'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
