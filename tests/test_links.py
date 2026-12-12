from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "links.py"


class LinksScriptTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)
        # 两个外部仓库的假目录，让所有源都存在
        (self.home / "Projects/oil-skill-creator").mkdir(parents=True)
        (self.home / "Projects/beautify-github-readme/skills/beautify-github-readme").mkdir(parents=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_links(self, *args: str) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "HOME": str(self.home)}
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args], env=env, capture_output=True, text=True, check=False
        )

    def test_install_preview_changes_nothing(self) -> None:
        proc = self.run_links("install")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("预览", proc.stdout)
        self.assertFalse((self.home / ".claude").exists())
        self.assertFalse((self.home / ".codex").exists())

    def test_install_apply_then_status_ok_and_idempotent(self) -> None:
        self.assertEqual(self.run_links("install", "--apply").returncode, 0)
        link = self.home / ".claude/skills/kevin-plan"
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), (REPO_ROOT / "skills/oil-plan").resolve())
        self.assertTrue((self.home / ".codex/AGENTS.md").is_symlink())
        claude_md = (self.home / ".claude/CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("kevin/global-rules.md", claude_md)

        status = self.run_links("status")
        self.assertEqual(status.returncode, 0, status.stdout)

        again = self.run_links("install", "--apply")
        self.assertEqual(again.returncode, 0)
        claude_md_after = (self.home / ".claude/CLAUDE.md").read_text(encoding="utf-8")
        self.assertEqual(claude_md_after.count("kevin/global-rules.md"), 1)

    def test_existing_file_is_never_overwritten(self) -> None:
        agents = self.home / ".codex/AGENTS.md"
        agents.parent.mkdir(parents=True)
        agents.write_text("我自己的规则\n", encoding="utf-8")
        proc = self.run_links("install", "global-rules", "--host", "codex", "--apply")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("冲突", proc.stdout)
        self.assertEqual(agents.read_text(encoding="utf-8"), "我自己的规则\n")
        self.assertFalse(agents.is_symlink())

    def test_claude_md_import_appended_with_backup_and_removed(self) -> None:
        claude_md = self.home / ".claude/CLAUDE.md"
        claude_md.parent.mkdir(parents=True)
        claude_md.write_text("原有内容", encoding="utf-8")
        self.assertEqual(self.run_links("install", "global-rules", "--host", "claude", "--apply").returncode, 0)
        text = claude_md.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("原有内容\n"))
        self.assertEqual(len(list(claude_md.parent.glob("CLAUDE.md.bak-*"))), 1)

        self.assertEqual(self.run_links("disable", "global-rules", "--host", "claude", "--apply").returncode, 0)
        self.assertEqual(claude_md.read_text(encoding="utf-8"), "原有内容\n")

    def test_disable_removes_only_our_links(self) -> None:
        self.run_links("install", "--apply")
        foreign = self.home / ".claude/skills/kevin-explore"
        foreign.unlink()
        foreign.mkdir()  # 换成一个真目录，模拟别人装的东西

        proc = self.run_links("disable", "kevin-plan", "kevin-explore", "--apply")
        self.assertEqual(proc.returncode, 1)
        self.assertFalse((self.home / ".claude/skills/kevin-plan").exists())
        self.assertFalse((self.home / ".codex/skills/kevin-plan").exists())
        self.assertTrue(foreign.is_dir())
        self.assertTrue((REPO_ROOT / "skills/oil-plan/SKILL.md").is_file())

    def test_missing_source_and_stale_links_are_reported(self) -> None:
        (self.home / "Projects/oil-skill-creator").rmdir()
        stale = self.home / ".agents/skills/old"
        stale.parent.mkdir(parents=True)
        stale.symlink_to(self.home / "nowhere")

        proc = self.run_links("install", "oil-skill-creator", "--apply")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("git clone", proc.stdout)

        status = self.run_links("status")
        self.assertEqual(status.returncode, 1)  # oil-skill-creator 缺源
        self.assertIn("已失效", status.stdout)
        self.assertTrue(stale.is_symlink())

        (self.home / "Projects/oil-skill-creator").mkdir()
        self.run_links("install", "--apply")
        only_stale = self.run_links("status")
        self.assertEqual(only_stale.returncode, 0, only_stale.stdout)  # 外部失效链接只提醒
        self.assertIn("已失效", only_stale.stdout)

    def test_unknown_name_is_rejected(self) -> None:
        proc = self.run_links("install", "no-such-skill")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("未知名字", proc.stderr)


if __name__ == "__main__":
    unittest.main()
