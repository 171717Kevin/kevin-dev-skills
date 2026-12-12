from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/rename_skill_refs.py"


class RenameSkillRefsTest(unittest.TestCase):
    def setUp(self) -> None:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.root = Path(temp_dir.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.script = self.root / "scripts" / SCRIPT.name
        self.script.parent.mkdir()
        shutil.copyfile(SCRIPT, self.script)

    def fixture(self, name: str, content: str) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
        return path

    def run_rename(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(self.script), *args],
            env={**os.environ, "HOME": str(self.home)},
            capture_output=True, text=True, check=False,
        )

    def test_keeps_preferences_paths_and_external_names(self) -> None:
        protected = (
            "`PREFS get oil-plan --host claude-code`; PREFS set oil-explore; 运行PREFS unset oil-research\r\n"
            "```md\r\n## oil-explore\r\n  ## oil-plan\r\n```\r\n"
            "个人偏好 `## oil-plan`；`## oil-research`\r\n"
            "skills/oil-explore/ oil-explore/scripts/run.py /oil-plan ~/.oil-dev ~/.oil-delegate\r\n"
            "链接https://oil-plan.example/oil-code-review?skill=oil-explore "
            "//example.test/?skill=oil-delegate "
            "git@github.com:oil-oil/oil-plan oil-oil oil-dev oil-govern oil-plan-extra\r\n"
        )
        before = "# oil-explore\r\n" + protected + "调用oil-bug-fix或 oil-research"
        expected = "# kevin-explore\r\n" + protected + "调用kevin-bug-fix或 kevin-prior-art-research"
        path = self.fixture("skills/oil-explore/SKILL.md", before)
        result = self.run_rename("--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("2 行，3 处", result.stdout)
        self.assertEqual(path.read_bytes(), expected.encode("utf-8"))

    def test_preview_check_apply_and_second_apply(self) -> None:
        path = self.fixture("skills/oil-plan/references/example.md", "交给 oil-plan。\n")
        check = self.run_rename("--check")
        self.assertEqual(check.returncode, 1, check.stderr)
        self.assertIn("1 行，1 处", check.stdout)
        self.assertEqual(self.run_rename().returncode, 0)
        self.assertEqual(path.read_text(), "交给 oil-plan。\n")
        self.assertEqual(self.run_rename("--apply").returncode, 0)
        self.assertEqual(path.read_text(), "交给 kevin-plan。\n")
        self.assertIn("0 个文件，0 行，0 处", self.run_rename("--apply").stdout)
        self.assertEqual(self.run_rename("--check").returncode, 0)

    def test_keeps_shell_prefs_markdown_headings_links_and_filenames(self) -> None:
        protected = (
            "\"$PREFS\" get oil-plan\n"
            "'$PREFS' set oil-explore\n"
            "${PREFS} unset oil-research\n"
            "\"${PREFS}\" get 'oil-bug-fix'\n"
            "## `oil-plan`\n"
            "> ## **oil-explore**\n"
            "偏好名 `## *oil-research*`\n"
            "[入口](oil-plan) 和 [查询](<run?skill=oil-bug-fix>)\n"
            "[跨行入口](\n  oil-plan\n  \"带标题的链接\"\n)\n"
            "[入口]: oil-explore\n"
            "(oil-plan.md) oil-plan.md oil-refactor.py\n"
        )
        path = self.fixture(
            "skills/oil-plan/SKILL.md", protected + "[oil-plan](oil-plan) 用 oil-explore.\n"
        )
        result = self.run_rename("--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(path.read_text(), protected + "[kevin-plan](oil-plan) 用 kevin-explore.\n")

    def test_nested_lists_and_reference_destinations(self) -> None:
        protected = (
            "skills/oil-plan/ oil-explore/scripts/ skills/oil-plan/oil-refactor/\n"
            "[x]: oil-plan/oil-refactor\n[y]:\n  oil-plan\n[z]: \n  <oil-explore>\n"
        )
        protected += "[a\\]b]: oil-plan\n"
        name = "skills/oil-plan/references/a/b/names.md"
        ambiguous = (
            "oil-plan/oil-refactor oil-plan/kevin-plan kevin-plan/oil-explore",
            "> [x]: oil-plan/oil-refactor", "- [x]: oil-plan", "cd oil-plan/oil-refactor",
            "[oil-plan][] 和 [oil-plan]", "[oil-plan]: target", "1. [x]: oil-refactor",
            "cd oil-plan", 'cd "oil-plan"', "[入口][oil-plan docs]", "[oil-plan docs]: ./guide.md",
        )
        original = protected + "\n".join(ambiguous) + "\n"
        path = self.fixture(name, original)
        for args, code in (([], 0), (["--check"], 2)):
            result = self.run_rename(*args)
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertIn("需人工确认", result.stdout)
            for number, line in enumerate(ambiguous, len(protected.splitlines()) + 1):
                self.assertIn(f"{name}:{number}: {line}", result.stdout)
        self.assertEqual(self.run_rename("--apply").returncode, 0)
        self.assertEqual(path.read_text(), original)
        path.write_text(original + "调用 oil-plan。\n")
        self.assertEqual(self.run_rename("--check").returncode, 1)
        self.assertEqual(self.run_rename("--apply").returncode, 0)
        self.assertEqual(path.read_text(), original + "调用 kevin-plan。\n")
        self.assertEqual(self.run_rename("--check").returncode, 2)

    def test_skips_readmes_scripts_tests_other_skills_and_symlinks(self) -> None:
        old = "oil-plan\n"
        untouched = [
            self.fixture(name, old)
            for name in (
                "kevin/overrides.md",
                "skills/oil-plan/README.md",
                "skills/oil-plan/references/README.zh-CN.md",
                "skills/oil-plan/references/nested/README.extra.md",
                "skills/oil-plan/scripts/notes.md",
                "skills/oil-plan/tests/fixtures.md",
                "skills/oil-research/SKILL.md",
                "skills/oil-govern/SKILL.md",
            )
        ]
        link = self.root / "skills/oil-plan/references/kevin-overrides.md"
        link.symlink_to("../../../kevin/overrides.md")
        result = self.run_rename("--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 个文件", result.stdout)
        self.assertTrue(link.is_symlink())
        for path in untouched:
            with self.subTest(path=path):
                self.assertEqual(path.read_text(), old)

    def test_verify_repo_rejects_both_kinds_of_findings(self) -> None:
        verify = self.script.with_name("verify_repo.py")
        shutil.copyfile(SCRIPT.with_name(verify.name), verify)
        for skill in ("explore", "research", "plan", "delegate", "code-review", "govern", "bug-fix", "refactor"):
            self.fixture(f"skills/oil-{skill}/SKILL.md", "")
        for content, reason in (("oil-plan", "待自动改"), ("[oil-plan][]", "需人工确认")):
            with self.subTest(content=content):
                self.fixture("skills/oil-plan/SKILL.md", content)
                result = subprocess.run(
                    [sys.executable, str(verify)], env={**os.environ, "HOME": str(self.home)},
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(result.returncode, 1)
                self.assertIn(reason, result.stderr)
                self.assertIn("CHECKS FAILED", result.stdout)


if __name__ == "__main__":
    unittest.main()
