[English](README.md) · 简体中文

# kevin-dev-skills

一套给 Claude Code 和 Codex 用的开发 Skill。想从零做产品、给现有项目加功能、排查缺陷或审查改动，都可以按任务选一个 Skill 开始。

<p align="center">
  <img src="./assets/readme/kevin-hero.zh-CN.svg" width="100%" alt="先找对产品，再写需求。竞品地图包括直接竞品、间接方案、平台已有功能和用户当前做法。">
</p>

## Skill 清单

| Skill | 什么时候用 |
| --- | --- |
| [kevin-product-build-workflow](kevin/skills/kevin-product-build-workflow/SKILL.md) | 从零做产品，或重新梳理半成品。先理清问题、需求和界面，再交给 `kevin-plan` 做技术方案。 |
| [kevin-prior-art-research](kevin/skills/kevin-prior-art-research/SKILL.md) | 找同类产品、开源项目或参考实现，附上信源和日期。 |
| [kevin-explore](skills/oil-explore/SKILL.md) | 先看懂陌生仓库，找调用链、现有实现和测试命令。 |
| [kevin-plan](skills/oil-plan/SKILL.md) | 给现有项目的改动写方案、定范围，明确怎么验收。 |
| [kevin-delegate](skills/oil-delegate/SKILL.md) | 把范围明确的任务交给 Codex 等外部 CLI Agent，并把结果带回当前会话。 |
| [kevin-bug-fix](skills/oil-bug-fix/SKILL.md) | 复现原因不明的缺陷，找到根因，排查同类问题。 |
| [kevin-code-review](skills/oil-code-review/SKILL.md) | 交付前查改动是否越界、验证是否充分。高风险改动交给独立 Agent 审查。 |

<p align="center">
  <img src="./assets/readme/kevin-workflow.zh-CN.svg" width="100%" alt="常规新项目前期准备。用 BRIEF.md 定义用户、痛点、约束和范围。用 LANDSCAPE.md 对比方案、核对信源日期和证据等级，再决定继续、转向、fork 或放弃。确认继续后，用 SPEC.md 定 MVP 优先级、场景和验收标准，用 DESIGN.md 定流程、线框、组件和页面状态。">
</p>

## 安装

把七个 Skill 用符号链接装进 Claude Code 和 Codex，更新仓库即可更新已链接的 Skill。辅助脚本需要 Python 3.10+ 和 Git。`kevin-delegate` 还需要至少一个已安装并登录的外部 CLI Agent，例如 Codex。

首次使用时先克隆这个 fork。如果同一位置已经有仓库，从 `repo_dir=...` 开始执行。

```sh
mkdir -p "$HOME/Projects"
git clone https://github.com/171717Kevin/kevin-dev-skills.git "$HOME/Projects/kevin-dev-skills"

repo_dir="$HOME/Projects/kevin-dev-skills"
for skill_dir in "$HOME/.claude/skills" "$HOME/.codex/skills"; do
  mkdir -p "$skill_dir"
  for skill in explore plan delegate bug-fix code-review product-build-workflow prior-art-research; do
    destination="$skill_dir/kevin-$skill"
    if [ -e "$destination" ] || [ -L "$destination" ]; then
      printf 'Already exists: %s\n' "$destination"
      continue
    fi
    case "$skill" in
      product-build-workflow|prior-art-research) source="$repo_dir/kevin/skills/kevin-$skill" ;;
      *) source="$repo_dir/skills/oil-$skill" ;;
    esac
    ln -s "$source" "$destination"
  done
done
```

下面是 [ROADMAP.md](ROADMAP.md) 记录的额外配置，可以按需启用。

- **Claude Code。** 把 [`kevin/agents/explorer.md`](kevin/agents/explorer.md) 链接到 `~/.claude/agents/explorer.md`，用于只读摸底。在 `~/.claude/CLAUDE.md` 末尾追加 `@~/Projects/kevin-dev-skills/kevin/global-rules.md`，加载共用的任务路由规则。
- **Codex。** 首次配置时，把 [`kevin/global-rules.md`](kevin/global-rules.md) 链接到 `~/.codex/AGENTS.md`。如果文件已有自己的指令，保留这些指令，再把规则手动加进去。
- **独立工具。** [oil-skill-creator](https://github.com/oil-oil/oil-skill-creator) 和 [beautify-github-readme](https://github.com/oil-oil/beautify-github-readme) 都从各自的上游仓库安装到两个宿主，链接位置见 ROADMAP。

## 用法与覆盖规则

给已有项目加功能时，可以这样告诉 Agent：

```text
用 kevin-plan 给 CSV 导出写个方案，先找能复用的代码，说清楚怎么验收。
我确认后，再用 kevin-delegate 把实现交给 Codex。
交付前用 kevin-code-review 审查改动，并给我看验证结果。
```

[`kevin/overrides.md`](kevin/overrides.md) 约定了多个 Skill 都适用时选哪个、任务交给谁、哪些操作要确认，以及长任务怎么记录进度。优先级从高到低是用户本次的明确要求、覆盖规则、项目约定、上游 Skill 的默认做法。

## 维护

<details>
<summary>验证仓库与同步上游</summary>

来自上游的 Skill 在 `skills/oil-*` 下沿用原目录名，方便同步。`oil-research`、`oil-refactor` 和 `oil-govern` 一并保留在仓库中，安装脚本只链接上表中的 Skill。

在仓库目录运行验证：

```sh
python3 scripts/verify_repo.py
```

安装了 opencode 时，`kevin-delegate` 的三条已知测试可能失败，因为这些测试假设环境里没有 opencode。

同步上游时，新克隆的仓库先登记一次远程地址，再获取并合并：

```sh
git remote add upstream https://github.com/oil-oil/oil-dev-skills.git
git config merge.ours.driver true
git fetch upstream
git merge upstream/main
python3 scripts/verify_repo.py
```

[`.gitattributes`](.gitattributes) 给两份 README 指定了 `ours` 合并驱动。完成上述本地配置后，驱动处理内容合并时会保留 fork 的版本。安装清单、上游同步和链接停用与恢复方法见 [ROADMAP.md](ROADMAP.md)。

</details>

## 致谢与协议

基于 **oil-oil** 的 [oil-oil/oil-dev-skills](https://github.com/oil-oil/oil-dev-skills)。上游提供了开发流程、参考文档、脚本和测试。这个 fork 在 `kevin/skills/` 下加入了自写的 `kevin-product-build-workflow` 和 `kevin-prior-art-research`，并提供共用的覆盖规则。

[MIT 协议](LICENSE)
