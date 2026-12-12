from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "kevin/hooks/skill_router.py"


class SkillRouterTest(unittest.TestCase):
    def setUp(self) -> None:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.root = Path(temp_dir.name)
        self.state_dir = self.root / "state"
        self.env = {**os.environ, "HOME": temp_dir.name, "KEVIN_ROUTER_STATE_DIR": str(self.state_dir)}

    def run_hook(self, raw: str) -> str:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT)], input=raw, env=self.env,
            capture_output=True, text=True, check=False, timeout=5,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, "")
        return proc.stdout

    def event(self, name: str, session_id: str = "t1", **fields) -> str:
        return self.run_hook(json.dumps({"hook_event_name": name, "session_id": session_id, **fields}))

    def use_tool(self, name: str = "Read", *, session: str = "t1", **inputs) -> str:
        return self.event("PostToolUse", session, tool_name=name, tool_input=inputs)

    def context(self, output: str, event: str = "PostToolUse") -> str:
        specific = json.loads(output)["hookSpecificOutput"]
        self.assertEqual(specific["hookEventName"], event)
        return specific["additionalContext"]

    def test_session_start_json(self) -> None:
        context = self.context(self.event("SessionStart"), "SessionStart")
        self.assertIn("Skill 工具", context)
        self.assertIn("全局规则", context)
        self.assertIn("纯问答", context)
        self.assertIn("单文件极小改动", context)
        self.assertLessEqual(len(context.splitlines()), 15)

    def test_closed_output_pipe_exits_silently(self) -> None:
        reader, writer = os.pipe()
        os.close(reader)
        try:
            proc = subprocess.run(
                [sys.executable, str(SCRIPT)],
                input='{"hook_event_name":"SessionStart","session_id":"t1"}',
                env=self.env, stdout=writer, stderr=subprocess.PIPE, text=True, timeout=5,
            )
        finally:
            os.close(writer)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, "")

    def test_fourth_and_tenth_reads_remind_only_twice(self) -> None:
        for count in range(1, 13):
            with self.subTest(count=count):
                output = self.use_tool()
                if count in (4, 10):
                    context = self.context(output)
                    self.assertIn(f"{count} 次", context)
                    self.assertIn("kevin-explore", context)
                    self.assertIn("kevin-bug-fix", context)
                    self.assertIn("一句话", context)
                else:
                    self.assertEqual(output, "")

    def test_exploration_via_skill_or_agent_suppresses_reminders(self) -> None:
        for index, (tool, inputs) in enumerate((
            ("Skill", {"skill": "kevin-explore"}),
            ("Skill", {"skill": "plugin:kevin-explore"}),
            ("MultiEdit", {}),
            ("NotebookEdit", {}),
            ("Agent", {"subagent_type": "explorer"}),
            ("Task", {"subagent_type": "Explore"}),
            ("Edit", {"file_path": "a.py"}),
            ("Write", {"file_path": "b.py"}),
        )):
            session = f"explored-{index}"
            with self.subTest(tool=tool):
                self.assertEqual(self.use_tool(tool, session=session, **inputs), "")
                for _ in range(10):
                    self.assertEqual(self.use_tool(session=session), "")

    @unittest.skipUnless(Path("/usr/bin/python3").is_file(), "没有系统 Python")
    def test_system_python_runs_hook(self) -> None:
        proc = subprocess.run(
            ["/usr/bin/python3", str(SCRIPT)], env=self.env, capture_output=True,
            input='{"hook_event_name":"SessionStart","session_id":"system"}', text=True, timeout=5,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Skill 工具", self.context(proc.stdout, "SessionStart"))

    def test_other_skills_do_not_suppress(self) -> None:
        for skill in ("other:explore-data", "kevin-plan", "kevin-explore-more", "xkevin-explore", "Kevin-Explore"):
            self.assertEqual(self.use_tool("Skill", skill=skill), "")
        for _ in range(3):
            self.assertEqual(self.use_tool(), "")
        self.assertIn("4 次", self.use_tool())

    def test_bash_command_positions_and_one_count_per_call(self) -> None:
        for command in (
            "echo $(printf x) rg", "echo LC_ALL=C rg", "echo command cat", "echo git grep", "command -v rg",
            "sudo echo cat", "env A=rg echo cat", "echo '& cat f'", "echo foo >& cat",
            "echo '(cat f)'", "echo '{ cat f; }'", "git status grep", "nice echo rg",
            "python <<'END'\ncat f; rg x\nEND", "true <<'EOF'\n$(rg x)\nEOF",
            'true <<"EOF"\n`cat f` $(rg x)\nEOF', "true <<EOF\n\\$(rg x)\nEOF",
            "echo $((1 & cat))", "git -C grep status", "git -c foo=grep status",
            'true <<"X" <<Y\ngrep a\nX\ncat file\nY',
        ):
            with self.subTest(command=command):
                self.assertEqual(self.use_tool("Bash", command=command), "")
                self.assertFalse(self.state_dir.exists())
        for count, command in enumerate((
            "LC_ALL=C rg x", "A='two words' B=1 /bin/cat f", "(cat f)", "{ cat f; }",
            "command rg x", "builtin cat f", "exec cat f", "sudo -u root cat f",
            "env LC_ALL=C rg x", "time -p rg x", "nice -n 5 cat f", "git grep x",
            "true & cat f", "cat a | grep x; rg y && ls", "true <<EOF\ntext\nEOF\nls",
            "cat <<EOF\nrg x\nEOF", "sudo env X=1 command /bin/cat f",
            "true <<-EOF\n\t$(rg x)\n\tEOF", "true <<EOF\n`cat f`\nEOF",
            "true <<EOF\n$(\nrg x\n)\nEOF", "echo $((1 << 2))\ncat f",
            "git -C . grep x", "git --no-pager -c color.ui=false grep x",
        ), 1):
            self.use_tool("Bash", command=command)
            state = next(self.state_dir.glob("*.json"), None)
            self.assertIsNotNone(state, command)
            self.assertEqual(json.loads(state.read_bytes())["reads"], count, command)

    def test_prompt_resets_count_and_exploration(self) -> None:
        for _ in range(3):
            self.assertEqual(self.use_tool(), "")
        self.assertIn("4 次", self.context(self.use_tool()))
        self.assertEqual(self.use_tool("Skill", skill="kevin-explore"), "")
        self.assertEqual(self.event("UserPromptSubmit"), "")
        for _ in range(3):
            self.assertEqual(self.use_tool(), "")
        self.assertIn("4 次", self.context(self.use_tool()))

    def test_read_tools_and_bash_commands_count(self) -> None:
        self.assertEqual(self.use_tool("WebSearch"), "")
        self.assertEqual(self.use_tool("Bash", command="false && catalog"), "")
        self.assertEqual(self.use_tool("Grep"), "")
        self.assertEqual(self.use_tool("Glob"), "")
        self.assertEqual(self.use_tool("Bash", command="sed -n '1,20p' example"), "")
        self.assertIn("4 次", self.context(self.use_tool("Bash", command="git status && rg needle")))

    def test_bash_counts_commands_not_arguments_or_quoted_separators(self) -> None:
        for command in (
            "echo rg", "printf grep", "echo 'a | rg b'", 'echo "a ; grep b"',
            r"echo \; rg pattern", "echo '$(rg needle)'", "echo x # ; rg needle",
            'echo "$(printf text) ; rg needle"',
        ):
            with self.subTest(command=command):
                self.assertEqual(self.use_tool("Bash", command=command), "")
        self.assertFalse(self.state_dir.exists())

        for command in ("ls", "printf x | grep x", "false || cat file"):
            self.assertEqual(self.use_tool("Bash", command=command), "")
        self.assertIn("4 次", self.context(self.use_tool("Bash", command='echo "$(rg needle)"')))
        self.assertEqual(self.use_tool("Bash", command="true; /usr/bin/head file"), "")
        state = next(self.state_dir.glob("*.json"))
        self.assertEqual(json.loads(state.read_bytes())["reads"], 5)

    def test_corrupt_state_is_overwritten_and_current_lookup_counts(self) -> None:
        self.assertEqual(self.use_tool(), "")
        state = next(self.state_dir.glob("*.json"))
        for content in (b"{broken", b"[]", b'{"reads":"3","explored":false}', b"\xff"):
            with self.subTest(content=content):
                state.write_bytes(content)
                self.assertEqual(self.use_tool(), "")
                self.assertEqual(json.loads(state.read_bytes()), {"reads": 1, "explored": False})
        for _ in range(2):
            self.assertEqual(self.use_tool(), "")
        self.assertIn("4 次", self.context(self.use_tool()))

    def test_parallel_reads_preserve_count_and_reminder_thresholds(self) -> None:
        with ThreadPoolExecutor(max_workers=4) as pool:
            outputs = list(pool.map(lambda _: self.use_tool(), range(10)))
        contexts = [self.context(output) for output in outputs if output]
        self.assertEqual(len(contexts), 2)
        self.assertEqual(sum("4 次" in context for context in contexts), 1)
        self.assertEqual(sum("10 次" in context for context in contexts), 1)

    def test_unsafe_session_ids_are_isolated(self) -> None:
        for _ in range(3):
            self.assertEqual(self.use_tool(session="../x"), "")
        self.assertEqual(self.use_tool(session="___x"), "")
        self.assertIn("4 次", self.context(self.use_tool(session="../x")))
        self.assertEqual(len(list(self.state_dir.glob("*.json"))), 2)
        self.assertFalse((self.root / "x.json").exists())

    def test_garbage_unknown_event_and_state_error_are_silent(self) -> None:
        for raw in ("", "not JSON", "[1]", "{}", '{"hook_event_name":"PostToolUse"}'):
            self.assertEqual(self.run_hook(raw), "")
        self.assertEqual(self.event("Unknown"), "")
        self.state_dir.write_text("不是目录", encoding="utf-8")
        self.assertEqual(self.use_tool(), "")


if __name__ == "__main__":
    unittest.main()
