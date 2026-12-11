[English](README.md) · 中文

# kevin-dev-skills

给 AI 编程 Agent（Claude Code、Codex 及任何兼容 `SKILL.md` 的 Agent）用的一套开发流程 Skill：先摸清仓库，再按轻重写方案，把执行和独立审查交给子 Agent（比如 Codex），修缺陷先找根因，交付前按风险审查。

这是我的个人版本，目标是「Claude Code 当主 Agent，Codex 当子 Agent」。它保留了开源版的流程、脚本和测试，另外加了一层我自己的规则：

- [`kevin/overrides.md`](kevin/overrides.md)：覆盖规则，优先级高于各 Skill 里的其他内容。包括名字对照、和其他 Skill 同时命中时用哪个、派活的安全规矩、什么活派给谁，以及长任务的进度账本。

## 装了哪些

文件夹名保持原样（方便同步原作者的更新），只把要用的 5 个改了名字。

| 名字 | 原名 | 做什么 | 状态 |
| --- | --- | --- | --- |
| kevin-explore | [`oil-explore`](skills/oil-explore/SKILL.md) | 只读摸清仓库：文件在哪、谁调用谁、有哪些现成组件、测试命令 | 安装 |
| kevin-plan | [`oil-plan`](skills/oil-plan/SKILL.md) | 按轻重写方案，独立挑刺，按契约派活，验收后收尾合并 | 安装 |
| kevin-delegate | [`oil-delegate`](skills/oil-delegate/SKILL.md) | 把任务交给 Codex 等外部 CLI Agent，并把结果带回来 | 安装 |
| kevin-bug-fix | [`oil-bug-fix`](skills/oil-bug-fix/SKILL.md) | 原因不明的缺陷：先复现，找根因，在源头修，查全仓同类问题 | 安装 |
| kevin-code-review | [`oil-code-review`](skills/oil-code-review/SKILL.md) | 交付前按风险分级审查，查越界，亲自跑测试，高风险交独立 Agent | 安装 |
| —— | [`oil-research`](skills/oil-research/SKILL.md) | 联网深度调研 | 暂不安装 |
| —— | [`oil-refactor`](skills/oil-refactor/SKILL.md) | 功能不变的结构重构 | 暂不安装 |
| —— | [`oil-govern`](skills/oil-govern/SKILL.md) | 长期项目治理、分支看板 | 暂不安装 |

另外两个是我自己写的，放在 `kevin/skills/`：

| 名字 | 做什么 |
| --- | --- |
| [kevin-product-build-workflow](kevin/skills/kevin-product-build-workflow/SKILL.md) | 从零做新项目：问题 → 同类调研 → 需求 → 界面设计，之后交给 kevin-plan |
| [kevin-prior-art-research](kevin/skills/kevin-prior-art-research/SKILL.md) | 同类调研：找竞品和开源参考 |

## 安装

不用 `npx skills add`，每个 Skill 单独建一个符号链接（指向仓库里的文件夹，更新仓库就等于更新 Skill）：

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

需要 Python 3.10+ 和 Git。kevin-delegate 还需要至少一个已安装并登录的外部 Agent（例如 Codex）。

## 检查

```sh
python3 scripts/verify_repo.py
```

本机装了 opencode 时，kevin-delegate 有 3 条测试会失败：这几条测试假设本机没装 opencode，不是代码问题。

## 同步原作者的更新

```sh
git fetch upstream
git merge upstream/main
```

两份 README 在合并时永远保留我自己的版本（见 `.gitattributes`；新克隆后需要运行一次 `git config merge.ours.driver true`）。

## 未来计划

见 [ROADMAP.md](ROADMAP.md)：待办、同步作者更新、推送前检查，以及停用与恢复清单。

## 致谢

基于 [oil-oil/oil-dev-skills](https://github.com/oil-oil/oil-dev-skills)（MIT 协议）修改。流程、参考文档、脚本和测试来自原项目；本版本给 5 个 Skill 改了名字，去掉了 README 里的推广内容，并加入了上面的覆盖规则。

## 协议

[MIT](LICENSE)
