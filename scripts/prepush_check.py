#!/usr/bin/env python3
"""推送前检查（Python 3.10+ 标准库）。这个 fork 是公开仓库，推送会公开所有新提交。

检查三件事：
1. 还没推送的提交里，新增的行有没有本机路径、本机用户名或其他敏感词；
2. 这些提交的作者和提交者邮箱是不是 GitHub noreply；
   （第 1、2 条跳过 upstream/main 已有的提交：那是原作者仓库里本来就公开的内容）
3. 跑测试：默认只跑根目录 tests/（几秒）；加 --full 跑 scripts/verify_repo.py（约 2–3 分钟）。

另外按 ROADMAP「之后再说」里的「下次复查」一行，到日期或派活记录够数时提醒一句（不拦推送）。

用法：
  python3 scripts/prepush_check.py              # 对比 origin/main
  python3 scripts/prepush_check.py --full
  python3 scripts/prepush_check.py --base upstream/main

也可以当 git pre-push 钩子用：ln -s ../../scripts/prepush_check.py .git/hooks/pre-push
额外的敏感词写在 .git/prepush-words（每行一个，不进仓库）。
"""

from __future__ import annotations

import argparse
import datetime as dt
import getpass
import os
import re
import subprocess
import sys
from pathlib import Path

if sys.version_info < (3, 10):
    sys.stderr.write("错误：需要 Python 3.10 或更高版本。\n")
    raise SystemExit(2)

REPO_ROOT = Path(__file__).resolve().parents[1]
SELF = "scripts/prepush_check.py"
# 本脚本自己含这些词，扫描时跳过它
NOREPLY_RE = re.compile(r"(^|[.+@])noreply\b|users\.noreply\.github\.com$")


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True
    ).stdout


def sensitive_words() -> list[str]:
    words = ["/" + "Users/", "/home/" + getpass.getuser(), getpass.getuser()]
    extra = REPO_ROOT / ".git" / "prepush-words"
    if extra.is_file():
        words += [w.strip() for w in extra.read_text(encoding="utf-8").splitlines() if w.strip()]
    return [w for w in dict.fromkeys(words) if len(w) >= 3]


UPSTREAM = "upstream/main"


def own_range(base: str) -> list[str]:
    """待推送的提交里只看自己的：原作者仓库（upstream/main）已有的提交本来就公开，跳过。"""
    has_upstream = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"{UPSTREAM}^{{commit}}"],
        cwd=REPO_ROOT, capture_output=True,
    ).returncode == 0
    return [f"{base}..HEAD", "--not", UPSTREAM] if has_upstream else [f"{base}..HEAD"]


def check_diff(base: str) -> list[str]:
    diff = git("log", "-p", "--format=commit %h", *own_range(base), "--", ".", f":!{SELF}")
    words = sensitive_words()
    problems, commit, path = [], "", ""
    for line in diff.splitlines():
        if line.startswith("commit "):
            commit = line.split()[1]
        elif line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else line[4:]
        elif line.startswith("+") and not line.startswith("+++"):
            for word in words:
                if word.lower() in line.lower():
                    problems.append(f"{commit} {path}：含「{word}」：{line[1:].strip()[:120]}")
    return problems


def check_emails(base: str) -> list[str]:
    rows = git("log", "--format=%h%x09%ae%x09%ce", *own_range(base)).splitlines()
    problems = []
    for row in rows:
        commit, author, committer = row.split("\t")
        for role, email in (("作者", author), ("提交者", committer)):
            if not NOREPLY_RE.search(email):
                problems.append(f"{commit} {role}邮箱不是 noreply：{email}")
    return problems


REVIEW_DATE_RE = re.compile(r"下次复查：(\d{4}-\d{2}-\d{2})")
REVIEW_RUNS_RE = re.compile(r"派活记录满 (\d+) 条")


def delegate_run_count() -> int:
    state = os.environ.get("OIL_DELEGATE_HOME") or str(Path.home() / ".oil-delegate")
    runs = Path(state).expanduser() / "runs"
    return sum(1 for p in runs.iterdir() if p.is_dir()) if runs.is_dir() else 0


def review_reminder(roadmap: str, today: dt.date, runs: int) -> str | None:
    """到了 ROADMAP 写的复查日期或派活条数，返回提醒；否则返回 None。"""
    reasons = []
    date = REVIEW_DATE_RE.search(roadmap)
    if date and today >= dt.date.fromisoformat(date.group(1)):
        reasons.append(f"已到复查日期 {date.group(1)}")
    limit = REVIEW_RUNS_RE.search(roadmap)
    if limit and runs >= int(limit.group(1)):
        reasons.append(f"派活记录已有 {runs} 条（门槛 {limit.group(1)}）")
    if not reasons:
        return None
    return "该复查 ROADMAP「之后再说」了：" + "；".join(reasons) + "。处理完把日期和条数往后调。"


def run_tests(full: bool) -> bool:
    if full:
        cmd = [sys.executable, "scripts/verify_repo.py"]
    else:
        cmd = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"]
    print(f"==> {' '.join(cmd[1:])}", flush=True)
    return subprocess.run(cmd, cwd=REPO_ROOT, check=False).returncode == 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="推送前检查")
    parser.add_argument("--base", default="origin/main", help="和哪个分支比（默认 origin/main）")
    parser.add_argument("--full", action="store_true", help="跑完整的 verify_repo.py")
    # 当 pre-push 钩子时 git 会传远端名和地址，忽略即可
    args, _ = parser.parse_known_args(argv)

    count = int(git("rev-list", "--count", f"{args.base}..HEAD").strip() or 0)
    print(f"==> 待推送的提交：{count} 个（相对 {args.base}）", flush=True)
    problems = check_diff(args.base) + check_emails(args.base) if count else []
    for problem in problems:
        print(f"  ✗ {problem}")
    if not problems:
        print("  ✓ 没发现本机路径、敏感词，邮箱都是 noreply")

    tests_ok = run_tests(args.full)

    roadmap = REPO_ROOT / "ROADMAP.md"
    if roadmap.is_file():
        note = review_reminder(roadmap.read_text(encoding="utf-8"), dt.date.today(), delegate_run_count())
        if note:
            print(f"\n提醒：{note}")
    ok = not problems and tests_ok
    print("\n可以推送" if ok else "\n先处理上面的问题再推送")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
