#!/usr/bin/env python3
"""把 Skill 文档里的上游名字换成已安装的名字（Python 3.10+）。"""

from __future__ import annotations

import argparse
import re
from collections.abc import Iterator
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
RENAMES = {
    "oil-explore": "kevin-explore",
    "oil-plan": "kevin-plan",
    "oil-bug-fix": "kevin-bug-fix",
    "oil-code-review": "kevin-code-review",
    "oil-delegate": "kevin-delegate",
    "oil-refactor": "kevin-refactor",
    "oil-research": "kevin-prior-art-research",
}
SKILL_DIRS = tuple(name for name in RENAMES if name != "oil-research")
OLD_NAMES = "|".join(RENAMES)
# 先匹配链接目标、URL 和偏好写法，让它们跳过最后一个替换分支。
REFERENCES = re.compile(
    r"(?<=\])\([ \t\r\n]*(?:<[^>\r\n]*>|(?:\\[^\r\n]|[^()\\\s]|\([^()\r\n]*\))*)"
    r"""(?:[ \t\r\n]+(?:"[^"\r\n]*"|'[^'\r\n]*'|\([^()\r\n]*\)))?[ \t\r\n]*\)"""
    r"|^[ \t]{0,3}\[[^\]\r\n]+\]:[ \t]*(?:<[^>\r\n]*>|[^\s]+)"
    r"""|(?<![a-zA-Z0-9_])(?:[a-zA-Z][a-zA-Z0-9+.-]*://|www\.|mailto:|//)[^\s<>"'\x60，。；、：！？（）【】]+"""
    r"""|(?:(?<![a-zA-Z0-9_-])["']?(?:PREFS|\$(?:PREFS|\{PREFS\}))["']?[ \t]+(?:get|set|unset)[ \t]+["']?"""
    r"""|(?:^[ \t]*(?:>[ \t]*)*|[`*_~"'“‘])##[ \t]+(?:<code>[ \t]*)?[`*_~"'“‘(\[]*)"""
    rf"(?:{OLD_NAMES})(?![a-zA-Z0-9_-])"
    rf"|(?<![a-zA-Z0-9_./\\-])(?P<name>{OLD_NAMES})(?![a-zA-Z0-9_/\\-]|\.[\w-])",
    re.MULTILINE,
)


def rename_references(source: str) -> tuple[str, int]:
    count = 0

    def replace(match: re.Match[str]) -> str:
        nonlocal count
        name = match["name"]
        if name is None:
            return match[0]
        count += 1
        return RENAMES[name]

    return REFERENCES.sub(replace, source), count


def skill_files(root: Path) -> Iterator[Path]:
    for name in SKILL_DIRS:
        skill_dir = root / "skills" / name
        refs = skill_dir / "references"
        if skill_dir.is_symlink():
            continue
        paths = [skill_dir / "SKILL.md"]
        if not refs.is_symlink():
            paths.extend(sorted(refs.glob("*.md")))
        for path in paths:
            if not path.name.startswith("README") and not path.is_symlink() and path.is_file():
                yield path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="写入仓库文件")
    mode.add_argument("--check", action="store_true", help="有待改内容时退出码为 1")
    args = parser.parse_args()
    files = lines = references = 0
    for path in skill_files(REPO_ROOT):
        source = path.read_bytes().decode("utf-8")
        updated, changed_refs = rename_references(source)
        if not changed_refs:
            continue
        changed_lines = sum(
            before != after for before, after in zip(source.splitlines(), updated.splitlines())
        )
        print(f"{path.relative_to(REPO_ROOT)}：{changed_lines} 行，{changed_refs} 处")
        files += 1
        lines += changed_lines
        references += changed_refs
        if args.apply:
            path.write_bytes(updated.encode("utf-8"))
    label = "已改" if args.apply else "待改"
    print(f"{label}：{files} 个文件，{lines} 行，{references} 处")
    return int(args.check and files > 0)


if __name__ == "__main__":
    raise SystemExit(main())
