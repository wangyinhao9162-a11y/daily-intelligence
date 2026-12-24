import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReviewReservationTests(unittest.TestCase):
    def test_open_replay_and_fail_closed(self):
        for reply, status, stale, allowed in [
            ("0", 0, False, True),
            ("1", 0, False, False),
            ("0", 1, False, False),
            ("null", 0, False, False),
            ("0", 0, True, False),
        ]:
            with self.subTest(reply=reply, status=status, stale=stale), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)
                helper = path / "gh"
                helper.write_text('#!/bin/sh\nprintf "%s\\n" "$MOCK_COUNT"\nexit "$MOCK_STATUS"\n')
                helper.chmod(0o700)
                output = path / "output"
                output.touch()
                reservation = path / "reservation"
                env = {**os.environ, "PATH": f"{path}:{os.environ['PATH']}", "GITHUB_OUTPUT": str(output),
                       "GITHUB_REPOSITORY": "fixture/repo", "MOCK_COUNT": reply, "MOCK_STATUS": str(status)}
                day = subprocess.check_output(["date", "+%F"], text=True).strip()
                subprocess.run(["bash", str(ROOT / "scripts/claim_review_budget.sh"),
                                "2000-01-01" if stale else day, "mock-budget", str(reservation)],
                               env=env, check=True, capture_output=True)
                self.assertEqual(reservation.exists(), allowed)
                self.assertEqual("allowed=true" in output.read_text(), allowed)
