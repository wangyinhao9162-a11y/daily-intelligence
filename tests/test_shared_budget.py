import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_v51_review import NOW
from model_ledger import BudgetExceeded, Ledger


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
                chat = reserve("consultation", 3500, 1000)
                db.finish(chat, "success", (3500, 0, 1000))
                with self.assertRaises(BudgetExceeded):
                    reserve("consultation", 1000, 500)
                with self.assertRaises(BudgetExceeded):
                    reserve("review", 1000, 500)
            self.assertAlmostEqual(sum(row["cost_usd"] for row in db.rows()), 0.0465)
