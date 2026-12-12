"""检查 kevin/ 下自己加的东西：自写 skill、全局路由表、覆盖规则的名字对照、链接清单。"""

from __future__ import annotations

import importlib.util
import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OWN_SKILLS_DIR = REPO_ROOT / "kevin" / "skills"
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
# 只在本机、被 .gitignore 忽略的文件，仓库里只放 .example 模板
LOCAL_ONLY = {"references/my-preferences.md"}


def _load_links():
    spec = importlib.util.spec_from_file_location("links_under_test", REPO_ROOT / "scripts" / "links.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module  # dataclass 需要能从 sys.modules 找到模块
    spec.loader.exec_module(module)
    return module


LINKS = _load_links()


def frontmatter(skill_md: Path) -> dict[str, str]:
    text = skill_md.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        return {}
    fields = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = value.strip().strip('"')
    return fields


def table_column(text: str, heading: str, column: int) -> list[str]:
    """取某个标题下第一张 Markdown 表的某一列（跳过表头和分隔行）。"""
    lines = text[text.index(heading):].splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("|"))
    rows = []
    for line in lines[start:]:
        if not line.startswith("|"):
            break
        rows.append(line)
    return [[c.strip() for c in row.strip("|").split("|")][column].strip("`") for row in rows[2:]]


class OwnSkillsTest(unittest.TestCase):
    def own_skills(self) -> list[Path]:
        dirs = sorted(p for p in OWN_SKILLS_DIR.iterdir() if p.is_dir() and not p.name.startswith("."))
        self.assertTrue(dirs)
        return dirs

    def test_frontmatter_name_matches_folder_and_has_description(self) -> None:
        for skill_dir in self.own_skills():
            with self.subTest(skill=skill_dir.name):
                fields = frontmatter(skill_dir / "SKILL.md")
                self.assertEqual(fields.get("name"), skill_dir.name)
                description = fields.get("description", "")
                self.assertTrue(description)
                self.assertLessEqual(len(description), 1024)

    def test_relative_links_resolve(self) -> None:
        for skill_dir in self.own_skills():
            for md in sorted(skill_dir.rglob("*.md")):
                if md.name == "my-preferences.md":
                    continue
                for target in MD_LINK_RE.findall(md.read_text(encoding="utf-8")):
                    if target.startswith(("http://", "https://", "#", "mailto:")):
                        continue
                    rel = target.split("#", 1)[0]
                    resolved = (md.parent / rel).resolve()
                    if str(resolved.relative_to(skill_dir.resolve())) in LOCAL_ONLY:
                        example = resolved.with_name(resolved.stem + ".example.md")
                        with self.subTest(file=str(md.relative_to(REPO_ROOT)), link=target):
                            self.assertTrue(example.is_file(), f"本机文件 {rel} 缺少模板 {example.name}")
                        continue
                    with self.subTest(file=str(md.relative_to(REPO_ROOT)), link=target):
                        self.assertTrue(resolved.exists(), f"链接指向的文件不存在：{target}")


class RoutingAndManifestTest(unittest.TestCase):
    def skill_entries(self) -> dict[str, list]:
        result: dict[str, list] = {}
        for entry in LINKS.ENTRIES:
            if entry.dest.startswith((".claude/skills/", ".codex/skills/")):
                result.setdefault(entry.name, []).append(entry)
        return result

    def test_routing_table_names_are_in_link_manifest(self) -> None:
        text = (REPO_ROOT / "kevin" / "global-rules.md").read_text(encoding="utf-8")
        routed = table_column(text, "## 用哪个 skill", 1)
        self.assertIn("kevin-refactor", routed)
        self.assertGreaterEqual(len(routed), 5)
        installed = self.skill_entries()
        for name in routed:
            with self.subTest(skill=name):
                self.assertIn(name, set(installed), f"路由表里的 {name} 不在 scripts/links.py 清单中")
                hosts = {e.host for e in installed[name]}
                self.assertEqual(hosts, {"claude", "codex"}, f"{name} 应同时装进 Claude 和 Codex")

    def test_overrides_installed_names_match_manifest(self) -> None:
        text = (REPO_ROOT / "kevin" / "overrides.md").read_text(encoding="utf-8")
        section = text[text.index("## 1. 名字对照"):]
        installed = self.skill_entries()
        rows = re.findall(r"^\| `([^`]+)` \| ([^|]+?) \| ([^|]+?) \|$", section, re.M)
        self.assertTrue(rows)
        for original, alias, status in rows:
            with self.subTest(original=original):
                if status.startswith("已安装"):
                    expected_source = (
                        "repo:kevin/skills/kevin-prior-art-research" if original == "oil-research"
                        else f"repo:skills/{original}"
                    )
                    if original == "oil-research":
                        self.assertIn("模式 B", status)
                    self.assertIn(alias, installed)
                    self.assertEqual({entry.source for entry in installed[alias]}, {expected_source})
                else:
                    self.assertNotIn(original, installed)

    def test_repo_skill_sources_declare_the_installed_name(self) -> None:
        for name, entries in self.skill_entries().items():
            source = LINKS.source_path(entries[0])
            if not entries[0].source.startswith("repo:"):
                continue
            with self.subTest(skill=name):
                self.assertTrue((source / "SKILL.md").is_file())
                self.assertEqual(frontmatter(source / "SKILL.md").get("name"), name)

    def test_installed_kevin_descriptions(self) -> None:
        for name, entries in self.skill_entries().items():
            if not name.startswith("kevin-"):
                continue
            with self.subTest(skill=name):
                description = frontmatter(LINKS.source_path(entries[0]) / "SKILL.md")["description"]
                self.assertLessEqual(len(description), 320)
                if name == "kevin-product-build-workflow":
                    for phrase in ("帮我做一个…", "复盘", "拆版本", "MVP怎么做", "重新审视这个项目", "版本规划", "分阶段实现"):
                        self.assertIn(phrase, description)

    def test_other_repo_sources_exist(self) -> None:
        for entry in LINKS.ENTRIES:
            if entry.source.startswith("repo:"):
                with self.subTest(dest=entry.dest):
                    self.assertTrue(LINKS.source_path(entry).exists())


if __name__ == "__main__":
    unittest.main()
