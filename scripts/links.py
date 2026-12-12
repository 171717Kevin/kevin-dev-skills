#!/usr/bin/env python3
"""管理 kevin-dev-skills 在 Claude Code 和 Codex 的安装项（Python 3.10+ 标准库）。

清单写在下面的 ENTRIES 里，是安装位置的唯一来源；ROADMAP 里的表用 `table` 子命令生成。

用法：
  python3 scripts/links.py status              # 查看每一项的状态（默认）
  python3 scripts/links.py install [名字...]    # 预览要建的链接
  python3 scripts/links.py install --apply     # 真的建链接
  python3 scripts/links.py disable kevin-delegate --apply   # 停用（只删链接，不动仓库）
  python3 scripts/links.py table               # 输出 Markdown 表

安全规则：
- install / disable 默认只预览，加 --apply 才动手。
- 安装符号链接时，已有文件或指向别处的链接只报冲突。
- 改 ~/.claude/CLAUDE.md 或 ~/.claude/settings.json 前先在同目录留一份带时间戳的备份。
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import shutil
import stat
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

if sys.version_info < (3, 10):
    sys.stderr.write("错误：需要 Python 3.10 或更高版本。\n")
    raise SystemExit(2)

REPO_ROOT = Path(__file__).resolve().parents[1]
HOSTS = ("claude", "codex")
HOOK_MATCHERS = {
    "SessionStart": "startup|clear|compact",
    "UserPromptSubmit": None,
    "PostToolUse": "Read|Grep|Glob|Bash|Skill|Agent|Task|Edit|Write|MultiEdit|NotebookEdit",
}


@dataclass(frozen=True)
class Entry:
    name: str          # 用来筛选的名字，同名的 Claude、Codex 两项一起处理
    host: str          # claude / codex
    kind: str          # link：符号链接；import：CLAUDE.md 引用；hook：Claude Code 设置
    dest: str          # 相对 $HOME 的安装位置
    source: str        # 以 repo: 开头为仓库内路径，以 home: 开头为相对 $HOME 的路径
    note: str = ""     # 源不存在时的提示


def _skill_pair(name: str, source: str, note: str = "") -> list[Entry]:
    return [
        Entry(name, "claude", "link", f".claude/skills/{name}", source, note),
        Entry(name, "codex", "link", f".codex/skills/{name}", source, note),
    ]


ENTRIES: list[Entry] = [
    *_skill_pair("kevin-delegate", "repo:skills/oil-delegate"),
    *_skill_pair("kevin-explore", "repo:skills/oil-explore"),
    *_skill_pair("kevin-plan", "repo:skills/oil-plan"),
    *_skill_pair("kevin-bug-fix", "repo:skills/oil-bug-fix"),
    *_skill_pair("kevin-code-review", "repo:skills/oil-code-review"),
    *_skill_pair("kevin-refactor", "repo:skills/oil-refactor"),
    *_skill_pair("kevin-product-build-workflow", "repo:kevin/skills/kevin-product-build-workflow"),
    *_skill_pair("kevin-prior-art-research", "repo:kevin/skills/kevin-prior-art-research"),
    Entry("explorer", "claude", "link", ".claude/agents/explorer.md", "repo:kevin/agents/explorer.md"),
    Entry("global-rules", "codex", "link", ".codex/AGENTS.md", "repo:kevin/global-rules.md"),
    Entry("global-rules", "claude", "import", ".claude/CLAUDE.md", "repo:kevin/global-rules.md"),
    Entry("skill-router", "claude", "hook", ".claude/settings.json", "repo:kevin/hooks/skill_router.py"),
    *_skill_pair(
        "oil-skill-creator",
        "home:Projects/oil-skill-creator",
        "先克隆：git clone https://github.com/oil-oil/oil-skill-creator.git ~/Projects/oil-skill-creator",
    ),
    *_skill_pair(
        "beautify-github-readme",
        "home:Projects/beautify-github-readme/skills/beautify-github-readme",
        "先克隆：git clone https://github.com/oil-oil/beautify-github-readme.git ~/Projects/beautify-github-readme",
    ),
]

# 扫描这些目录里的失效链接（只报告，不删除）
SCAN_DIRS = (".claude/skills", ".codex/skills", ".agents/skills", ".claude/agents")


def home() -> Path:
    return Path.home()


def source_path(entry: Entry) -> Path:
    prefix, _, rel = entry.source.partition(":")
    return (REPO_ROOT / rel) if prefix == "repo" else (home() / rel)


def dest_path(entry: Entry) -> Path:
    return home() / entry.dest


def tilde(path: Path) -> str:
    try:
        return "~/" + str(path.relative_to(home()))
    except ValueError:
        return str(path)


def import_line(entry: Entry) -> str:
    return f"@{tilde(source_path(entry))}"


def _has_import(entry: Entry) -> bool:
    dest = dest_path(entry)
    if not dest.is_file():
        return False
    line = import_line(entry)
    return any(raw.strip() == line for raw in dest.read_text(encoding="utf-8").splitlines())


def _read_hook_snapshot(path: Path) -> bytes | None:
    try:
        if not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError("settings.json 必须是普通文件")
        return path.read_bytes()
    except FileNotFoundError:
        return None


def _parse_hook_settings(snapshot: bytes | None) -> dict:
    settings = json.loads(snapshot.decode("utf-8")) if snapshot is not None else {}
    if not isinstance(settings, dict) or not isinstance(settings.get("hooks", {}), dict):
        raise ValueError("settings.json 或 hooks 不是 JSON 对象")
    hooks = settings.get("hooks", {})
    for event in HOOK_MATCHERS:
        groups = hooks.get(event, [])
        if not isinstance(groups, list) or any(
            not isinstance(group, dict) or not isinstance(group.get("hooks"), list)
            for group in groups
        ):
            raise ValueError(f"{event} 的 hook 格式无效")
    return settings


def _router_command(source: Path) -> str:
    # 路径放入 shell 双引号前，转义其中仍会被 shell 解释的字符。
    quoted = str(source).translate({ord(char): "\\" + char for char in '\\"$`'})
    return f'python3 "{quoted}"'


def _python_script(parts: list[str]) -> str | None:
    """只解析直接调用和 env 启动的 Python，不展开 shell 或执行命令。"""
    if not parts:
        return None
    if parts[0] in ("env", "/usr/bin/env"):
        parts = parts[1:]
        for option in ("-i", "--"):
            if parts and parts[0] == option:
                parts = parts[1:]
        while parts and re.fullmatch(r"[A-Za-z_]\w*=.*", parts[0]):
            parts = parts[1:]
        if not parts:
            return None
    interpreter = Path(parts[0])
    if interpreter.is_absolute():
        if not re.fullmatch(r"python(?:3(?:\.\d+)?)?", interpreter.name):
            return None
    elif not re.fullmatch(r"python3(?:\.\d+)?", parts[0]):
        return None
    i = 1
    while i < len(parts) and parts[i].startswith("-"):
        flag = parts[i]
        i += 1
        if flag == "--":
            break
        if flag in ("-X", "-W", "--check-hash-based-pycs"):
            i += 1
        elif not re.fullmatch(r"-[bBdEiIOPqRsSuvx]+|-[XW].+", flag):
            # -c 和 -m 后面即使出现本仓库路径，也只是参数。
            return None
    return parts[i] if i == len(parts) - 1 else None


def _is_router_command(hook: object, source: Path, command: str) -> bool:
    if not isinstance(hook, dict) or hook.get("type") != "command":
        return False
    existing = hook.get("command")
    if not isinstance(existing, str):
        return False
    if existing == command:
        return True
    # 分词会丢失引号。先排除命令替换、展开和控制符，包括双引号内的内容。
    if re.search(r"[\r\n$`();<>|&*?\[\]{}#~]", existing):
        return False
    try:
        target = _python_script(shlex.split(existing))
        if not target:
            return False
        script = Path(target)
        # Claude Code 在项目目录执行 hook，相对路径的目标随会话而变。
        return script.is_absolute() and script.resolve() == source.resolve()
    except (OSError, RuntimeError, ValueError):
        return False


def _merge_router_hooks(settings: dict, source: Path, *, install: bool) -> bool:
    command = _router_command(source)
    hooks = settings.get("hooks", {})
    changed = False
    for event, matcher in HOOK_MATCHERS.items():
        groups = hooks.get(event, [])
        kept = []
        installed = False
        router = {"type": "command", "command": command}
        for group in groups:
            remaining = []
            owns_hook = False
            matcher_ok = "matcher" not in group if matcher is None else group.get("matcher") == matcher
            for hook in group["hooks"]:
                if not _is_router_command(hook, source, command):
                    remaining.append(hook)
                    continue
                owns_hook = True
                if install and not installed:
                    router = {**hook, "command": command}
                    if matcher_ok:
                        remaining.append(router)
                        installed = True
            if remaining or not owns_hook:
                kept.append({**group, "hooks": remaining})
        if install and not installed:
            group = {"matcher": matcher} if matcher is not None else {}
            kept.append({**group, "hooks": [router]})
        if kept != groups:
            changed = True
            if kept:
                hooks[event] = kept
            else:
                del hooks[event]
    if changed:
        if hooks:
            settings["hooks"] = hooks
        else:
            del settings["hooks"]
    return changed


def state(entry: Entry) -> str:
    """返回 ok / missing / conflict / no-source / broken / repair。"""
    src, dest = source_path(entry), dest_path(entry)
    if entry.kind == "import":
        if _has_import(entry):
            return "ok" if src.exists() else "broken"
        return "missing" if src.exists() else "no-source"
    if entry.kind == "hook":
        try:
            settings = _parse_hook_settings(_read_hook_snapshot(dest))
        except (OSError, ValueError):
            return "conflict"
        command = _router_command(src)
        hooks = settings.get("hooks", {})
        has_router = any(
            _is_router_command(hook, src, command)
            for event in HOOK_MATCHERS for group in hooks.get(event, []) for hook in group["hooks"]
        )
        if not src.is_file():
            return "broken" if has_router else "no-source"
        if not _merge_router_hooks(settings, src, install=True):
            return "ok"
        return "repair" if has_router else "missing"
    if dest.is_symlink():
        if Path(dest.readlink()) != src and dest.resolve() != src.resolve():
            return "conflict"
        return "ok" if src.exists() else "broken"
    if dest.exists():
        return "conflict"
    return "missing" if src.exists() else "no-source"


STATE_TEXT = {
    "ok": "已安装",
    "missing": "未安装",
    "conflict": "冲突（位置上已有别的文件或链接，不会动它）",
    "no-source": "源不存在",
    "broken": "链接失效（源不存在）",
    "repair": "需修复（hook 命令或 matcher 不完整或不一致）",
}


def select(names: list[str], host: str | None) -> list[Entry]:
    known = {e.name for e in ENTRIES}
    unknown = [n for n in names if n not in known]
    if unknown:
        raise SystemExit(f"未知名字：{', '.join(unknown)}。可用：{', '.join(sorted(known))}")
    return [e for e in ENTRIES if (not names or e.name in names) and (host is None or e.host == host)]


def _backup(path: Path) -> Path:
    backup = path.with_name(f"{path.name}.bak-{datetime.now():%Y%m%d-%H%M%S-%f}")
    shutil.copy2(path, backup)
    return backup


def _write_hook_settings(path: Path, settings: dict, original: bytes | None) -> bool:
    content = json.dumps(settings, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as stream:
        temp_path = Path(stream.name)
        backup = None
        replaced = False
        try:
            stream.write(content)
            stream.close()
            if _read_hook_snapshot(path) != original:
                return False
            if original is not None:
                try:
                    shutil.copymode(path, temp_path)
                    backup = _backup(path)
                except FileNotFoundError:
                    if _read_hook_snapshot(path) != original:
                        return False
                    raise
                if backup.read_bytes() != original:
                    return False
            # 备份结束后再核对一次，尽量缩短核对与原子替换之间的间隔。
            if _read_hook_snapshot(path) != original:
                return False
            temp_path.replace(path)
            replaced = True
            if backup is not None:
                print(f"         已备份到 {tilde(backup)}")
            return True
        finally:
            temp_path.unlink(missing_ok=True)
            if backup is not None and not replaced:
                backup.unlink(missing_ok=True)


def _edit_router_hooks(entry: Entry, apply: bool, *, install: bool) -> bool:
    src, dest = source_path(entry), dest_path(entry)
    label = f"[{entry.host}] {tilde(dest)}"
    if install and not src.is_file():
        print(f"  缺源   {label}：{tilde(src)} 不存在")
        return False
    try:
        verb = "安装" if install else "删除"
        for _ in range(2):
            original = _read_hook_snapshot(dest)
            settings = _parse_hook_settings(original)
            if not _merge_router_hooks(settings, src, install=install):
                print(f"  跳过   {label}：{'已安装' if install else '本来就没装'}")
                return True
            if not apply or _write_hook_settings(dest, settings, original):
                print(f"  {'' if apply else '将'}{verb}   {label} 中的 {entry.name} hook")
                return True
        raise ValueError("settings.json 在重新合并后仍被其他程序修改，已取消写入")
    except (OSError, ValueError) as exc:
        print(f"  冲突   {label}：{exc}")
        return False


def do_install(entry: Entry, apply: bool) -> bool:
    if entry.kind == "hook":
        return _edit_router_hooks(entry, apply, install=True)
    st = state(entry)
    src, dest = source_path(entry), dest_path(entry)
    label = f"[{entry.host}] {tilde(dest)}"
    if st == "ok":
        print(f"  跳过   {label}：已安装")
        return True
    if st in ("conflict", "broken"):
        print(f"  冲突   {label}：{STATE_TEXT[st]}，请手动检查")
        return False
    if st == "no-source":
        print(f"  缺源   {label}：{tilde(src)} 不存在。{entry.note}".rstrip())
        return False
    if entry.kind == "import":
        print(f"  {'追加' if apply else '将追加'}   {label} 末尾加一行 {import_line(entry)}")
        if apply:
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                print(f"         已备份到 {tilde(_backup(dest))}")
                text = dest.read_text(encoding="utf-8")
                sep = "" if text.endswith("\n") or not text else "\n"
                dest.write_text(f"{text}{sep}\n{import_line(entry)}\n", encoding="utf-8")
            else:
                dest.write_text(f"{import_line(entry)}\n", encoding="utf-8")
        return True
    print(f"  {'链接' if apply else '将链接'}   {label} -> {tilde(src)}")
    if apply:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.symlink_to(src)
    return True


def do_disable(entry: Entry, apply: bool) -> bool:
    if entry.kind == "hook":
        return _edit_router_hooks(entry, apply, install=False)
    st = state(entry)
    dest = dest_path(entry)
    label = f"[{entry.host}] {tilde(dest)}"
    if st in ("missing", "no-source"):
        print(f"  跳过   {label}：本来就没装")
        return True
    if st == "conflict":
        print(f"  冲突   {label}：不是本仓库装的，不会动它")
        return False
    if entry.kind == "import":
        print(f"  {'删除' if apply else '将删除'}   {label} 里的 {import_line(entry)} 这一行")
        if apply:
            print(f"         已备份到 {tilde(_backup(dest))}")
            line = import_line(entry)
            kept = [raw for raw in dest.read_text(encoding="utf-8").splitlines() if raw.strip() != line]
            dest.write_text("\n".join(kept).rstrip("\n") + "\n", encoding="utf-8")
        return True
    print(f"  {'删链接' if apply else '将删链接'} {label}（仓库文件不受影响）")
    if apply:
        dest.unlink()
    return True


def stale_links() -> list[Path]:
    found = []
    for rel in SCAN_DIRS:
        d = home() / rel
        if d.is_dir():
            found.extend(p for p in sorted(d.iterdir()) if p.is_symlink() and not p.exists())
    return found


def cmd_status(entries: list[Entry]) -> int:
    ok = True
    for e in entries:
        st = state(e)
        ok &= st == "ok"
        mark = "✓" if st == "ok" else "✗"
        print(f"{mark} [{e.host}] {tilde(dest_path(e))}：{STATE_TEXT[st]}")
    stale = stale_links()
    if stale:
        # 可能是别的工具留下的，只提醒，不算本仓库的问题
        print("\n提醒：这些链接已失效（指向的文件不存在，脚本不会自动删）：")
        for p in stale:
            print(f"  {tilde(p)} -> {p.readlink()}")
    print("\n全部正常" if ok else "\n有需要处理的项")
    return 0 if ok else 1


def cmd_table(entries: list[Entry]) -> int:
    print("| # | 装在哪里 | 指向 | 方式 |")
    print("| --- | --- | --- | --- |")
    for i, e in enumerate(entries, 1):
        how = {"import": "引用（文件末尾一行）", "hook": "命令 hook", "link": "符号链接"}[e.kind]
        print(f"| {i} | `~/{e.dest}` | `{tilde(source_path(e))}` | {how} |")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="管理 kevin-dev-skills 的安装项")
    parser.add_argument("command", nargs="?", default="status", choices=("status", "install", "disable", "table"))
    parser.add_argument("names", nargs="*", help="只处理这些名字（默认全部）")
    parser.add_argument("--host", choices=HOSTS, help="只处理 Claude 或 Codex 那一侧")
    parser.add_argument("--apply", action="store_true", help="真的执行；不加时只预览")
    args = parser.parse_args(argv)

    entries = select(args.names, args.host)
    if args.command == "status":
        return cmd_status(entries)
    if args.command == "table":
        return cmd_table(entries)

    action = do_install if args.command == "install" else do_disable
    if not args.apply:
        print("预览（加 --apply 才会执行）：")
    results = [action(e, args.apply) for e in entries]
    if not args.apply:
        print("\n以上只是预览，没有改动任何文件。")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
