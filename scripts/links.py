#!/usr/bin/env python3
"""管理 kevin-dev-skills 装进 Claude Code 和 Codex 的符号链接（Python 3.10+ 标准库）。

清单写在下面的 ENTRIES 里，是安装位置的唯一来源；ROADMAP 里的表用 `table` 子命令生成。

用法：
  python3 scripts/links.py status              # 查看每一项的状态（默认）
  python3 scripts/links.py install [名字...]    # 预览要建的链接
  python3 scripts/links.py install --apply     # 真的建链接
  python3 scripts/links.py disable kevin-delegate --apply   # 停用（只删链接，不动仓库）
  python3 scripts/links.py table               # 输出 Markdown 表

安全规则：
- install / disable 默认只预览，加 --apply 才动手。
- 从不覆盖或删除不是符号链接的文件；指向别处的链接也不动，只报冲突。
- 改 ~/.claude/CLAUDE.md 前先在同目录留一份带时间戳的备份。
"""

from __future__ import annotations

import argparse
import shutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path

if sys.version_info < (3, 10):
    sys.stderr.write("错误：需要 Python 3.10 或更高版本。\n")
    raise SystemExit(2)

REPO_ROOT = Path(__file__).resolve().parents[1]
HOSTS = ("claude", "codex")


@dataclass(frozen=True)
class Entry:
    name: str          # 用来筛选的名字，同名的 Claude、Codex 两项一起处理
    host: str          # claude / codex
    kind: str          # link：符号链接；import：CLAUDE.md 里的一行引用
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
    *_skill_pair("kevin-product-build-workflow", "repo:kevin/skills/kevin-product-build-workflow"),
    *_skill_pair("kevin-prior-art-research", "repo:kevin/skills/kevin-prior-art-research"),
    Entry("explorer", "claude", "link", ".claude/agents/explorer.md", "repo:kevin/agents/explorer.md"),
    Entry("global-rules", "codex", "link", ".codex/AGENTS.md", "repo:kevin/global-rules.md"),
    Entry("global-rules", "claude", "import", ".claude/CLAUDE.md", "repo:kevin/global-rules.md"),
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


def state(entry: Entry) -> str:
    """返回 ok / missing / conflict / no-source / broken。"""
    src, dest = source_path(entry), dest_path(entry)
    if entry.kind == "import":
        if _has_import(entry):
            return "ok" if src.exists() else "broken"
        return "missing" if src.exists() else "no-source"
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
}


def select(names: list[str], host: str | None) -> list[Entry]:
    known = {e.name for e in ENTRIES}
    unknown = [n for n in names if n not in known]
    if unknown:
        raise SystemExit(f"未知名字：{', '.join(unknown)}。可用：{', '.join(sorted(known))}")
    return [e for e in ENTRIES if (not names or e.name in names) and (host is None or e.host == host)]


def _backup(path: Path) -> Path:
    backup = path.with_name(f"{path.name}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(path, backup)
    return backup


def do_install(entry: Entry, apply: bool) -> bool:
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
        how = "引用（文件末尾一行）" if e.kind == "import" else "符号链接"
        print(f"| {i} | `~/{e.dest}` | `{tilde(source_path(e))}` | {how} |")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="管理 kevin-dev-skills 的符号链接")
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
