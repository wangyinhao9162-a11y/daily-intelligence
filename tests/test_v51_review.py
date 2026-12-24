"""V5.1 tests use fixed evidence and Mock API, exclusively."""
import copy
import io
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from model_ledger import Ledger
from openai_review import review
from review_store import fingerprint, ReviewStore
import run_daily
import render_site

NOW=datetime(2026,12,24,10,tzinfo=ZoneInfo('Asia/Shanghai'))
SETTINGS=json.loads((ROOT/'config/settings.json').read_text())
CONFIG=json.loads((ROOT/'config/sources.json').read_text())
QUOTE='四川某市虚拟电厂采购公告，业主某市电力公司，预算100万元，2026年12月23日发布。'
SOURCE={'id':'S01','title':'四川某市虚拟电厂采购公告','url':'https://www.ndrc.gov.cn/example',
        'source_name':'国家发展改革委','source_kind':'官方直链','domain_id':'vpp_energy',
        'published_at':'2026-12-23T10:00:00+08:00','age_hours':24,'excerpt':QUOTE,
        'article_excerpt':QUOTE,'article_sha256':'fixture','article_status':'captured'}
INITIAL={'headline':'初步采购线索','executive_summary':'初步分析待审核。','news_items':[{'source_id':'S01','analysis':'关注采购','key_metrics':['100万元']}],
         'opportunities':[{'source_id':'S01','project':'四川某市虚拟电厂','owner':'某市电力公司','region':'四川','stage':'采购公告','budget':'100万元','tier':'A'}]}
CHECKS={key:'supported' for key in ('facts','amount','owner','stage','time','logic')}


def mock_response(payload):
    return io.BytesIO(json.dumps({'choices':[{'message':{'content':json.dumps(payload,ensure_ascii=False)}}],
        'usage':{'prompt_tokens':250,'completion_tokens':100,'prompt_tokens_details':{'cached_tokens':20}}}).encode())


def verdict(news_id, **kwargs):
    return {'id':news_id,'grade':'A','quote':QUOTE,'review':'原文支持采购事实','pending':'','conflicts':[],
            'checks':CHECKS,'facts':[{'claim':'预算100万元','quote':QUOTE}], 'final_judgment':'采购机会值得跟踪，商业价值仍需评估',**kwargs}


class V51ReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db=Path(self.temp.name)/'test.db'
        self.ledger=Ledger(self.db,NOW)
        self.data=run_daily.prepare_report(INITIAL,[SOURCE],SETTINGS,{'feeds_total':1,'feeds_ok':1},NOW,1,'deepseek','deepseek-flash')
        self.news_id=self.data['news_items'][0]['id']

    def pass_returns(self):
        return [mock_response({'reviews':[verdict(self.news_id)]}),mock_response({'headline':'GPT 采购研判','summary':'关注原文支持的虚拟电厂采购机会，商业价值待评估。','source_fingerprints':[fingerprint(SOURCE)]})]

    def test_deepseek_to_gpt_to_final_report_and_cache(self):
        with patch.dict(os.environ,{'OPENAI_API_KEY':'fixture','OPENAI_REVIEW_ENABLED':'true','DEEPSEEK_API_KEY':'fixture','REPORT_PROVIDER':'deepseek'},clear=True),patch.object(run_daily,'DB_PATH',self.db),patch.object(run_daily,'generate',return_value=json.dumps(INITIAL)),patch('openai_review.urlopen',side_effect=self.pass_returns()) as gpt:
            result=run_daily.get_report([SOURCE],SETTINGS,{'feeds_total':1,'feeds_ok':1},{},NOW,1)
        self.assertEqual(gpt.call_count,2)
        self.assertIn(QUOTE,json.loads(gpt.call_args_list[0].args[0].data.decode())['messages'][0]['content'])
        self.assertEqual(result['news_items'][0]['review_status'],'passed')
        self.assertEqual(result['opportunities'][0]['verification'],'verified')
        self.assertEqual(result['headline'],'GPT 采购研判')
        self.assertIn('gpt_final',result)
        self.assertEqual(len(self.ledger.rows()),2)
        with patch.dict(os.environ,{'OPENAI_API_KEY':'fixture','OPENAI_REVIEW_ENABLED':'true'}),patch('openai_review.urlopen') as gpt:
            again=review(copy.deepcopy(self.data),CONFIG,[SOURCE],self.ledger)
        gpt.assert_not_called()
        self.assertTrue(again['evidence_reviews'][0]['reused'])
        self.assertEqual(again['headline'],result['headline'])
        self.assertEqual(len(self.ledger.rows()),2)
        with patch.object(run_daily,'DB_PATH',self.db):
            run_daily.archive_to_db(result)
        with sqlite3.connect(self.db) as conn:
            status,record=conn.execute('SELECT status,record_json FROM review_records').fetchone()
        self.assertEqual(status,'passed')
        self.assertEqual(json.loads(record)['news_id'],self.news_id)
        markup=render_site.render_report(result,SETTINGS)
        self.assertIn('GPT 审核通过',markup)
        self.assertIn('GPT 核心研判已生成',markup)

    def test_gpt_error_and_unsupported_amount_saves_conflict(self):
        bad=verdict(self.news_id,grade='D',conflicts=['金额无依据'],checks={**CHECKS,'amount':'unsupported'},facts=[{'claim':'预算999万','quote':'999万'}])
        with patch.dict(os.environ,{'OPENAI_API_KEY':'fixture','OPENAI_REVIEW_ENABLED':'true'}),patch('openai_review.urlopen',return_value=mock_response({'reviews':[bad]})) as gpt:
            result=review(copy.deepcopy(self.data),CONFIG,[SOURCE],self.ledger)
        self.assertEqual(gpt.call_count,1)
        self.assertEqual(result['evidence_reviews'][0]['status'],'conflict')
        self.assertEqual(result['opportunities'][0]['verification'],'pending')
        self.assertNotIn('gpt_final',result)
        self.assertEqual(ReviewStore(self.db).cached(fingerprint(SOURCE),NOW.date().isoformat())['status'],'conflict')

    def test_missing_evidence_does_not_call_gpt(self):
        data=copy.deepcopy(self.data);source=data['sources'][0]
        source.update(article_excerpt='',excerpt='',article_status='body_unavailable')
        with patch.dict(os.environ,{'OPENAI_API_KEY':'fixture','OPENAI_REVIEW_ENABLED':'true'}),patch('openai_review.urlopen') as gpt:
            result=review(data,CONFIG,[source],self.ledger)
        gpt.assert_not_called()
        self.assertEqual(result['evidence_reviews'][0]['status'],'manual_review')
        self.assertNotIn('gpt_final',result)

    def test_failed_api_preserves_initial_and_blocks_same_day_retry(self):
        with patch.dict(os.environ,{'OPENAI_API_KEY':'fixture','OPENAI_REVIEW_ENABLED':'true'}),patch('openai_review.urlopen',side_effect=OSError('timeout')) as gpt:
            result=review(copy.deepcopy(self.data),CONFIG,[SOURCE],self.ledger)
            another=review(copy.deepcopy(self.data),CONFIG,[SOURCE],self.ledger)
        self.assertEqual(gpt.call_count,1)
        self.assertEqual(result['evidence_reviews'][0]['status'],'failed')
        self.assertEqual(another['evidence_reviews'][0]['status'],'failed')
        self.assertEqual(result['headline'],self.data['headline'])
        self.assertNotIn('gpt_final',result)
        self.assertEqual(self.ledger.rows()[0]['status'],'failed_or_unknown')

    def test_budget_stops_calls(self):
        with patch.dict(os.environ,{'OPENAI_MAX_INPUT_TOKENS':'50000'}):
            request = self.ledger.reserve('openai','gpt-6.1-terra','review','x'*39000,1800)
            self.ledger.finish(request,'success',(39000,0,1800))
        with patch.dict(os.environ,{'OPENAI_API_KEY':'fixture','OPENAI_REVIEW_ENABLED':'true'}),patch('openai_review.urlopen') as gpt:
            result=review(copy.deepcopy(self.data),CONFIG,[SOURCE],self.ledger)
        gpt.assert_not_called()
        self.assertEqual(result['evidence_reviews'][0]['status'],'pending')
        self.assertNotIn('gpt_final',result)

    def test_current_changed_analysis_not_silently_reused(self):
        with patch.dict(os.environ,{'OPENAI_API_KEY':'fixture','OPENAI_REVIEW_ENABLED':'true'}),patch('openai_review.urlopen',side_effect=self.pass_returns()):
            review(copy.deepcopy(self.data),CONFIG,[SOURCE],self.ledger)
        adjusted=copy.deepcopy(self.data)
        adjusted['news_items'][0]['analysis']='新判断'
        with patch.dict(os.environ,{'OPENAI_API_KEY':'fixture','OPENAI_REVIEW_ENABLED':'true'}),patch('openai_review.urlopen') as gpt:
            result=review(adjusted,CONFIG,[SOURCE],self.ledger)
        gpt.assert_not_called()
        self.assertEqual(result['evidence_reviews'][0]['status'],'manual_review')
        self.assertNotIn('gpt_final',result)
