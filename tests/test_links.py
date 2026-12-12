from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import links  # noqa: E402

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

    def test_router_creates_settings_and_removes_empty_events(self) -> None:
        settings = self.home / ".claude/settings.json"
        missing = self.run_links("status", "skill-router")
        self.assertEqual(missing.returncode, 1)
        self.assertIn("未安装", missing.stdout)
        self.assertEqual(self.run_links("install", "skill-router").returncode, 0)
        self.assertFalse(settings.exists())

        result = self.run_links("install", "skill-router", "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        command = {"type": "command", "command": f'python3 "{REPO_ROOT / "kevin/hooks/skill_router.py"}"'}
        self.assertEqual(json.loads(settings.read_text(encoding="utf-8")), {"hooks": {
            "SessionStart": [{"matcher": "startup|clear|compact", "hooks": [command]}],
            "UserPromptSubmit": [{"hooks": [command]}],
            "PostToolUse": [{"matcher": "Read|Grep|Glob|Bash|Skill|Agent|Task|Edit|Write|MultiEdit|NotebookEdit", "hooks": [command]}],
        }})
        self.assertEqual(self.run_links("status", "skill-router").returncode, 0)
        result = self.run_links("disable", "skill-router", "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(settings.read_text(encoding="utf-8")), {})
        self.assertEqual(self.run_links("status", "skill-router").returncode, 1)

    def test_router_preserves_foreign_settings_and_backs_up_on_each_write(self) -> None:
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        other = {"type": "command", "command": "echo 他人的 hook"}
        foreign = {
            "env": {"EXAMPLE": "中文"},
            "permissions": {"allow": ["Read"]},
            "model": "sonnet",
            "hooks": {
                "SessionStart": [{"matcher": "resume", "hooks": [other]}],
                "PostToolUse": [{"matcher": "Read", "hooks": [other]}],
                "PreToolUse": [{"matcher": "Bash", "hooks": [other]}],
                "Stop": [],
            },
        }
        old_path = self.home / "旧目录" / "skill_router.py"
        old_path.parent.mkdir()
        old_path.symlink_to(REPO_ROOT / "kevin/hooks/skill_router.py")
        application_settings = json.loads(json.dumps(foreign))
        application_settings["hooks"]["PostToolUse"][0]["hooks"].append(
            {"type": "command", "command": f"python3 '{old_path}'"}
        )
        initial = json.dumps(application_settings)
        settings.write_text(initial, encoding="utf-8")
        status = self.run_links("status", "skill-router")
        self.assertEqual(status.returncode, 1)
        self.assertIn("需修复", status.stdout)

        result = self.run_links("install", "skill-router", "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        installed = settings.read_text(encoding="utf-8")
        self.assertIn('  "env": {\n    "EXAMPLE": "中文"', installed)
        self.assertEqual(installed.count("skill_router.py"), 3)
        self.assertNotIn(str(old_path), installed)
        ready = self.run_links("status", "skill-router")
        self.assertEqual(ready.returncode, 0, ready.stdout)
        self.assertEqual(self.run_links("install", "skill-router", "--apply").returncode, 0)
        self.assertEqual(self.run_links("disable", "skill-router").returncode, 0)
        self.assertEqual(settings.read_text(encoding="utf-8"), installed)
        backups = sorted(settings.parent.glob("settings.json.bak-*"))
        self.assertEqual([p.read_text(encoding="utf-8") for p in backups], [initial])

        result = self.run_links("disable", "skill-router", "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(settings.read_text(encoding="utf-8")), foreign)
        backups = sorted(settings.parent.glob("settings.json.bak-*"))
        self.assertEqual([p.read_text(encoding="utf-8") for p in backups], [initial, installed])
        disabled = settings.read_bytes()
        self.assertEqual(self.run_links("disable", "skill-router", "--apply").returncode, 0)
        self.assertEqual(settings.read_bytes(), disabled)
        self.assertEqual(sorted(settings.parent.glob("settings.json.bak-*")), backups)

    def test_router_repairs_interpreter_prefixes(self) -> None:
        source = REPO_ROOT / "kevin/hooks/skill_router.py"
        for command in (
            f'python3 "{source}"', f'python3.12 "{source}"', f'/usr/bin/env python3 "{source}"',
            f'/usr/bin/python3 -u -O "{source}"', f'python3 -X utf8 -B "{source}"',
            f'env python3.9 -OO -Xutf8 -W ignore "{source}"', f'env -i python3 "{source}"',
            f'env -- python3 "{source}"', f'/usr/bin/env -i -- A=1 B=2 python3 "{source}"',
        ):
            with self.subTest(command=command):
                old = {"type": "command", "command": command}
                settings = {"hooks": {"PostToolUse": [{"matcher": "Read", "hooks": [old]}]}}
                links._merge_router_hooks(settings, source, install=True)
                self.assertEqual(settings["hooks"]["PostToolUse"], [{
                    "matcher": "Read|Grep|Glob|Bash|Skill|Agent|Task|Edit|Write|MultiEdit|NotebookEdit",
                    "hooks": [{"type": "command", "command": f'python3 "{source}"'}],
                }])

    def test_router_same_filename_in_foreign_commands_is_preserved(self) -> None:
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        other = [
            {"type": "command", "command": 'python3 "/different checkout/skill_router.py"'},
            {"type": "command", "command": f'echo "{REPO_ROOT / "kevin/hooks/skill_router.py"}"'},
        ]
        source = REPO_ROOT / "kevin/hooks/skill_router.py"
        for suffix in (' --verbose', ' "$(echo external)"', ' "`echo external`"', ' | cat',
                       ' > out', '; true', ' && echo external', ' || true', ' &'):
            other.append({"type": "command", "command": f'python3 "{source}"{suffix}'})
        for prefix in ('env A="$(echo external)" python3', 'python3 -X "`echo external`"',
                       './python3', '/other/env python3', 'python2', ''):
            other.append({"type": "command", "command": f'{prefix} "{source}"'})
        for prefix in ("sh -c", "bash -lc", "python3 -c", "python3 -m", "python3 -X",
                       "python3 other.py", "/usr/bin/env python3 /other/skill_router.py"):
            other.append({"type": "command", "command": f'{prefix} "{source}"'})
        other.append({"type": "command", "command": f"bash -lc 'python3 {source}'"})
        original = {"hooks": {"PostToolUse": [{"matcher": "Read", "hooks": other}]}}
        settings.write_text(json.dumps(original), encoding="utf-8")
        status = self.run_links("status", "skill-router")
        self.assertEqual(status.returncode, 1)
        self.assertIn("未安装", status.stdout)
        self.assertEqual(self.run_links("install", "skill-router", "--apply").returncode, 0)
        installed = json.loads(settings.read_text(encoding="utf-8"))
        self.assertIn(original["hooks"]["PostToolUse"][0], installed["hooks"]["PostToolUse"])
        self.assertEqual(self.run_links("disable", "skill-router", "--apply").returncode, 0)
        self.assertEqual(json.loads(settings.read_text(encoding="utf-8")), original)

    def test_router_repairs_matcher_when_all_three_commands_exist(self) -> None:
        settings = self.home / ".claude/settings.json"
        self.assertEqual(self.run_links("install", "skill-router", "--apply").returncode, 0)
        expected = json.loads(settings.read_text(encoding="utf-8"))
        wrong = json.loads(json.dumps(expected))
        wrong["hooks"]["SessionStart"][0]["matcher"] = "resume"
        wrong["hooks"]["UserPromptSubmit"][0]["matcher"] = "Read"
        wrong["hooks"]["PostToolUse"].append(wrong["hooks"]["PostToolUse"][0])
        settings.write_text(json.dumps(wrong), encoding="utf-8")
        status = self.run_links("status", "skill-router")
        self.assertEqual(status.returncode, 1)
        self.assertIn("需修复", status.stdout)
        self.assertEqual(self.run_links("install", "skill-router", "--apply").returncode, 0)
        self.assertEqual(json.loads(settings.read_text(encoding="utf-8")), expected)

    def test_router_retries_once_when_settings_change_during_save(self) -> None:
        settings_dir = self.home / ".claude"
        settings_dir.mkdir()
        original_backup = links._backup
        for changes in (1, 2):
            with self.subTest(changes=changes), tempfile.TemporaryDirectory(dir=settings_dir) as case:
                settings = Path(case) / "settings.json"
                settings.write_bytes(b'{"model":"initial"}\n')
                versions = [f'{{"model":"external-{i}"}}\r\n'.encode() for i in range(changes)]
                edits = iter(versions)

                def external_edit(path: Path) -> Path:
                    backup = original_backup(path)
                    if next_version := next(edits, None):
                        path.write_bytes(next_version)
                    return backup

                with (
                    patch.object(links, "dest_path", return_value=settings),
                    patch.object(links, "_backup", side_effect=external_edit),
                    patch.dict(os.environ, {"HOME": str(self.home)}),
                    redirect_stdout(StringIO()) as output,
                ):
                    code = links.main(["install", "skill-router", "--apply"])
                backups = list(settings.parent.glob("settings.json.bak-*"))
                if changes == 1:
                    self.assertEqual(code, 0, output.getvalue())
                    installed = json.loads(settings.read_bytes())
                    self.assertEqual(installed["model"], "external-0")
                    self.assertIn("SessionStart", installed["hooks"])
                    self.assertEqual([p.read_bytes() for p in backups], versions)
                else:
                    self.assertEqual(code, 1, output.getvalue())
                    self.assertIn("冲突", output.getvalue())
                    self.assertEqual(settings.read_bytes(), versions[-1])
                    self.assertEqual(backups, [])

    def test_router_recovers_when_settings_are_removed_before_backup(self) -> None:
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        settings.write_bytes(b'{"model":"removed"}')
        original_backup = links._backup

        def external_remove(path: Path) -> Path:
            path.unlink()
            return original_backup(path)

        with (
            patch.object(links, "dest_path", return_value=settings),
            patch.object(links, "_backup", side_effect=external_remove),
            patch.dict(os.environ, {"HOME": str(self.home)}),
            redirect_stdout(StringIO()) as output,
        ):
            code = links.main(["install", "skill-router", "--apply"])
        self.assertEqual(code, 0, output.getvalue())
        self.assertEqual(set(json.loads(settings.read_bytes())), {"hooks"})
        self.assertEqual(list(settings.parent.glob("settings.json.bak-*")), [])

    def test_router_keeps_invalid_settings_intact(self) -> None:
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        for content in ('{"hooks":', '{"hooks":{"SessionStart":{}}}'):
            with self.subTest(content=content):
                settings.write_text(content, encoding="utf-8")
                for command in ("install", "disable"):
                    result = self.run_links(command, "skill-router", "--apply")
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertEqual(settings.read_text(encoding="utf-8"), content)
        self.assertEqual(list(settings.parent.glob("settings.json.bak-*")), [])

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
