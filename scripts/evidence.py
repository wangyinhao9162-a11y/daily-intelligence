"""Conservative source classification and evidence review; historical records stay intact."""
import json
from urllib.parse import urlsplit


def source_grade(row, config):
    url = row.get('url') or row.get('source_url') or row.get('source') or ''
    host = urlsplit(url).hostname or ''
    if urlsplit(url).scheme not in ('http', 'https') or not host:
        return 'D'
    if host == 'news.google.com' or row.get('source_kind') == '聚合线索':
        return 'C'
    for group, grade in [('priority_1_official', 'S'), ('company_official', 'A'), ('priority_2_media', 'B'), ('priority_3_industry', 'B')]:
        for entry in config.get(group, []):
            trusted = urlsplit(entry['url']).hostname
            if trusted and (host == trusted or host.endswith('.' + trusted)):
                return grade
    return 'C'


def review_record(item, source, verdict, config):
    grade = source_grade(source, config)
    verdict = verdict if isinstance(verdict, dict) else {}
    excerpt = source.get('article_excerpt') or source.get('excerpt', '')
    quote = verdict.get('quote', '')
    supported = isinstance(quote, str) and bool(quote.strip()) and quote in excerpt
    conflicts = verdict.get('conflicts', [])
    conflicts = conflicts if isinstance(conflicts, list) else []
    requested = verdict.get('grade')
    level = 'C'
    if requested == 'D':
        level = 'D'
    elif supported and grade in ('S', 'A') and not conflicts and requested in ('A', 'B'):
        level = requested if source.get('article_status') == 'captured' else 'B'
    elif supported and grade == 'B' and not conflicts and requested in ('A', 'B'):
        level = 'C'  # independent evidence still required
    return {'news_id': item['id'], 'title': item['title'], 'url': item['source_url'],
            'published_at': item.get('published_at', ''), 'source_name': item.get('source_name', ''),
            'excerpt': excerpt, 'source_grade': grade, 'review_grade': level,
            'deepseek_conclusion': item.get('analysis', ''), 'gpt_review': verdict.get('review', ''),
            'quote': quote if supported else '', 'conflicts': conflicts,
            'final_conclusion': '原文摘录支持部分判断，仍需人工核实' if level in ('A', 'B') else '待人工核验',
            'pending': verdict.get('pending', '') or item.get('next_step', '')}


def validate_batch(payload, candidates):
    valid = {row['id'] for row in candidates}
    rows = payload.get('news_items')
    if not isinstance(rows, list) or not rows:
        raise ValueError('缺少候选筛选结果')
    for row in rows:
        if not isinstance(row, dict) or row.get('source_id') not in valid:
            raise ValueError('无效信源编号')
        for field in ('analysis', 'risk', 'next_step'):
            if field in row and not isinstance(row[field], str):
                raise ValueError('无效分析字段')
    return payload
