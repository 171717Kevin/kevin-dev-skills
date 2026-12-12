#!/usr/bin/env python3
"""Claude Code 的 Skill 路由提醒（Python 3.9+ 标准库）。"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

START_CONTEXT = """开工和执行中途都要对照全局规则里的 Skill 路由表。只要有可能适用，就调用 Skill 工具。纯问答和全局规则允许的单文件极小改动除外。

| 常见借口 | 该做什么 |
| --- | --- |
| 这个很简单 | 先对照路由表。 |
| 我先看看代码 | 动手前判断要不要先摸底。 |
| 还在复现阶段 | 从排查开始记录读取和搜索。 |
| 交接已经给了线索 | 核实线索，再判断是否锁定目标。 |

kevin 系列 Skill 要求开子 Agent 时直接开，详见全局规则。"""

# 只识别命令位置，保留引号和转义，避免把参数里的分隔符当成新命令。
QUOTED = re.compile(r"""\\[\s\S]|"(?:\\[\s\S]|[^"\\])*"|'[^']*'""")
BASH_TOKENS = re.compile(
    r"""(?P<comment>\#[^\n]*)"""
    r"""|(?P<doc><<(?P<tabs>-?)(?!<)[ \t]*(?P<end>'[^'\n]*'|"[^"\n]*"|\\?[^\s;&|()<>]+))"""
    r"""|(?P<redirect><<<|[<>]&|&>>?)"""
    r"""|(?P<sep>\$\(|[\n;|&()])"""
    rf"""|(?P<word>(?:[^\s"'\\;&|()<>$]+|\$(?!\()|{QUOTED.pattern})+)"""
    r"""|\S"""
)
ARITHMETIC = re.compile(r"\$\(\((?:[^()]|\([^()]*\))*\)\)")
SUBSTITUTION = re.compile(r"\\[\s\S]|\$\(|`((?:\\[\s\S]|[^`\\])*)`")
WRAPPER_OPTIONS = {
    "command": (), "builtin": (), "exec": ("-a",),
    "sudo": ("-u", "-g", "-h", "-p", "-C", "-D", "-T"),
    "env": ("-u", "-C"), "time": ("-f", "-o"), "nice": ("-n", "--adjustment"),
}


def reads_at_command_position(words: list[str]) -> bool:
    i = 0
    while i < len(words):
        word = words[i]
        i += 1
        if word == "{" or re.match(r"[a-zA-Z_]\w*=", word):
            continue
        name = word.rsplit("/", 1)[-1]
        if name in WRAPPER_OPTIONS:
            while i < len(words) and words[i].startswith("-"):
                flag = words[i]
                if name == "command" and flag in ("-v", "-V"):
                    return False
                i += 1
                if flag == "--":
                    break
                if flag in WRAPPER_OPTIONS[name]:
                    i += 1
            continue
        if name == "git":
            while i < len(words) and words[i].startswith("-"):
                flag = words[i]
                i += 2 if flag in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") else 1
            return i < len(words) and words[i] == "grep"
        if name == "sed":
            return i < len(words) and words[i] == "-n"
        return name in ("grep", "rg", "find", "cat", "head", "tail", "ls")
    return False


def substitution_reads(text: str) -> bool:
    for token in SUBSTITUTION.finditer(text):
        if token[0] == "$(" and bash_reads(text[token.end():], substitution=True):
            return True
        if token[1] is not None and bash_reads(token[1]):
            return True
    return False


def bash_reads(command: str, *, substitution: bool = False) -> bool:
    # 门槛按工具调用次数算。即使有多条读取命令，一次 Bash 调用最多计 1 次。
    # 算术表达式里的移位和按位与不构成重定向或命令分隔。
    command = ARITHMETIC.sub("0", command)
    words = []
    parents = []
    pending = []
    pos = 0
    while match := BASH_TOKENS.search(command, pos):
        pos = match.end()
        if match["comment"]:
            continue
        if match["doc"]:
            raw = match["end"]
            delimiter = raw.strip("'\"").lstrip("\\")
            pending.append((delimiter, match["tabs"], raw == delimiter))
            continue
        if not match["sep"]:
            word = match[0]
            for quoted in QUOTED.finditer(word):
                if quoted[0].startswith('"') and substitution_reads(quoted[0][1:-1]):
                    return True
            words.append(word)
            continue
        if reads_at_command_position(words):
            return True
        if match[0] in ("$(", "("):
            parents.append(words)
            words = []
        elif match[0] == ")" and parents:
            # 回到外层命令，后续参数不能当成新命令。
            words = parents.pop()
        elif match[0] == ")" and substitution:
            return False
        else:
            words.clear()
        if match[0] == "\n":
            # heredoc 正文只有未引用结束符时才展开命令替换。
            for delimiter, tabs, expand in pending:
                start = pos
                while pos < len(command):
                    line_start = pos
                    end = command.find("\n", pos)
                    if end == -1:
                        end = len(command)
                    line = command[pos:end]
                    pos = end + 1
                    if (line.lstrip("\t") if tabs else line) == delimiter:
                        if expand and substitution_reads(command[start:line_start]):
                            return True
                        break
            pending.clear()
    return reads_at_command_position(words)


def state_path(session_id: str) -> Path:
    safe = re.sub(r"[^a-zA-Z0-9_-]", "_", session_id)[:48]
    digest = hashlib.sha256(session_id.encode("utf-8")).hexdigest()[:16]
    override = os.environ.get("KEVIN_ROUTER_STATE_DIR")
    directory = Path(override) if override else Path(tempfile.gettempdir()) / "kevin-skill-router"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    return directory / f"session-{safe}-{digest}.json"


def lock_state(fd: int) -> None:
    # Claude Code 可以并行执行读取工具，计数的读写必须在同一把锁里。
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_EX)


def load_state(stream) -> dict:
    try:
        state = json.load(stream)
        if (
            isinstance(state, dict)
            and type(state.get("reads")) is int
            and state["reads"] >= 0
            and isinstance(state.get("explored"), bool)
        ):
            return state
    except (ValueError, RecursionError):
        pass
    return {"reads": 0, "explored": False}


def update_state(path: Path, *, reset: bool, explored: bool) -> int:
    flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path, flags, 0o600), "r+", encoding="utf-8") as stream:
        lock_state(stream.fileno())
        state = {"reads": 0, "explored": False} if reset else load_state(stream)
        if not reset:
            if explored:
                state["explored"] = True
            else:
                state["reads"] += 1
        stream.seek(0)
        json.dump(state, stream)
        stream.truncate()
        return 0 if state["explored"] else state["reads"]


def context_for(payload: dict) -> str | None:
    event = payload["hook_event_name"]
    session_id = payload["session_id"]
    if not isinstance(session_id, str) or not session_id:
        return None
    if event == "SessionStart":
        return START_CONTEXT
    if event == "UserPromptSubmit":
        update_state(state_path(session_id), reset=True, explored=False)
        return None
    if event != "PostToolUse":
        return None

    tool = payload["tool_name"]
    inputs = payload.get("tool_input", {})
    explored = (
        (tool == "Skill" and inputs.get("skill", "").rsplit(":", 1)[-1] == "kevin-explore")
        or (tool in ("Agent", "Task") and inputs.get("subagent_type") in ("explorer", "Explore"))
        # 已经开始改文件，说明目标已锁定，本回合不再提醒。
        or tool in ("Edit", "Write", "MultiEdit", "NotebookEdit")
    )
    reading = tool in ("Read", "Grep", "Glob") or (
        tool == "Bash" and bash_reads(inputs.get("command", ""))
    )
    if not (explored or reading):
        return None
    count = update_state(state_path(session_id), reset=False, explored=explored)
    if count == 4:
        next_step = "如果还没锁定目标，先停下，按全局规则判断是否调用 kevin-explore。"
    elif count == 10:
        next_step = "先暂停继续读文件或搜索，立即按全局规则判断是否调用 kevin-explore。"
    else:
        return None
    return (
        f"本回合已读或搜索 {count} 次，还没调用 kevin-explore。{next_step}"
        "排错时同时确认是否在 kevin-bug-fix 流程里。"
        "如果判断无需调用 kevin-explore，在回复里用一句话说明原因。"
    )


def main() -> None:
    try:
        payload = json.load(sys.stdin)
        context = context_for(payload)
        if context:
            print(json.dumps({"hookSpecificOutput": {
                "hookEventName": payload["hook_event_name"],
                "additionalContext": context,
            }}, ensure_ascii=False), flush=True)
    except (Exception, KeyboardInterrupt):
        # 跳过退出时的 stdout 再次刷新，避免断管报错或改变退出码。
        os._exit(0)


if __name__ == "__main__":
    main()
