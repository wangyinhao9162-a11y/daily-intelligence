import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_v51_review import NOW
from model_ledger import BudgetExceeded, Ledger, record_review_completion


class SharedBudgetTests(unittest.TestCase):
    def test_consultation_cannot_use_review_allocation(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Ledger(Path(folder) / "model.db", NOW)
            def reserve(scenario, size, output):
                return db.reserve("openai", "gpt-6.1-terra", scenario, "x"*size, output)
            with patch.dict(os.environ, {"OPENAI_CONSULTATION_ENABLED":"true"}, clear=True):
                with self.assertRaises(BudgetExceeded):
                    reserve("consultation", 100, 100)
                review = reserve("review", 23000, 3000)
                db.finish(review, "success", (23000, 0, 3000))
                # Settling the first review call does not mean synthesis has finished.
                with self.assertRaisesRegex(BudgetExceeded, "最终研判完成前"):
                    reserve("consultation", 100, 100)
                with db.connect() as conn:
                    record_review_completion(conn, NOW.date().isoformat(), True)
                chat = reserve("consultation", 3500, 1000)
                db.finish(chat, "success", (3500, 0, 1000))
                with self.assertRaises(BudgetExceeded):
                    reserve("consultation", 1000, 500)
                with self.assertRaises(BudgetExceeded):
                    reserve("review", 1000, 500)
            self.assertAlmostEqual(sum(row["cost_usd"] for row in db.rows()), 0.0465)


    def test_existing_spend_from_both_scenarios_hits_shared_cap(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {}, clear=True):
            db = Ledger(Path(folder) / "model.db", NOW)
            with db.connect() as conn:
                for i, scenario, cost in [(1, "review", 0.03), (2, "consultation", 0.019)]:
                    conn.execute(
                        "INSERT INTO model_usage VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (str(i), NOW.date().isoformat(), NOW.isoformat(), "openai", "gpt-6.1-terra",
                         scenario, 0, 0, 0, "{}", cost, cost, "success"),
                    )
            with self.assertRaisesRegex(BudgetExceeded, "总额度不足"):
                db.reserve("openai", "gpt-6.1-terra", "review", "x"*1000, 100)
            self.assertEqual(len(db.rows()), 2)
