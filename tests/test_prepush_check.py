from __future__ import annotations

import datetime as dt
import importlib.util
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("prepush_under_test", REPO_ROOT / "scripts" / "prepush_check.py")
PREPUSH = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = PREPUSH
SPEC.loader.exec_module(PREPUSH)

ROADMAP = "## 之后再说\n\n下次复查：2027-01-12，或 kevin-delegate 派活记录满 10 条（以先到者为准）。\n"


class ReviewReminderTest(unittest.TestCase):
    def test_quiet_before_date_and_threshold(self) -> None:
        self.assertIsNone(PREPUSH.review_reminder(ROADMAP, dt.date(2027, 1, 11), 9))

    def test_reminds_on_date(self) -> None:
        note = PREPUSH.review_reminder(ROADMAP, dt.date(2027, 1, 12), 0)
        self.assertIn("2027-01-12", note)

    def test_reminds_on_run_count(self) -> None:
        note = PREPUSH.review_reminder(ROADMAP, dt.date(2026, 12, 12), 10)
        self.assertIn("10 条", note)
        self.assertNotIn("复查日期", note)

    def test_real_roadmap_has_parsable_review_line(self) -> None:
        text = (REPO_ROOT / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertRegex(text, PREPUSH.REVIEW_DATE_RE)
        self.assertRegex(text, PREPUSH.REVIEW_RUNS_RE)


if __name__ == "__main__":
    unittest.main()
