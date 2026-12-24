import json
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from evidence import source_grade, review_record, validate_batch

class V5(unittest.TestCase):
    def test_source_grade_and_conflict(self):
        config = json.loads((ROOT/'config/sources.json').read_text())
        source = {'url':'https://www.ndrc.gov.cn/example','excerpt':'采购公告金额100万元', 'article_status':'captured'}
        self.assertEqual(source_grade(source,config),'S')
        self.assertEqual(source_grade({'url':'https://www.ndrc.gov.cn.evil.com/'},config),'C')
        item = {'id':'N1','title':'采购公告','source_url':source['url']}
        good = {'grade':'A','quote':'100万元'}
        self.assertEqual(review_record(item,source,good,config)['review_grade'],'A')
        self.assertEqual(review_record(item,source,{**good,'conflicts':['金额']},config)['review_grade'],'C')
        self.assertEqual(review_record(item,source,{**good,'quote':'999万元'},config)['review_grade'],'C')

    def test_batch_rejects_unknown_evidence(self):
        with self.assertRaises(ValueError):
            validate_batch({'news_items':[{'source_id':'bad'}]}, [{'id':'S01'}])

    def test_index_includes_archives(self):
        data=json.loads((ROOT/'reports/workbench.json').read_text())
        self.assertEqual(len(data['editions']),len(list((ROOT/'reports').glob('*/report.json'))))
