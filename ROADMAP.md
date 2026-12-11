# kevin-dev-skills 未来计划

给自己看的待办清单和操作手册，不是 Skill 的一部分（Agent 运行时不读这个文件）。

## 优先做

- [ ] **第一次真实派活时选角色**：kevin-delegate 的 review、critique、diagnose、implement 四个角色还没选过 Agent，第一次用到时会问一次。打算：implement、review、critique 交给 codex；diagnose 两路用 codex 和 host（Claude 自己开全新子 Agent）。
- [ ] **在真实任务里检查 explorer**：确认它真的跑在 Haiku 上（看运行记录，不信自报），步数够不够用。
- [ ] **Codex 的全局说明**：`~/.codex/AGENTS.md` 现在只有路由表和「先拿证据再说完成」。要不要把「用简体中文回复」「先查后做」也加进去（目前只在 `~/.claude/CLAUDE.md` 里）。

## 之后再说

- [ ] **进度账本用一段时间后再调整**：规则在 `kevin/overrides.md` 第 6 节，借鉴自 superpowers 的 subagent-driven-development。用顺了再考虑要不要更细（例如按任务难度选模型）。
- [ ] **OpenAI 官方的 Codex 插件**（[openai/codex-plugin-cc](https://github.com/openai/codex-plugin-cc)）：派给 Codex 后只能干等很难受时再装，只手动用 `/codex:review` 和 `/codex:adversarial-review`。注意它的 codex-rescue 子 Agent 会主动接活，可能和 kevin-delegate 抢。
- [ ] **oil-govern 的分支看板**：用大白话说明每条分支在哪、安不安全。需要时再装 oil-govern，或只借这一块。
- [ ] **oil-refactor**：真要做大重构时再装。
- [ ] **把以前自己写的其他开发 skill 收进这个仓库**（放 `kevin/skills/`，不和原有的重名）。

## 暂不需要

- superpowers：已停用（见下面「停用与恢复」）。真正丢掉的只有进度账本，已用覆盖规则补上。
- `codex mcp-server`：OpenAI 已移除这个命令。

## 已完成

- [x] fork 并设置 upstream；gh 默认仓库改为 171717Kevin/kevin-dev-skills（2026-12-11）
- [x] 对比调研报告：`docs/research/2026-12-11-改造前对比调研.md`（2026-12-11）
- [x] 5 个 skill 改名 kevin-，加公共覆盖规则 `kevin/overrides.md`，重写 README（2026-12-12）
- [x] 把 product-build-workflow、prior-art-research 收进仓库并改名 kevin-，阶段 4–6 交给 kevin-plan（2026-12-12）
- [x] 用链接安装 7 个 skill 到 Claude 和 Codex，加 explorer 子 Agent，配置 kevin-delegate（2026-12-12）
- [x] 全局路由表和「先拿证据再说完成」：`kevin/global-rules.md`（2026-12-12）
- [x] 停用 claude.ai 上同步的旧版 product-build-workflow、prior-art-research（2026-12-12）
- [x] 删除 `~/.agents/skills` 里指向旧位置的两条失效链接（2026-12-12）
- [x] 链接安装原作者的 oil-skill-creator、beautify-github-readme（直接克隆，没 fork；更新用 `git -C ~/Projects/<仓库> pull`），路由表补两行（2026-12-12）
- [x] 清理自己的两个 skill：比赛规则改成通用写法，个人偏好拆到各 skill 的 `references/my-preferences.md`（已加进 .gitignore，只在本机；仓库里只提交 `my-preferences.example.md` 模板）（2026-12-12）
- [x] oil-research 的查证规则（信源分级、时效、置信度、链接和日期）摘进 kevin-prior-art-research；另借鉴 Spec Kit、superpowers、BMAD 等的做法，调研报告：`docs/research/2026-12-12-两个自写skill的同类参考.md`（2026-12-12）
- [x] 覆盖规则第 5 节按角色写明模型和推理强度：派给 Codex 的跟随 Codex 默认（不传 `--model`、`--effort`，目前 gpt-6.2-sol、high）；Codex 当主 Agent 时摸底用 gpt-6-luna、medium；Claude 侧 explorer 仍用 Haiku（2026-12-12）

---

## 同步原作者的更新

让 Agent 执行，或自己运行：

```sh
cd ~/Projects/kevin-dev-skills
git fetch upstream
git merge upstream/main
python3 scripts/verify_repo.py
```

- 两份 README 合并时自动保留我的版本（`.gitattributes` + `git config merge.ours.driver true`；新克隆的仓库要重新运行一次这条 config）。
- 可能冲突的地方：5 个改名 skill 的 `SKILL.md` 第 2 行（`name`）和标题下那一行「先读覆盖规则」；`tests/test_collection.py` 里的 `RENAMED_SKILLS`。冲突时保留我的改动，再合入作者的其他改动。
- 作者新增 skill 时：`tests/test_collection.py` 会要求两份 README 提到新名字，在 README 表格里加一行即可。
- `verify_repo.py` 里有 3 条 kevin-delegate 测试在本机必然失败（测试假设没装 opencode），不是问题。

## 推送前检查

这个 fork 是公开仓库，推送会把所有提交（包括旧版本）一起公开。推送前：

1. 搜一遍个人信息和本机路径：`git log -p origin/main..HEAD | grep -n -E "$USER|/Users/|背景|实习"`，再用 `git log --format='%an <%ae>' origin/main..HEAD | sort -u` 确认作者邮箱是 noreply
2. 有不想公开的内容：趁还没推送，先整理本地提交历史再推（改写历史前先确认）。
3. 跑一次 `python3 scripts/verify_repo.py`。

## 停用与恢复（不删仓库）

原则：**停用，不删除**。只删符号链接（相当于删快捷方式，仓库里的文件不受影响）或把文件挪到备份目录；`~/Projects` 里的仓库全部保留，继续同步作者更新，随时能恢复。**真要执行删链接或挪文件时，先确认。**

### superpowers（已由我手动停用）

- Claude Code 命令行里的那份：停用 `claude plugin disable superpowers@claude-plugins-official`；恢复 `claude plugin enable superpowers@claude-plugins-official`。
- 桌面 App 里「Anthropic Directory」的那份：在 App 的插件设置里开关。

### 以后迁移到 Orca 时的停用清单

按 2026-12-12 第 4 步的实际安装结果填写。**以后每新装或移除一个链接、文件，都要同步更新这张表。**

#### 已安装的项目

| # | 装在哪里 | 指向 | 停用 | 恢复 |
| --- | --- | --- | --- | --- |
| 1 | `~/.claude/skills/kevin-delegate` | `~/Projects/kevin-dev-skills/skills/oil-delegate` | `rm ~/.claude/skills/kevin-delegate` | `ln -s ~/Projects/kevin-dev-skills/skills/oil-delegate ~/.claude/skills/kevin-delegate` |
| 2 | `~/.codex/skills/kevin-delegate` | `~/Projects/kevin-dev-skills/skills/oil-delegate` | `rm ~/.codex/skills/kevin-delegate` | `ln -s ~/Projects/kevin-dev-skills/skills/oil-delegate ~/.codex/skills/kevin-delegate` |
| 3 | `~/.claude/skills/kevin-explore` | `~/Projects/kevin-dev-skills/skills/oil-explore` | `rm ~/.claude/skills/kevin-explore` | `ln -s ~/Projects/kevin-dev-skills/skills/oil-explore ~/.claude/skills/kevin-explore` |
| 4 | `~/.codex/skills/kevin-explore` | `~/Projects/kevin-dev-skills/skills/oil-explore` | `rm ~/.codex/skills/kevin-explore` | `ln -s ~/Projects/kevin-dev-skills/skills/oil-explore ~/.codex/skills/kevin-explore` |
| 5 | `~/.claude/skills/kevin-plan` | `~/Projects/kevin-dev-skills/skills/oil-plan` | `rm ~/.claude/skills/kevin-plan` | `ln -s ~/Projects/kevin-dev-skills/skills/oil-plan ~/.claude/skills/kevin-plan` |
| 6 | `~/.codex/skills/kevin-plan` | `~/Projects/kevin-dev-skills/skills/oil-plan` | `rm ~/.codex/skills/kevin-plan` | `ln -s ~/Projects/kevin-dev-skills/skills/oil-plan ~/.codex/skills/kevin-plan` |
| 7 | `~/.claude/skills/kevin-bug-fix` | `~/Projects/kevin-dev-skills/skills/oil-bug-fix` | `rm ~/.claude/skills/kevin-bug-fix` | `ln -s ~/Projects/kevin-dev-skills/skills/oil-bug-fix ~/.claude/skills/kevin-bug-fix` |
| 8 | `~/.codex/skills/kevin-bug-fix` | `~/Projects/kevin-dev-skills/skills/oil-bug-fix` | `rm ~/.codex/skills/kevin-bug-fix` | `ln -s ~/Projects/kevin-dev-skills/skills/oil-bug-fix ~/.codex/skills/kevin-bug-fix` |
| 9 | `~/.claude/skills/kevin-code-review` | `~/Projects/kevin-dev-skills/skills/oil-code-review` | `rm ~/.claude/skills/kevin-code-review` | `ln -s ~/Projects/kevin-dev-skills/skills/oil-code-review ~/.claude/skills/kevin-code-review` |
| 10 | `~/.codex/skills/kevin-code-review` | `~/Projects/kevin-dev-skills/skills/oil-code-review` | `rm ~/.codex/skills/kevin-code-review` | `ln -s ~/Projects/kevin-dev-skills/skills/oil-code-review ~/.codex/skills/kevin-code-review` |
| 11 | `~/.claude/skills/kevin-product-build-workflow` | `~/Projects/kevin-dev-skills/kevin/skills/kevin-product-build-workflow` | `rm ~/.claude/skills/kevin-product-build-workflow` | `ln -s ~/Projects/kevin-dev-skills/kevin/skills/kevin-product-build-workflow ~/.claude/skills/kevin-product-build-workflow` |
| 12 | `~/.codex/skills/kevin-product-build-workflow` | 同上 | `rm ~/.codex/skills/kevin-product-build-workflow` | `ln -s ~/Projects/kevin-dev-skills/kevin/skills/kevin-product-build-workflow ~/.codex/skills/kevin-product-build-workflow` |
| 13 | `~/.claude/skills/kevin-prior-art-research` | `~/Projects/kevin-dev-skills/kevin/skills/kevin-prior-art-research` | `rm ~/.claude/skills/kevin-prior-art-research` | `ln -s ~/Projects/kevin-dev-skills/kevin/skills/kevin-prior-art-research ~/.claude/skills/kevin-prior-art-research` |
| 14 | `~/.codex/skills/kevin-prior-art-research` | 同上 | `rm ~/.codex/skills/kevin-prior-art-research` | `ln -s ~/Projects/kevin-dev-skills/kevin/skills/kevin-prior-art-research ~/.codex/skills/kevin-prior-art-research` |
| 15 | `~/.claude/agents/explorer.md`（角色文件，链接） | `~/Projects/kevin-dev-skills/kevin/agents/explorer.md` | 挪走：`mkdir -p ~/.claude/agents-disabled && mv ~/.claude/agents/explorer.md ~/.claude/agents-disabled/` | `mv ~/.claude/agents-disabled/explorer.md ~/.claude/agents/` |
| 16 | `~/.codex/AGENTS.md`（链接） | `~/Projects/kevin-dev-skills/kevin/global-rules.md` | 挪走：`mkdir -p ~/.codex/disabled && mv ~/.codex/AGENTS.md ~/.codex/disabled/` | `mv ~/.codex/disabled/AGENTS.md ~/.codex/` |
| 17 | `~/.claude/CLAUDE.md` 最后一行 `@~/Projects/kevin-dev-skills/kevin/global-rules.md`（不是链接，是引用） | `~/Projects/kevin-dev-skills/kevin/global-rules.md` | 删掉这一行（改前备份 CLAUDE.md） | 在文件末尾加回这一行：`printf '\n@~/Projects/kevin-dev-skills/kevin/global-rules.md\n' >> ~/.claude/CLAUDE.md` |
| 18 | `~/.claude/skills/oil-skill-creator` | `~/Projects/oil-skill-creator`（原作者仓库直接克隆，没 fork） | `rm ~/.claude/skills/oil-skill-creator` | `ln -s ~/Projects/oil-skill-creator ~/.claude/skills/oil-skill-creator` |
| 19 | `~/.codex/skills/oil-skill-creator` | 同上 | `rm ~/.codex/skills/oil-skill-creator` | `ln -s ~/Projects/oil-skill-creator ~/.codex/skills/oil-skill-creator` |
| 20 | `~/.claude/skills/beautify-github-readme` | `~/Projects/beautify-github-readme/skills/beautify-github-readme`（原作者仓库直接克隆，没 fork） | `rm ~/.claude/skills/beautify-github-readme` | `ln -s ~/Projects/beautify-github-readme/skills/beautify-github-readme ~/.claude/skills/beautify-github-readme` |
| 21 | `~/.codex/skills/beautify-github-readme` | 同上 | `rm ~/.codex/skills/beautify-github-readme` | `ln -s ~/Projects/beautify-github-readme/skills/beautify-github-readme ~/.codex/skills/beautify-github-readme` |

不需要停用的：

- `~/.oil-delegate/config.json`：kevin-delegate 的个人配置（启用 codex、claude，默认 codex，Codex 用 `~/.local/bin/codex`）。不用 kevin-delegate 时它不会被读，留着不影响任何东西。
- `~/.claude/skills/kevin-ui`、`kevin-tone`（及 `~/.codex/skills` 里的同名链接）：属于另外两个仓库，和 Orca 无关。

#### 未安装的项目（迁移时不用处理）

- codex-team-mode：`~/.codex/agents/` 目录不存在，没有安装任何角色文件，包括派发守卫 `default.toml`。以后如果装了，在上面的表里补上每个角色文件，停用方式一律是挪到 `~/.codex/agents-disabled/`：`mkdir -p ~/.codex/agents-disabled && mv ~/.codex/agents/default.toml ~/.codex/agents-disabled/`；恢复：`mv ~/.codex/agents-disabled/default.toml ~/.codex/agents/`。
- oil-research、oil-refactor、oil-govern：只在仓库里，没装。

#### 备份

- 改造前的 product-build-workflow、prior-art-research 旧文件夹，以及改动前的 `~/.claude/CLAUDE.md`，原样备份在 `~/Projects/kevin-dev-skills-backup-2026-12-12/`。

#### 建议的停用顺序

1. **如果到时装了 codex-team-mode**：先只挪走 `default.toml`（单独关掉派发守卫，防止 Orca 派出去的 Codex Worker 再派自己的子 Agent）。现在没装，跳过。
2. **试用 Orca 一段时间**，其他都不动。Orca 的规则是：在自己工作区里的搜索和阅读仍交给自己的子 Agent，所以 explorer（第 15 项）可以继续用。
3. **再决定是否停用 kevin-delegate**（第 1、2 项）：Orca 的 orchestration 能取代它的跨工具派活。停用前，先把 `kevin/overrides.md` 第 4、5 节里「派给谁」改成 Orca 的做法，否则 kevin-plan、kevin-bug-fix、kevin-code-review 还会去找 kevin-delegate（找不到时它们会改用宿主自己的子 Agent，不会坏）。
4. 其余 skill（第 3–14 项）和全局规则（第 16、17 项）管的是「怎么做事」，和用谁派活无关，一般不需要停用。
