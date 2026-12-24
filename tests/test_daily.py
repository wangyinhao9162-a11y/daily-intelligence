"""Offline regression tests for evidence grounding and same-day recovery."""
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import collect_news
import run_daily
import validate_report

SETTINGS = run_daily.read_json(ROOT / "config/settings.json")
NOW = datetime(2026, 12, 3, 9, 17, tzinfo=run_daily.TZ_SH)
CAPTURE = {"feeds_total": 8, "feeds_ok": 6}


def candidate(index=1, domain="grid_digital", official=False, hours=2):
    return {
        "id": f"S{index:02}", "domain_id": domain,
        "title": f"配网台区采购公告 {index}（200万元）", "excerpt": "四川配网工程",
        "published_at": (NOW - timedelta(hours=hours)).isoformat(), "age_hours": hours,
        "url": (f"https://www.ndrc.gov.cn/test/{index}" if official else f"https://news.google.com/test/{index}"),
        "source_name": "测试信源", "source_kind": "官方直链" if official else "聚合线索",
    }


def choice(index=1):
    return {"source_id": f"S{index:02}", "analysis": "关注配网采购", "key_metrics": ["200万元", "999万元"]}


class DailyTests(unittest.TestCase):
    def test_reads_rss_dates_and_drops_future_and_stale(self):
        def entry(title, pubdate, url):
            return f"<item><title>{title}</title><link>{url}</link><pubDate>{pubdate}</pubDate></item>"
        body = (
            "<rss><channel>"
            + entry("保留", "Thu, 03 Dec 2026 00:00:00 GMT", "https://www.nea.gov.cn/example")
            + entry("未来", "Thu, 03 Dec 2026 02:00:00 GMT", "https://www.nea.gov.cn/future")
            + entry("过期", "Sat, 28 Nov 2026 07:00:00 GMT", "https://www.nea.gov.cn/old")
            + entry("非法链接", "Thu, 03 Dec 2026 00:00:00 GMT", "javascript:example")
            + "</channel></rss>"
        ).encode()
        rows = collect_news.read_feed(body, {"domain": "vpp_energy"}, NOW, timedelta(hours=72), {"nea.gov.cn"})
        self.assertEqual([(row["title"], row["source_kind"]) for row in rows], [("保留", "官方直链")])

    def test_official_policy_index_keeps_the_direct_article(self):
        feed = {"domain": "vpp_energy", "name": "发改委",
                "url": "https://www.ndrc.gov.cn/xxgk/zcfb/tz/", "terms": ["虚拟电厂"]}
        body = ('<a href="./202612/t20261202_123.html">虚拟电厂交易通知</a>'
                '<a href="https://example.org/xwdt/tzgg/202612/t20261202_999.html">虚拟电厂仿冒链接</a>'
                '<a href="./202612/t20261202_456.html">农业政策</a>').encode()
        items = collect_news.policy_candidates(body, feed, NOW, timedelta(hours=72))
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["published_at"], "2026-12-02")
        self.assertEqual(items[0]["source_kind"], "官方直链")

    def test_publish_independent_research_when_sources_are_unavailable(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "assets").symlink_to(ROOT / "assets", target_is_directory=True)
            for page in ("workbench.html", "assistant.html", "review.html", "costs.html"):
                (base / page).symlink_to(ROOT / page)
            folder = base / "reports/2026-12-03"
            with patch.object(run_daily, "BASE_DIR", base), patch.object(run_daily, "DB_PATH", base / "data/test.db"), \
                    patch.object(validate_report, "BASE", base):
                data = run_daily.prepare_report({}, [], SETTINGS, CAPTURE, NOW, 3, "rss", "")
                self.assertEqual(data["generation"]["status"], "research_only")
                self.assertTrue(data["research"]["finding"])
                self.assertEqual(data["news_items"], [])
                run_daily.publish(data, folder, SETTINGS)
                validate_report.validate("2026-12-03")

    def test_news_uses_evidence_fields_and_distinct_domains(self):
        candidates = [candidate(), candidate(2), candidate(3, "market", hours=29), candidate(4, "ai_tech")]
        payload = {"news_items": [choice(1), choice(2), choice(3), choice(4), {"source_id": "S99"}]}
        report = run_daily.prepare_report(payload, candidates, SETTINGS, CAPTURE, NOW, 3, "gemini", "test-model")
        items = report["news_items"]
        self.assertEqual([row["source_id"] for row in items], ["S01", "S04", "S03", "S02"])
        self.assertEqual(items[0]["key_metrics"], ["200万元"])
        self.assertEqual(items[0]["title"], candidates[0]["title"])
        self.assertEqual(items[2]["window"], "72小时补充")
        self.assertEqual(report["coverage"]["fresh"], 3)
        self.assertIn("Gemini", report["verification_status"])

    def test_opportunities_require_official_evidence(self):
        row = {"project": "四川配网工程", "region": "四川", "owner": "杜撰业主",
               "tier": "A", "stage": "采购公告", "budget": "200万元"}
        payload = {"news_items": [choice()], "opportunities": [
            {**row, "source_id": "S01"}, {**row, "source_id": "S02"},
            {**row, "source_id": "S03", "stage": "中标公示"}, {**row, "source_id": "S99"},
        ]}
        report = run_daily.prepare_report(payload, [candidate(), candidate(2, official=True), candidate(3, official=True)],
                                          SETTINGS, CAPTURE, NOW, 3, "deepseek", "test")
        opps = report["opportunities"]
        self.assertEqual([(opp["tier_code"], opp["budget"]) for opp in opps],
                         [("C", "待核验"), ("A", "200万元"), ("C", "待核验")])
        self.assertEqual(opps[1]["owner"], "待核验")

    def test_gemini_quota_falls_back_to_deepseek(self):
        answer = {"headline": "配网采购动态", "executive_summary": "公开标题提供采购线索", "news_items": [choice()]}
        with patch.dict(os.environ, {"REPORT_PROVIDER": "gemini", "GEMINI_API_KEY": "fixture", "DEEPSEEK_API_KEY": "fixture"}, clear=True), \
                patch.object(run_daily, "generate", side_effect=[RuntimeError("HTTP 429"), json.dumps(answer)]) as generate:
            data = run_daily.get_report([candidate()], SETTINGS, CAPTURE, {}, NOW, 3)
        self.assertEqual([call.args[0] for call in generate.call_args_list], ["gemini", "deepseek"])
        self.assertEqual(data["generation"]["provider"], "deepseek")

    def test_invalid_models_create_source_only_edition(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "fixture", "DEEPSEEK_API_KEY": "fixture"}, clear=True), \
                patch.object(run_daily, "generate", return_value='{"news_items":[{"source_id":"S88"}]}'):
            data = run_daily.get_report([candidate()], SETTINGS, CAPTURE, {}, NOW, 3)
        self.assertEqual(data["generation"]["status"], "rss_only")
        self.assertEqual(data["news_items"][0]["analysis"], "")
        self.assertEqual(data["news_items"][0]["source_url"], candidate()["url"])

    def test_published_output_has_valid_links_and_replaces_old_rows(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "assets").symlink_to(ROOT / "assets", target_is_directory=True)
            for page in ("workbench.html", "assistant.html", "review.html", "costs.html"):
                (base / page).symlink_to(ROOT / page)
            folder = base / "reports/2026-12-03"
            db = base / "data/intelligence.db"
            candidates = [candidate(), candidate(2)]
            first = run_daily.prepare_report({"news_items": [choice(), choice(2)]}, candidates,
                                            SETTINGS, CAPTURE, NOW, 3, "gemini", "test")
            second = run_daily.prepare_report({"news_items": [choice()]}, candidates,
                                             SETTINGS, CAPTURE, NOW, 3, "gemini", "test")
            with patch.object(run_daily, "BASE_DIR", base), patch.object(run_daily, "DB_PATH", db), \
                    patch.object(validate_report, "BASE", base):
                run_daily.publish(first, folder, SETTINGS)
                run_daily.publish(second, folder, SETTINGS)
                self.assertEqual(run_daily.get_next_report_number("2026-12-03"), 3)
                self.assertEqual(run_daily.earlier_titles("2026-12-03"), set())
                self.assertEqual(len(run_daily.earlier_titles("2026-12-04")), 1)
                validate_report.validate("2026-12-03")
            with sqlite3.connect(db) as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM news_items").fetchone()[0], 1)

    def test_completed_edition_skips_collection_on_recovery(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "config").symlink_to(ROOT / "config", target_is_directory=True)
            folder = base / "reports" / datetime.now(run_daily.TZ_SH).date().isoformat()
            folder.mkdir(parents=True)
            (folder / "report.json").write_text('{"report_number": 3, "generation": {"status":"analyzed"}}')
            (folder / "report.md").touch()
            (folder / "index.html").touch()
            with patch.object(run_daily, "BASE_DIR", base), patch.object(run_daily, "collect") as collect, \
                    patch.object(sys, "argv", ["run_daily.py"]):
                run_daily.main()
            collect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
