"""Fetch public article bodies without bypassing access controls."""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from collect_news import host_matches, safe_url, title_key
from evidence import source_grade

MAX_BODY = 2_000_000
BLOCKED = {'script', 'style', 'nav', 'header', 'footer', 'aside', 'noscript', 'form'}
CONTENT = {'article', 'main'}
BODY_IDS = {'article', 'article-content', 'article_content', 'content', '正文', 'trs_editor', 'article-body'}


class ArticleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.parts = []
        self.title = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        if tag == 'title':
            self.in_title = True
        if tag in {'br', 'img', 'meta', 'link', 'input', 'hr', 'source', 'wbr'}:
            return
        attrs = dict(attrs)
        content = tag in CONTENT or bool(set((attrs.get('class', '') + ' ' + attrs.get('id', '')).lower().split()) & BODY_IDS)
        self.stack.append((tag, content, tag in BLOCKED))

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)
        if any(content for _, content, _ in self.stack) and not any(blocked for _, _, blocked in self.stack):
            if text := ' '.join(data.split()):
                self.parts.append(text)


def parse_article(html):
    parser = ArticleParser()
    parser.feed(html)
    return ' '.join(parser.parts), ' '.join(parser.title)


def approved_hosts(config):
    groups = ('priority_1_official', 'company_official', 'priority_2_media', 'priority_3_industry', 'direct_feeds')
    return {urlsplit(row['url']).hostname for group in groups for row in config.get(group, []) if row.get('url')}


def allowed(url, hosts):
    return bool(safe_url(url) and urlsplit(url).scheme == 'https' and host_matches(url, hosts))


def capture_article(row, config, cache_dir, opener=None):
    url = row['url']
    hosts = approved_hosts(config)
    aggregate = row.get('source_kind') == '聚合线索' and allowed(url, {'news.google.com'})
    if not aggregate and not allowed(url, hosts):
        return {'article_status': 'unresolved_aggregate' if row.get('source_kind') == '聚合线索' else 'unapproved_host'}

    class RestrictedRedirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if not allowed(newurl, hosts | ({'news.google.com'} if aggregate else set())):
                raise OSError('redirect outside source allowlist')
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    path = Path(cache_dir) / (hashlib.sha256(url.encode()).hexdigest() + '.json')
    try:
        if path.is_file():
            saved = json.loads(path.read_text())
            if saved.get('url') == url and saved.get('text') and saved.get('retrieved_at'):
                age=datetime.now(timezone.utc)-datetime.fromisoformat(saved['retrieved_at'])
                if age <= timedelta(hours=1):
                    return saved
        opener = opener or build_opener(RestrictedRedirect())
        with opener.open(Request(url, headers={'User-Agent': 'DailyIntelligence/5.0'}), timeout=8) as response:
            if not allowed(response.geturl(), hosts):
                if aggregate and allowed(response.geturl(), {'news.google.com'}):
                    return {'article_status': 'unresolved_aggregate'}
                raise OSError('unexpected destination')
            if response.headers.get_content_type() != 'text/html':
                return {'article_status': 'unsupported_format'}
            body = response.read(MAX_BODY + 1)
            if len(body) > MAX_BODY:
                return {'article_status': 'too_large'}
            text, title = parse_article(body.decode(response.headers.get_content_charset() or 'utf-8', errors='replace'))
        if len(text) < 100:
            return {'article_status': 'body_unavailable'}
        if title_key(row['title'])[:12] not in title_key(title + text):
            return {'article_status': 'title_mismatch'}
        saved = {'article_status': 'captured', 'url': url, 'text': text, 'article_url': response.geturl(),
                 'retrieved_at': datetime.now(timezone.utc).isoformat(), 'article_sha256': hashlib.sha256(text.encode()).hexdigest()}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(saved, ensure_ascii=False))
        return saved
    except (OSError, ValueError, UnicodeError, LookupError):
        return {'article_status': 'unresolved_aggregate' if aggregate else 'fetch_failed'}


def enrich_candidates(candidates, config, cache_dir):
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(lambda row: capture_article(row, config, cache_dir), candidates))
    for row, result in zip(candidates, results):
        row.update({key: value for key, value in result.items() if key not in {'text', 'url'}})
        if result.get('text'):
            row['article_excerpt'] = result['text'][:900]
            if result.get('article_url') != row['url']:
                row['aggregator_url'] = row['url']
                row['url'] = result['article_url']
                row['source_kind'] = '官方直链' if source_grade({**row, 'source_kind': '信源直链'}, config) == 'S' else '信源直链'
    return candidates


def independent_evidence(primary, candidates, config, quote):
    """Only exact corroborating quotations across independently configured publishers."""
    if not isinstance(quote, str) or len(quote.strip()) < 8:
        return []
    primary_host = publisher(primary, config)
    if not primary_host or source_grade(primary, config) not in ('S', 'A', 'B'):
        return []
    match = []
    primary_text = primary.get('article_excerpt', '')
    if quote not in primary_text:
        return []
    for candidate in candidates:
        other = publisher(candidate, config)
        if not other or other == primary_host or source_grade(candidate, config) not in ('S', 'A', 'B'):
            continue
        if quote in candidate.get('article_excerpt', '') and title_key(primary['title'])[:8] in title_key(candidate['title'] + candidate.get('article_excerpt', '')):
            match.append({'url': candidate['url'], 'source_name': candidate.get('source_name', ''), 'quote': quote, 'publisher': other})
    return match


def publisher(row, config):
    for group in ('priority_1_official', 'company_official', 'priority_2_media', 'priority_3_industry'):
        for source in config.get(group, []):
            host = urlsplit(source['url']).hostname
            if host and host_matches(row['url'], {host}):
                return source.get('publisher_group', host)
    return ''
