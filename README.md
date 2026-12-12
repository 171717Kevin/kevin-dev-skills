English · [简体中文](README.zh-CN.md)

# kevin-dev-skills

Development skills for Claude Code and Codex. Pick a skill when you need to start a product, plan a feature, investigate a bug, or review a change.

<p align="center">
  <img src="./assets/readme/kevin-hero.svg" width="100%" alt="Product discovery maps direct competitors, indirect alternatives, platform features, and existing workarounds before drafting requirements.">
</p>

## Skills

| Skill | When to use it |
| --- | --- |
| [kevin-product-build-workflow](kevin/skills/kevin-product-build-workflow/SKILL.md) | Start a product, reassess a partly built one, or split an idea into versions from V0.1 to V1.0. Clarify the problem, requirements, and interface, then hand technical planning to `kevin-plan`. |
| [kevin-prior-art-research](kevin/skills/kevin-prior-art-research/SKILL.md) | Find comparable products, open-source projects, or reference implementations, with sources and dates. |
| [kevin-explore](skills/oil-explore/SKILL.md) | Map an unfamiliar codebase and find call paths, reusable code, and test commands. |
| [kevin-plan](skills/oil-plan/SKILL.md) | Plan a change in an existing project, agree on its scope, and define how to verify it. |
| [kevin-delegate](skills/oil-delegate/SKILL.md) | Hand a scoped task to an external CLI agent such as Codex and bring the result back to the current session. |
| [kevin-bug-fix](skills/oil-bug-fix/SKILL.md) | Reproduce a bug with an unknown cause, find its source, and check for similar cases. |
| [kevin-code-review](skills/oil-code-review/SKILL.md) | Check the diff against scope and verify the evidence before delivery. Use an independent reviewer for high-risk changes. |
| [kevin-refactor](skills/oil-refactor/SKILL.md) | Restructure code while preserving external behavior, then verify equivalence. |

<p align="center">
  <img src="./assets/readme/kevin-workflow.svg" width="100%" alt="A standard new-product workflow. Define users, pain points, constraints, and scope in BRIEF.md. In LANDSCAPE.md, compare alternatives, check links, dates, and evidence strength, then decide whether to proceed, pivot, fork, or stop. If proceeding, define priorities, scenarios, and acceptance criteria in SPEC.md. Use DESIGN.md for flows, wireframes, components, and page states before technical planning.">
</p>

## Install

The eight skills are symlinked into Claude Code and Codex, so updating the checkout updates the linked skills. The helper scripts require Python 3.10+ and Git. `kevin-delegate` also needs an installed and signed-in external CLI agent, such as Codex.

For a fresh checkout, clone the fork first; skip the clone if you already have one. `scripts/links.py` reads the install manifest. Without `--apply` it only previews. When creating symlinks it leaves existing files and links to other targets intact.

```sh
mkdir -p "$HOME/Projects"
git clone https://github.com/171717Kevin/kevin-dev-skills.git "$HOME/Projects/kevin-dev-skills"

cd "$HOME/Projects/kevin-dev-skills"
python3 scripts/links.py install kevin-explore kevin-plan kevin-delegate kevin-bug-fix kevin-code-review kevin-refactor kevin-product-build-workflow kevin-prior-art-research --apply
python3 scripts/links.py status
```

The optional host setup below is in the same manifest, for example `python3 scripts/links.py install explorer --apply`. Running `install` without names installs all 24 entries. Use `disable` to turn entries off; [ROADMAP.md](ROADMAP.md) lists them all.

- **Claude Code.** Link [`kevin/agents/explorer.md`](kevin/agents/explorer.md) to `~/.claude/agents/explorer.md` for read-only code exploration (`explorer`). Add `@~/Projects/kevin-dev-skills/kevin/global-rules.md` to the end of `~/.claude/CLAUDE.md` to load the shared routing rules (`global-rules --host claude`; the script backs up the file first).
- **Optional Claude Code hook.** Run `python3 scripts/links.py install skill-router --apply`. The hook injects routing rules at session start and reminds the agent on the fourth read or search in a turn (and again on the tenth) if it hasn't used `kevin-explore` or an explorer agent. Editing a file stops reminders for the rest of that turn. The script backs up an existing `~/.claude/settings.json` before changing it and manages only its own hook entries. To disable it, run `python3 scripts/links.py disable skill-router --apply`.
- **Codex.** For a fresh setup, link [`kevin/global-rules.md`](kevin/global-rules.md) to `~/.codex/AGENTS.md`. If the file already contains your own instructions, the script reports a conflict instead of overwriting it; keep them and add the rules manually.
- **Separate tools.** [oil-skill-creator](https://github.com/oil-oil/oil-skill-creator) and [beautify-github-readme](https://github.com/oil-oil/beautify-github-readme) are installed in both hosts from their own upstream checkouts. Clone them into `~/Projects` first; the script prints the clone command when one is missing.

## Usage and overrides

For a feature in an existing project, you can ask your agent:

```text
Use kevin-plan to scope CSV export, find reusable code, and decide how to verify it.
Wait for me to confirm the plan, then send the implementation to Codex with kevin-delegate.
Before delivery, review the changes with kevin-code-review and show me the checks.
```

[`kevin/overrides.md`](kevin/overrides.md) defines which skill to use when several apply, who gets each task, which actions need confirmation, and how to track longer tasks. The current user's explicit request takes priority, followed by the overrides, project conventions, and upstream skill defaults.

## Maintenance

Starting with v0.1.0, this repository uses Git tags and [GitHub Releases](https://github.com/171717Kevin/kevin-dev-skills/releases) to track versions and publish release notes. Each skill tracks its own version in `metadata.version`.

<details>
<summary>Verify the repository and sync upstream</summary>

Upstream skills keep their original paths under `skills/oil-*` to simplify syncs. `oil-research` and `oil-govern` stay in the repository. The install script links the skills in the table above.

Run the repository checks from the checkout:

```sh
python3 scripts/verify_repo.py
```

Before pushing, run `python3 scripts/prepush_check.py`. It checks unpushed commits for local paths and non-noreply author emails, then runs the quick root tests; `--full` runs the full check instead.

To sync upstream, register the remote once on a fresh clone, then fetch and merge:

```sh
git remote add upstream https://github.com/oil-oil/oil-dev-skills.git
git config merge.ours.driver true
git fetch upstream
git merge upstream/main
```

Preview old skill references after each merge, apply the unambiguous replacements, then check what remains.

```sh
python3 scripts/rename_skill_refs.py
python3 scripts/rename_skill_refs.py --apply
python3 scripts/rename_skill_refs.py --check
```

`--check` is read-only. Exit code `1` means automatic replacements remain, `2` means only manual review remains, and `0` means the check passed. Resolve any flagged references, rerun `--check`, then verify the repository.

```sh
python3 scripts/verify_repo.py
```

[`.gitattributes`](.gitattributes) assigns both README files to the `ours` merge driver. The local configuration above makes that driver retain the fork's copy when handling a content merge. [ROADMAP.md](ROADMAP.md) documents the installation inventory, upstream sync, and how to disable or restore links.

</details>

## Credits and license

Based on [oil-oil/oil-dev-skills](https://github.com/oil-oil/oil-dev-skills) by **oil-oil**, which provides the upstream workflows, documentation, scripts, and tests. This fork adds `kevin-product-build-workflow` and `kevin-prior-art-research` under `kevin/skills/`, along with shared overrides.

[MIT License](LICENSE)
