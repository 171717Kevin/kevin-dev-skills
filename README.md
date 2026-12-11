English · [中文](README.zh-CN.md)

# kevin-dev-skills

A set of development-workflow skills for AI coding agents (Claude Code, Codex and any `SKILL.md`-compatible agent): map the repository first, plan in proportion to the task, hand implementation and independent review to a sub-agent such as Codex, find the root cause before fixing a bug, and review by risk before shipping.

This is my personal edition, set up for "Claude Code as the main agent, Codex as the sub-agent". It keeps the original workflows, scripts and tests, and adds a layer of my own rules:

- [`kevin/overrides.md`](kevin/overrides.md): rules that take priority over everything else in the skills — name mapping, which skill wins when several match, safety rules for delegation, who gets which task, and a progress log for long tasks.

## What is installed

Folder names stay unchanged so upstream updates still merge cleanly; only the five skills I use are renamed.

| Name | Original | What it does | Status |
| --- | --- | --- | --- |
| kevin-explore | [`oil-explore`](skills/oil-explore/SKILL.md) | Read-only map of the repo: where things are, call paths, reusable pieces, test commands | Installed |
| kevin-plan | [`oil-plan`](skills/oil-plan/SKILL.md) | Plans sized to the task, independent critique, contract-based delegation, acceptance and merge | Installed |
| kevin-delegate | [`oil-delegate`](skills/oil-delegate/SKILL.md) | Hands a task to an external CLI agent such as Codex and brings the result back | Installed |
| kevin-bug-fix | [`oil-bug-fix`](skills/oil-bug-fix/SKILL.md) | Bugs with unknown causes: reproduce, find the root cause, fix at the source, sweep for the same pattern | Installed |
| kevin-code-review | [`oil-code-review`](skills/oil-code-review/SKILL.md) | Risk-tiered review before delivery: scope check, real test runs, independent reviewer for risky changes | Installed |
| — | [`oil-research`](skills/oil-research/SKILL.md) | In-depth web research | Not installed |
| — | [`oil-refactor`](skills/oil-refactor/SKILL.md) | Behavior-preserving refactors | Not installed |
| — | [`oil-govern`](skills/oil-govern/SKILL.md) | Long-term project governance, branch board | Not installed |

Two more are my own, kept in `kevin/skills/`:

| Name | What it does |
| --- | --- |
| [kevin-product-build-workflow](kevin/skills/kevin-product-build-workflow/SKILL.md) | New projects from zero: problem → prior art → requirements → UI design, then hand over to kevin-plan |
| [kevin-prior-art-research](kevin/skills/kevin-prior-art-research/SKILL.md) | Prior-art research: competitors and open-source references |

## Install

Instead of `npx skills add`, link each skill folder (updating the repo updates the skill):

```sh
cd ~/Projects
git clone https://github.com/171717Kevin/kevin-dev-skills.git
for s in explore plan delegate bug-fix code-review; do
  ln -s ~/Projects/kevin-dev-skills/skills/oil-$s ~/.claude/skills/kevin-$s
  ln -s ~/Projects/kevin-dev-skills/skills/oil-$s ~/.codex/skills/kevin-$s
done
for s in product-build-workflow prior-art-research; do
  ln -s ~/Projects/kevin-dev-skills/kevin/skills/kevin-$s ~/.claude/skills/kevin-$s
  ln -s ~/Projects/kevin-dev-skills/kevin/skills/kevin-$s ~/.codex/skills/kevin-$s
done
ln -s ~/Projects/kevin-dev-skills/kevin/agents/explorer.md ~/.claude/agents/explorer.md
```

Requires Python 3.10+ and Git. kevin-delegate also needs at least one installed and signed-in external agent (for example Codex).

## Checks

```sh
python3 scripts/verify_repo.py
```

If opencode is installed on the machine, three kevin-delegate tests fail: they assume opencode is absent. This is not a code problem.

## Syncing upstream

```sh
git fetch upstream
git merge upstream/main
```

Both READMEs always keep my version during merges (see `.gitattributes`; after a fresh clone, run `git config merge.ours.driver true` once).

## Roadmap

See [ROADMAP.md](ROADMAP.md) (in Chinese): to-dos, syncing upstream, pre-push checks, and how to disable or restore each installed link.

## Credits

Based on [oil-oil/oil-dev-skills](https://github.com/oil-oil/oil-dev-skills) (MIT). The workflows, references, scripts and tests come from the original project; this edition renames five skills, removes promotional content from the README, and adds the overrides file above.

## License

[MIT](LICENSE)
