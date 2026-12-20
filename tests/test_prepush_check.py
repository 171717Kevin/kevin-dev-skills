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


class UpstreamCommitsTest(unittest.TestCase):
    """从原作者仓库合进来的提交用的是作者自己的邮箱，不该拦；自己的提交照查。"""

    def setUp(self) -> None:
        import subprocess
        import tempfile

        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        self.old_root = PREPUSH.REPO_ROOT
        PREPUSH.REPO_ROOT = self.repo

        def run(*args: str, email: str = "me@users.noreply.github.com") -> None:
            env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": email,
                   "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": email,
                   "HOME": self.tmp.name, "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"}
            subprocess.run(["git", *args], cwd=self.repo, env=env, check=True, capture_output=True)

        self.run_git = run
        run("init", "-q", "-b", "main")
        run("commit", "-q", "--allow-empty", "-m", "base")
        run("update-ref", "refs/remotes/origin/main", "HEAD")
        run("commit", "-q", "--allow-empty", "-m", "from upstream", email="author@example.com")

    def tearDown(self) -> None:
        PREPUSH.REPO_ROOT = self.old_root
        self.tmp.cleanup()

    def test_upstream_commit_is_skipped_but_own_commit_is_checked(self) -> None:
        self.assertEqual(len(PREPUSH.check_emails("origin/main")), 2)  # 没有 upstream 时照查
        self.run_git("update-ref", "refs/remotes/upstream/main", "HEAD")
        self.assertEqual(PREPUSH.check_emails("origin/main"), [])
        self.run_git("commit", "-q", "--allow-empty", "-m", "mine", email="me@example.com")
        self.assertEqual(len(PREPUSH.check_emails("origin/main")), 2)


if __name__ == "__main__":
    unittest.main()
