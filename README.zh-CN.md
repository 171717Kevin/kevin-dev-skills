[English](README.md) · 简体中文

# kevin-dev-skills

一套给 Claude Code 和 Codex 用的开发 Skill。想从零做产品、给现有项目加功能、排查缺陷或审查改动，都可以按任务选一个 Skill 开始。

<p align="center">
  <img src="./assets/readme/kevin-hero.zh-CN.svg" width="100%" alt="先找对产品，再写需求。竞品地图包括直接竞品、间接方案、平台已有功能和用户当前做法。">
</p>

## Skill 清单

| Skill | 什么时候用 |
| --- | --- |
| [kevin-product-build-workflow](kevin/skills/kevin-product-build-workflow/SKILL.md) | 从零做产品、重新梳理半成品，或把想法拆成 V0.1 → V1.0 的版本。先理清问题、需求和界面，再交给 `kevin-plan` 做技术方案。 |
| [kevin-prior-art-research](kevin/skills/kevin-prior-art-research/SKILL.md) | 找同类产品、开源项目或参考实现，附上信源和日期。 |
| [kevin-explore](skills/oil-explore/SKILL.md) | 先看懂陌生仓库，找调用链、现有实现和测试命令。 |
| [kevin-plan](skills/oil-plan/SKILL.md) | 给现有项目的改动写方案、定范围，明确怎么验收。 |
| [kevin-delegate](skills/oil-delegate/SKILL.md) | 把范围明确的任务交给 Codex 等外部 CLI Agent，并把结果带回当前会话。 |
| [kevin-bug-fix](skills/oil-bug-fix/SKILL.md) | 复现原因不明的缺陷，找到根因，排查同类问题。 |
| [kevin-code-review](skills/oil-code-review/SKILL.md) | 交付前查改动是否越界、验证是否充分。高风险改动交给独立 Agent 审查。 |
| [kevin-refactor](skills/oil-refactor/SKILL.md) | 拆分和整理代码结构，验证改动前后外部行为一致。 |

<p align="center">
  <img src="./assets/readme/kevin-workflow.zh-CN.svg" width="100%" alt="常规新项目前期准备。用 BRIEF.md 定义用户、痛点、约束和范围。用 LANDSCAPE.md 对比方案、核对信源日期和证据等级，再决定继续、转向、fork 或放弃。确认继续后，用 SPEC.md 定 MVP 优先级、场景和验收标准，用 DESIGN.md 定流程、线框、组件和页面状态。">
</p>

## 安装

把八个 Skill 用符号链接装进 Claude Code 和 Codex，更新仓库即可更新已链接的 Skill。辅助脚本需要 Python 3.10+ 和 Git。`kevin-delegate` 还需要至少一个已安装并登录的外部 CLI Agent，例如 Codex。

首次使用时先克隆这个 fork，已有仓库就跳过克隆。`scripts/links.py` 按清单安装。不加 `--apply` 只预览。创建符号链接时，保留已有文件和指向别处的链接。

```sh
mkdir -p "$HOME/Projects"
git clone https://github.com/171717Kevin/kevin-dev-skills.git "$HOME/Projects/kevin-dev-skills"

cd "$HOME/Projects/kevin-dev-skills"
python3 scripts/links.py install kevin-explore kevin-plan kevin-delegate kevin-bug-fix kevin-code-review kevin-refactor kevin-product-build-workflow kevin-prior-art-research --apply
python3 scripts/links.py status
```

下面的额外配置也在同一份清单里，可以按需启用，例如 `python3 scripts/links.py install explorer --apply`。不带名字运行 `install` 会装全部 24 项。停用用 `disable`，完整列表见 [ROADMAP.md](ROADMAP.md)。

- **Claude Code。** 把 [`kevin/agents/explorer.md`](kevin/agents/explorer.md) 链接到 `~/.claude/agents/explorer.md`，用于只读摸底（`explorer`）。在 `~/.claude/CLAUDE.md` 末尾追加 `@~/Projects/kevin-dev-skills/kevin/global-rules.md`，加载共用的任务路由规则（`global-rules --host claude`，改文件前自动备份）。
- **Claude Code 提醒 hook（可选）。** 运行 `python3 scripts/links.py install skill-router --apply` 启用。会话开始时注入路由规则，一个回合里读文件和搜索合计满 4 次还没调用 `kevin-explore` 或探索子 Agent 就提醒，满 10 次再提醒一次。改过文件后，本回合不再提醒。脚本修改已有的 `~/.claude/settings.json` 前会先备份，只管理自己的 hook 条目。运行 `python3 scripts/links.py disable skill-router --apply` 关闭。
- **Codex。** 首次配置时，把 [`kevin/global-rules.md`](kevin/global-rules.md) 链接到 `~/.codex/AGENTS.md`。如果文件已有自己的指令，脚本会报冲突而不覆盖，这时保留这些指令，再把规则手动加进去。
- **独立工具。** [oil-skill-creator](https://github.com/oil-oil/oil-skill-creator) 和 [beautify-github-readme](https://github.com/oil-oil/beautify-github-readme) 都从各自的上游仓库安装到两个宿主。先克隆到 `~/Projects`，缺少时脚本会给出克隆命令。

## 用法与覆盖规则

给已有项目加功能时，可以这样告诉 Agent：

```text
用 kevin-plan 给 CSV 导出写个方案，先找能复用的代码，说清楚怎么验收。
我确认后，再用 kevin-delegate 把实现交给 Codex。
交付前用 kevin-code-review 审查改动，并给我看验证结果。
```

[`kevin/overrides.md`](kevin/overrides.md) 约定了多个 Skill 都适用时选哪个、任务交给谁、哪些操作要确认，以及长任务怎么记录进度。优先级从高到低是用户本次的明确要求、覆盖规则、项目约定、上游 Skill 的默认做法。

## 维护

从 v0.1.0 起，仓库用 Git 标签和 [GitHub Releases](https://github.com/171717Kevin/kevin-dev-skills/releases) 记录版本，更新说明见 Releases 页面。每个 Skill 的 `metadata.version` 单独计。

<details>
<summary>验证仓库与同步上游</summary>

来自上游的 Skill 在 `skills/oil-*` 下沿用原目录名，方便同步。`oil-research` 和 `oil-govern` 一并保留在仓库中，安装脚本不链接这两个 Skill。

在仓库目录运行验证：

```sh
python3 scripts/verify_repo.py
```

推送前可以运行 `python3 scripts/prepush_check.py`：它检查未推送的提交里有没有本机路径、作者邮箱是不是 noreply，再跑根目录的快速测试；加 `--full` 改跑完整自检。

同步上游时，新克隆的仓库先登记一次远程地址，再获取并合并：

```sh
git remote add upstream https://github.com/oil-oil/oil-dev-skills.git
git config merge.ours.driver true
git fetch upstream
git merge upstream/main
```

每次合并后，先预览正文里的旧 Skill 名，再写入能确定的替换，最后检查还有哪些引用没处理。

```sh
python3 scripts/rename_skill_refs.py
python3 scripts/rename_skill_refs.py --apply
python3 scripts/rename_skill_refs.py --check
```

`--check` 只检查，不写文件。退出码 `1` 表示还有可自动改的引用，`2` 表示只剩需人工确认的引用，`0` 表示检查通过。处理提示后再跑一次 `--check`，通过后运行仓库自检。

```sh
python3 scripts/verify_repo.py
```

[`.gitattributes`](.gitattributes) 给两份 README 指定了 `ours` 合并驱动。完成上述本地配置后，驱动处理内容合并时会保留 fork 的版本。安装清单、上游同步和链接停用与恢复方法见 [ROADMAP.md](ROADMAP.md)。

</details>

## 致谢与协议

基于 **oil-oil** 的 [oil-oil/oil-dev-skills](https://github.com/oil-oil/oil-dev-skills)。上游提供了开发流程、参考文档、脚本和测试。这个 fork 在 `kevin/skills/` 下加入了自写的 `kevin-product-build-workflow` 和 `kevin-prior-art-research`，并提供共用的覆盖规则。

[MIT 协议](LICENSE)
