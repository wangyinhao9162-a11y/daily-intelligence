"""Offline regression tests for the V5.2 paid boundary."""
import copy
import io
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import test_v51_review as fixtures
from test_v51_review import CONFIG, NOW
from openai_review import review, call_gpt, check_model_access
from model_ledger import BudgetExceeded
from review_store import ReviewStore


class V52BudgetTests(unittest.TestCase):
    setUp = fixtures.V51ReviewTests.setUp
    def test_default_off_and_missing_article_never_reach_openai(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY":"mock"}, clear=True), patch("openai_review.urlopen") as network:
            review(copy.deepcopy(self.data), CONFIG, ledger=self.ledger)
            network.assert_not_called()
        data = copy.deepcopy(self.data)
        data["sources"][0]["article_status"] = "body_unavailable"
        with patch.dict(os.environ, {"OPENAI_API_KEY":"mock","OPENAI_REVIEW_ENABLED":"true"}, clear=True), patch("openai_review.urlopen") as network:
            result = review(data, CONFIG, ledger=self.ledger)
            network.assert_not_called()
            self.assertEqual(result["evidence_reviews"][0]["status"], "manual_review")

    def test_token_limits_and_unknown_price_block_before_network(self):
        for env in ({"OPENAI_MAX_INPUT_TOKENS":"512"}, {"OPENAI_REVIEW_MODEL":"unpriced"},
                    {"OPENAI_DAILY_BUDGET_USD":"NaN"}, {"OPENAI_DAILY_BUDGET_USD":"0.051"}):
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True), patch("openai_review.urlopen") as network:
                with self.assertRaises((BudgetExceeded, ValueError)):
                    call_gpt("mock prompt","mock",self.ledger)
                network.assert_not_called()

    def test_interrupted_reservation_blocks_resumed_charges(self):
        self.ledger.reserve("openai","gpt-6.1-terra","review","original request",100)
        with patch.dict(os.environ, {"OPENAI_API_KEY":"mock","OPENAI_REVIEW_ENABLED":"true"}, clear=True), patch("openai_review.urlopen") as network:
            output = review(copy.deepcopy(self.data), CONFIG, ledger=self.ledger)
            network.assert_not_called()
            self.assertNotIn("gpt_final", output)

    def test_article_cap_counts_distinct_claims_across_restarts(self):
        day = NOW.date().isoformat()
        store = ReviewStore(self.db)
        for i in range(8):
            self.assertTrue(store.claim(str(i), day, {"news_id":str(i), "status":"processing"}))
        self.assertFalse(ReviewStore(self.db).claim("ninth", day, {"news_id":"ninth"}))

    def test_model_metadata_check_is_get_without_generation(self):
        with patch("openai_review.urlopen",return_value=io.BytesIO(b'{"id":"gpt-6.1-terra"}')) as network:
            self.assertTrue(check_model_access("gpt-6.1-terra","mock"))
            request=network.call_args.args[0]
            self.assertEqual(request.get_method(),"GET")
            self.assertEqual(request.host,"api.openai.com")

    def test_workflow_separates_secrets_and_blocks_failed_scan(self):
        path=Path(__file__).resolve().parents[1]/".github/workflows/daily.yml"
        generate, tail=path.read_text().split("\n  review:\n",1)
        review_job, publish=tail.split("\n  publish:\n",1)
        self.assertNotIn("secrets.OPENAI_API_KEY",generate)
        self.assertNotIn("secrets.DEEPSEEK_API_KEY",review_job)
        self.assertNotIn("contents: write",review_job)
        self.assertNotIn("secrets.",publish)
        self.assertIn("environment: openai-review-production",review_job)
        self.assertLess(review_job.index("name: openai-budget-"),review_job.index("secrets.OPENAI_API_KEY"))
        self.assertIn("if: steps.reserve.outcome == 'success'",review_job)
        self.assertIn("needs.review.result == 'success' || needs.review.result == 'skipped'",publish)


    def test_pages_release_cannot_inject_model_credentials_or_schedule_review(self):
        yaml = (Path(__file__).resolve().parents[1] / ".github/workflows/daily.yml").read_text()
        generate, rest = yaml.split("\n  review:\n", 1)
        self.assertIn('PAID_RELEASE_ENABLED: "false"', generate)
        for line in generate.splitlines():
            if "secrets." in line:
                self.assertIn("env.PAID_RELEASE_ENABLED == 'true' &&", line)
        self.assertIn("if: false && github.ref", rest.split("\n  publish:\n", 1)[0])
