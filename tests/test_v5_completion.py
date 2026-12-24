import io
import json
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime
from email.message import Message
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from article_evidence import capture_article, independent_evidence, parse_article
from collect_news import generate
from model_ledger import Ledger, BudgetExceeded
from project_identity import identity, update_project, province_of

CONFIG = {'priority_2_media': [{'url': 'https://news.example.org', 'publisher_group': 'publisher1'}, {'url': 'https://industry.example.org', 'publisher_group': 'publisher2'}, {'url': 'https://copy.example.org', 'publisher_group': 'publisher1'}]}
NOW = datetime(2026, 12, 24, 10, tzinfo=ZoneInfo('Asia/Shanghai'))


class Response(io.BytesIO):
    def __init__(self, body, url):
        super().__init__(body)
        self.url = url
        self.headers = Message()
        self.headers['Content-Type'] = 'text/html; charset=utf-8'

    def geturl(self):
        return self.url


class ArticleTests(unittest.TestCase):
    def test_extract_cache_and_reject_unknown_host(self):
        text = '某市虚拟电厂项目采购公告，具体建设内容包括负荷管理系统。' * 8
        html = f'<html><title>某市虚拟电厂项目采购公告</title><nav>导航</nav><article><p>{text}</p><script>脚本</script></article></html>'
        row = {'url': 'https://news.example.org/1', 'title': '某市虚拟电厂项目采购公告'}
        from unittest.mock import Mock
        opener = Mock()
        opener.open.return_value = Response(html.encode(), row['url'])
        with tempfile.TemporaryDirectory() as temp:
            captured = capture_article(row, CONFIG, temp, opener)
            self.assertEqual(captured['article_status'], 'captured')
            self.assertEqual(captured['text'], text)
            self.assertEqual(capture_article(row, CONFIG, temp, opener), captured)
            self.assertEqual(opener.open.call_count, 1)
            self.assertEqual(capture_article({**row, 'url': 'https://evil.example/1'}, CONFIG, temp, opener)['article_status'], 'unapproved_host')
            opener.open.return_value = Response(html.encode(), 'https://evil.example/1')
            self.assertEqual(capture_article({**row, 'url': 'https://news.example.org/2'}, CONFIG, temp, opener)['article_status'], 'fetch_failed')

    def test_independent_publisher_and_exact_quote(self):
        fact = '该虚拟电厂项目采购公告已正式发布'
        one = {'title': '某市虚拟电厂项目采购公告', 'url': 'https://news.example.org/1', 'article_excerpt': fact}
        other = {**one, 'url': 'https://industry.example.org/2'}
        copy = {**one, 'url': 'https://copy.example.org/3'}
        self.assertEqual([x['url'] for x in independent_evidence(one, [other, copy], CONFIG, fact)], [other['url']])
        self.assertEqual(independent_evidence(one, [other], CONFIG, '不存在的关键事实'), [])


class LedgerTests(unittest.TestCase):
    def test_provider_usage_and_budget(self):
        with tempfile.TemporaryDirectory() as temp:
            ledger = Ledger(Path(temp) / 'data.db', NOW)
            original = {'usage': {'prompt_tokens': 1000, 'prompt_cache_hit_tokens': 100, 'completion_tokens': 300}, 'choices': [{'message': {'content': '{"ok":true}'}}]}
            with patch('collect_news.post_json', return_value=original):
                self.assertEqual(generate('deepseek', 'deepseek-flash', 'mock', 'fixture', ledger), '{"ok":true}')
            row = ledger.rows()[0]
            self.assertEqual(row['status'], 'success')
            self.assertAlmostEqual(row['cost_usd'], (900*.3 + 100*.006 + 300*1.2)/1e6)
            with patch('collect_news.post_json', side_effect=RuntimeError('timeout')):
                with self.assertRaises(RuntimeError):
                    generate('deepseek', 'deepseek-flash', 'mock', 'fixture', ledger)
            self.assertIn('failed_or_unknown', {r['status'] for r in ledger.rows()})
            with self.assertRaises(BudgetExceeded):
                ledger.reserve('deepseek', 'unknown', 'daily', 'fixture', 100)
            with self.assertRaises(BudgetExceeded):
                ledger.reserve('deepseek', 'deepseek-flash', 'daily', 'x'*500000, 4096)

    def test_gemini_usage_and_price_transition(self):
        with tempfile.TemporaryDirectory() as temp:
            ledger = Ledger(Path(temp)/'data.db', NOW.replace(year=2027, month=1, day=1))
            raw = {'usageMetadata': {'promptTokenCount': 100, 'cachedContentTokenCount': 10, 'candidatesTokenCount': 20, 'thoughtsTokenCount': 30}, 'candidates': [{'content': {'parts': [{'text': '{}'}]}}]}
            with patch('collect_news.post_json', return_value=raw):
                generate('gemini','gemini-3.8-flash','mock','fixture',ledger)
            row = ledger.rows()[0]
            self.assertEqual(row['output_tokens'],50)
            self.assertAlmostEqual(row['cost_usd'],(90*1.5+10*.15+50*7.5)/1e6)


class ProjectTests(unittest.TestCase):
    def test_stage_correlation_and_distinct_owner(self):
        base = {'project':'四川某市虚拟电厂建设项目招标公告','region':'四川','owner':'真实业主','tier_code':'A','stage':'公开招标','budget':'100万元'}
        next_row = {**base, 'project':'四川某市虚拟电厂建设项目中标公示','stage':'中标公示'}
        self.assertEqual(identity(base), identity(next_row))
        self.assertNotEqual(identity(base), identity({**next_row,'owner':'其他业主'}))
        project = {'timeline': []}
        update_project(project, base,'2026-12-01','https://example.org/1','S')
        update_project(project, next_row,'2026-12-02','https://example.org/2','S')
        update_project(project,{**next_row,'stage':'待原文核验','tier_code':'C'},'2026-12-03','https://example.org/3','C')
        self.assertEqual(project['stage'],'中标公示')
        self.assertEqual(project['province'],'四川')
        self.assertEqual(len(project['timeline']),3)
        self.assertEqual(province_of('西南'),'')

class OpenAIReviewTests(unittest.TestCase):
    def test_review_records_usage_and_independent_source(self):
        from openai_review import review
        quote = '某市虚拟电厂项目采购公告已经正式发布'
        source = {'id':'S01','url':'https://news.example.org/1','title':'某市虚拟电厂项目采购公告','excerpt':quote,'article_excerpt':quote,'article_status':'captured','source_name':'媒体甲'}
        other = {**source,'id':'S02','url':'https://industry.example.org/1','source_name':'媒体乙'}
        item = {'id':'N1','source_id':'S01','domain_id':'vpp_energy','title':source['title'],'source_url':source['url'],'analysis':'关注采购','source_name':'媒体甲'}
        result = {'choices':[{'message':{'content':json.dumps({'reviews':[{'id':'N1','grade':'B','quote':quote,'review':'有证据','conflicts':[]}]})}}], 'usage':{'prompt_tokens':100,'completion_tokens':30,'prompt_tokens_details':{'cached_tokens':10}}}
        with tempfile.TemporaryDirectory() as temp:
            ledger=Ledger(Path(temp)/'ledger.db',NOW)
            with patch.dict('os.environ',{'OPENAI_API_KEY':'mock','OPENAI_REVIEW_ENABLED':'true'}), patch('openai_review.urlopen',return_value=io.BytesIO(json.dumps(result).encode())):
                data=review({'sources':[source],'news_items':[item],'generation':{'provider':'deepseek'}},CONFIG,[source,other],ledger)
            self.assertEqual(data['evidence_reviews'][0]['review_grade'],'B')
            self.assertEqual(data['evidence_reviews'][0]['independent_sources'][0]['url'],other['url'])
            self.assertEqual(ledger.rows()[0]['status'],'success')
