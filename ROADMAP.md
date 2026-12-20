# kevin-dev-skills 未来计划

给自己看的待办清单和操作手册，不是 Skill 的一部分（Agent 运行时不读这个文件）。

## 优先做

- [ ] **在真实任务里检查 explorer**：核对运行记录里的模型和 `kevin/agents/explorer.md` 是否一致（不信自报），步数够不够用。

## 之后再说

下次复查：2027-01-20，或 kevin-delegate 派活记录满 100 条（以先到者为准）。

上次复查：2026-12-20（47 条派活记录，46 条完成、1 条因 Codex 额度用尽失败）。结论：四项都不改。账本只在 iFX 的 R7 任务里用过一次，和实际进度对得上；那次和本仓库的 fix/review-findings 都返工了三轮才过，原因是问题本身边角多，不是派错模型（47 条全部跟随 Codex 默认模型）。Codex 中位数 4 分钟、最长 17 分钟，没觉得难受，不装插件。没有 3 条以上未合并的分支。

到了任一条件，`scripts/prepush_check.py`（也就是每次 `git push`）会多打印一行提醒，不拦推送。派活记录数的是 `~/.oil-delegate/runs/` 里的目录。复查时逐项看下面的「复查条件」，处理完把日期往后挪、条数往上调。

- [ ] **进度账本用一段时间后再调整**：规则在 `kevin/overrides.md` 第 6 节，借鉴自 superpowers 的 subagent-driven-development。用顺了再考虑要不要更细（例如按任务难度选模型）。
  - 复查条件：出现过一次账本和实际进度对不上（勾了但没做完、做完了没勾）；同一个任务派了两次以上才过；或者某类任务总是派给了不合适的模型。都没发生就不改。
- [ ] **OpenAI 官方的 Codex 插件**（[openai/codex-plugin-cc](https://github.com/openai/codex-plugin-cc)）：派给 Codex 后只能干等很难受时再装，只手动用 `/codex:review` 和 `/codex:adversarial-review`。注意它的 codex-rescue 子 Agent 会主动接活，可能和 kevin-delegate 抢。
  - 复查条件：派给 Codex 后干等、看不到进度，让你明显难受过。
- [ ] **oil-govern 的分支看板**：用大白话说明每条分支在哪、安不安全。需要时再装 oil-govern，或只借这一块。
  - 复查条件：本地同时有 3 条以上没合并的分支或 worktree，或者搞不清某条分支能不能删；或者某个项目发布后进入长期维护，想做一次体检（精简项目里的 AI 规范、拆慢测试、加防退化检查）。
- [ ] **以后再写开发类 skill**：放 `kevin/skills/`，不和原有的重名；在 `scripts/links.py` 清单里加两行，`tests/test_own_config.py` 会自动检查名字和链接。（2026-12-12 盘点过本机：只有 version-planner 是自写的，已并入；`write-a-prd` 不是自写的，已删除。）

## 暂不需要

- Codex 主 Agent 使用的探索子 Agent 模型有意固定在 `kevin/overrides.md` 第 5 节，不读 `config.toml`。模型过期时只改那一处。
- superpowers：已停用（见下面「停用与恢复」）。真正丢掉的只有进度账本，已用覆盖规则补上。
- `codex mcp-server`：OpenAI 已移除这个命令。
- oil-research：和 kevin-prior-art-research 重叠，覆盖规则第 1 节已写好遇到它时改用谁。
- 装 skill 不分项目阶段：链接一装，所有项目立刻都能用，所以只看它现在有没有用、会不会和已装的抢活，不用等某个项目开发完。

## 经验教训（2026-12-12 skill 不被调用的排查）

- **改名时正文里留着旧名，模型找不到对应的 skill 就会自己动手。** 每次同步上游后都跑 `scripts/rename_skill_refs.py` 清掉旧引用，再跑 `scripts/verify_repo.py` 检查有没有漏网的。
- **模型开头按描述挑 skill，干到一半不会主动回头看。** superpowers 靠 `SessionStart` 注入规则，我们用 `skill-router` hook 在会话开始时注入规则，摸底达到门槛时再提醒。
- **宿主说「除非用户要求，否则别开子 Agent」，就会压过 skill 里的要求。** 在全局规则里写明，kevin 系列要求开子 Agent 时就算用户已授权。
- **同一件事的门槛数字对不上，模型会挑省事的那条。** 摸底门槛写在全局规则里，其他 skill 引用它，hook 按同一口径计数。
- **`description` 决定 skill 能不能被选中，kevin-delegate 原来写「明确要求才用」，和长期规则里「默认交给 Codex」打架。** 改描述时对照长期规则，缩短时保留触发词，用测试守住。
- **具体值抄一遍就多一处会过期。** 规则里只写去哪里查模型名、推理强度和数量。
- **同类工具太多会抢活。** 清掉和 kevin 系列重叠的 skill 和插件，关不掉的内置命令就在全局规则里点名让路。
- **配置看不出实际跑了什么。** 怀疑跑错模型时，先查会话记录里的 `model` 字段再下结论。
- **独立复审能发现自己漏掉的问题。** L3 方案派发前先让独立 Agent 挑刺（L2 主 Agent 自检，用户要求时再挑刺；2026-12-20 随上游 `f27d042` 调整），改完再请独立 Agent 复审。
- **外部 Agent 说「通过」不算验收。** 主 Agent 要亲自跑约好的测试，看结果和退出码。
- **同一个问题返工两轮还不过，就停下来换设计。** 拿不准的地方只报告，别自动改。
- **不用让用户来回粘贴。** 需要 Codex 审查或返工时，主 Agent 直接用 kevin-delegate 调用。

## 已完成

- [x] fork 并设置 upstream；gh 默认仓库改为 171717Kevin/kevin-dev-skills（2026-12-11）
- [x] 对比调研报告：`docs/research/2026-12-11-改造前对比调研.md`（2026-12-11）
- [x] 首批 5 个 skill 改名 kevin-，加公共覆盖规则 `kevin/overrides.md`，重写 README（2026-12-12）
- [x] 把 product-build-workflow、prior-art-research 收进仓库并改名 kevin-，阶段 4–6 交给 kevin-plan（2026-12-12）
- [x] 最初用链接安装 7 个 skill 到 Claude 和 Codex，加 explorer 子 Agent，配置 kevin-delegate（2026-12-12）
- [x] 全局路由表和「先拿证据再说完成」：`kevin/global-rules.md`（2026-12-12）
- [x] 停用 claude.ai 上同步的旧版 product-build-workflow、prior-art-research（2026-12-12）
- [x] 删除 `~/.agents/skills` 里指向旧位置的两条失效链接（2026-12-12）
- [x] 链接安装原作者的 oil-skill-creator、beautify-github-readme（直接克隆，没 fork；更新用 `git -C ~/Projects/<仓库> pull`），路由表补两行（2026-12-12）
- [x] 清理自己的两个 skill：比赛规则改成通用写法，个人偏好拆到各 skill 的 `references/my-preferences.md`（已加进 .gitignore，只在本机；仓库里只提交 `my-preferences.example.md` 模板）（2026-12-12）
- [x] oil-research 的查证规则（信源分级、时效、置信度、链接和日期）摘进 kevin-prior-art-research；另借鉴 Spec Kit、superpowers、BMAD 等的做法，调研报告：`docs/research/2026-12-12-两个自写skill的同类参考.md`（2026-12-12）
- [x] kevin-delegate 续接 Codex 会话时保留模型和推理强度（2026-12-12）
- [x] 安装、停用、核对链接改用 `scripts/links.py`，ROADMAP 的表由它生成（2026-12-12）
- [x] 把 `kevin-refactor` 和 Claude Code 的 `skill-router` 加入安装清单，现有 8 个 kevin skill（2026-12-12）
- [x] 「用简体中文回复」「先查后做」并进 `kevin/global-rules.md`，Codex 和 Claude 共用；`~/.claude/CLAUDE.md` 只剩引用那一行（改前备份为同目录的 `CLAUDE.md.bak-20261212-135457`）（2026-12-12）
- [x] 自写的 version-planner 并进 kevin-product-build-workflow（`references/version-planning.md`）；原目录挪到备份目录（2026-12-12 已移到废纸篓），删掉了 `~/.agents/skills/version-planner` 这条指向它的链接（2026-12-12）
- [x] 本仓库装了 pre-push 钩子（`.git/hooks/pre-push` → `scripts/prepush_check.py`，只在本机）（2026-12-12）
- [x] 修好本机装了 opencode 时必然失败的 3 条 kevin-delegate 测试；新增自写 skill、路由表和链接清单的一致性检查（`tests/test_own_config.py`）；推送前检查改成脚本 `scripts/prepush_check.py`（2026-12-12）
- [x] 按角色约定模型和推理强度，具体设置和查询位置见 `kevin/overrides.md` 第 5 节（2026-12-12）
- [x] kevin-delegate 四个角色存进 `~/.oil-delegate/config.json`：implement、review、critique 用 codex，diagnose 两路用 codex 和 host（Claude 全新子 Agent）；逐个 dry-run 核对过去向。review、critique 和 implement 同为 codex 会有「独立性」警告，按第 5 节的分工有意保留（2026-12-20）

---

## 同步原作者的更新

让 Agent 执行，或自己运行：

```sh
cd ~/Projects/kevin-dev-skills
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

- 两份 README 合并时自动保留我的版本（`.gitattributes` + `git config merge.ours.driver true`；新克隆的仓库要重新运行一次这条 config）。
- 可能冲突的地方：6 个改名 skill 的 `SKILL.md` 第 2 行（`name`）、`description`、正文里的 skill 引用和标题下那一行「先读覆盖规则」；`tests/test_collection.py` 里的 `RENAMED_SKILLS`。冲突时保留我的改动，再合入作者的其他改动。
- 作者新增 skill 时，核对 `tests/test_collection.py` 和 `scripts/verify_repo.py` 的 `EXPECTED_SKILLS`。两份 README 都要提到上游目录名，装了的才列进 Skill 表。
- 我改过 `skills/oil-delegate/tests/test_delegate.py` 的 `run_cli`（模拟没装某个 CLI 时，同时从 PATH 去掉真实程序所在目录），合并时如果冲突，保留这段。原作者修了同一个问题时，改用他的版本。

## 推送前检查

这个 fork 是公开仓库，推送会把所有提交（包括旧版本）一起公开。推送前：

1. 运行 `python3 scripts/prepush_check.py --full`：检查未推送提交新增的行里有没有本机路径、用户名和 `.git/prepush-words` 里的敏感词（每行一个，只在本机），确认作者和提交者邮箱是 noreply，再跑完整自检。不加 `--full` 只跑几秒的快速测试。
2. 有不想公开的内容：趁还没推送，先整理本地提交历史再推（改写历史前先确认）。
3. 想每次推送自动检查：`ln -s ../../scripts/prepush_check.py .git/hooks/pre-push`（钩子跑快速模式；去掉就删这个链接）。

## 停用与恢复（不删仓库）

原则：**停用，不删除**。只删符号链接（相当于删快捷方式，仓库里的文件不受影响）或把文件挪到备份目录；`~/Projects` 里的仓库全部保留，继续同步作者更新，随时能恢复。**真要执行删链接或挪文件时，先确认。**

### superpowers（已由我手动停用）

- Claude Code 命令行里的那份：停用 `claude plugin disable superpowers@claude-plugins-official`；恢复 `claude plugin enable superpowers@claude-plugins-official`。
- 桌面 App 里「Anthropic Directory」的那份：在 App 的插件设置里开关。

### 和 kevin 系列抢活、已删除或关闭的项（2026-12-12）

本机文件，已永久删除（工具本身没装，不会被自动装回）：

| 原位置 | 为什么删 |
| --- | --- |
| `~/.claude/commands/zcf/`（feat、workflow、init-project、bmad-init、git-* 共 8 个命令） | feat、workflow 和 kevin-plan 抢「开发流程」；git-commit 和 App 自带的提交重叠 |
| `~/.claude/agents/zcf/`（planner、ui-ux-designer、init-architect、get-current-datetime） | planner 和 kevin-plan 抢「拆任务」，init-architect 和 kevin-explore 重叠 |
| `~/.claude/skills/write-a-prd`、`~/.agents/skills/write-a-prd`（链接） | 不是自写的；写需求由 kevin-product-build-workflow 负责 |
| `~/.codex/skills/codebase-design` | 和 kevin-refactor、kevin-plan 抢「改模块结构」 |
| `~/.codex/skills/vibehub` | 描述写着「任何编程任务都用」，每次都抢注意力 |

claude.ai 账号里已在 App 设置中关闭：engineering、product-management、cowork-plugin-management 插件，skill-creator。要恢复就在 App 的插件和 skill 设置里重新打开。

保留：`~/.claude/skills/ego-browser`（目前是失效链接，指向的 `~/.local/share/ego/ego-skills` 不存在，等 ego 重新装好会自动恢复）。

### 以后迁移到 Orca 时的停用清单

安装位置的唯一来源是 [`scripts/links.py`](scripts/links.py) 里的 `ENTRIES` 清单。**以后增删安装项，改清单，再用 `python3 scripts/links.py table` 重新生成下面这张表。**

常用命令（`install`、`disable` 不加 `--apply` 只预览；创建链接时保留已有文件，改 `~/.claude/CLAUDE.md` 或 `~/.claude/settings.json` 前会自动备份）：

```sh
python3 scripts/links.py status                          # 逐项核对，顺便提醒失效链接
python3 scripts/links.py disable kevin-delegate          # 预览停用第 1、2 项
python3 scripts/links.py disable kevin-delegate --apply  # 真的停用（只删链接）
python3 scripts/links.py install kevin-delegate --apply  # 恢复
python3 scripts/links.py install kevin-refactor skill-router --apply  # 安装重构 Skill 与 Claude 提醒
python3 scripts/links.py disable --host codex --apply    # 只停用 Codex 那一侧
```

#### 安装清单（24 项）

| # | 装在哪里 | 指向 | 方式 |
| --- | --- | --- | --- |
| 1 | `~/.claude/skills/kevin-delegate` | `~/Projects/kevin-dev-skills/skills/oil-delegate` | 符号链接 |
| 2 | `~/.codex/skills/kevin-delegate` | `~/Projects/kevin-dev-skills/skills/oil-delegate` | 符号链接 |
| 3 | `~/.claude/skills/kevin-explore` | `~/Projects/kevin-dev-skills/skills/oil-explore` | 符号链接 |
| 4 | `~/.codex/skills/kevin-explore` | `~/Projects/kevin-dev-skills/skills/oil-explore` | 符号链接 |
| 5 | `~/.claude/skills/kevin-plan` | `~/Projects/kevin-dev-skills/skills/oil-plan` | 符号链接 |
| 6 | `~/.codex/skills/kevin-plan` | `~/Projects/kevin-dev-skills/skills/oil-plan` | 符号链接 |
| 7 | `~/.claude/skills/kevin-bug-fix` | `~/Projects/kevin-dev-skills/skills/oil-bug-fix` | 符号链接 |
| 8 | `~/.codex/skills/kevin-bug-fix` | `~/Projects/kevin-dev-skills/skills/oil-bug-fix` | 符号链接 |
| 9 | `~/.claude/skills/kevin-code-review` | `~/Projects/kevin-dev-skills/skills/oil-code-review` | 符号链接 |
| 10 | `~/.codex/skills/kevin-code-review` | `~/Projects/kevin-dev-skills/skills/oil-code-review` | 符号链接 |
| 11 | `~/.claude/skills/kevin-refactor` | `~/Projects/kevin-dev-skills/skills/oil-refactor` | 符号链接 |
| 12 | `~/.codex/skills/kevin-refactor` | `~/Projects/kevin-dev-skills/skills/oil-refactor` | 符号链接 |
| 13 | `~/.claude/skills/kevin-product-build-workflow` | `~/Projects/kevin-dev-skills/kevin/skills/kevin-product-build-workflow` | 符号链接 |
| 14 | `~/.codex/skills/kevin-product-build-workflow` | `~/Projects/kevin-dev-skills/kevin/skills/kevin-product-build-workflow` | 符号链接 |
| 15 | `~/.claude/skills/kevin-prior-art-research` | `~/Projects/kevin-dev-skills/kevin/skills/kevin-prior-art-research` | 符号链接 |
| 16 | `~/.codex/skills/kevin-prior-art-research` | `~/Projects/kevin-dev-skills/kevin/skills/kevin-prior-art-research` | 符号链接 |
| 17 | `~/.claude/agents/explorer.md` | `~/Projects/kevin-dev-skills/kevin/agents/explorer.md` | 符号链接 |
| 18 | `~/.codex/AGENTS.md` | `~/Projects/kevin-dev-skills/kevin/global-rules.md` | 符号链接 |
| 19 | `~/.claude/CLAUDE.md` | `~/Projects/kevin-dev-skills/kevin/global-rules.md` | 引用（文件末尾一行） |
| 20 | `~/.claude/settings.json` | `~/Projects/kevin-dev-skills/kevin/hooks/skill_router.py` | 命令 hook |
| 21 | `~/.claude/skills/oil-skill-creator` | `~/Projects/oil-skill-creator` | 符号链接 |
| 22 | `~/.codex/skills/oil-skill-creator` | `~/Projects/oil-skill-creator` | 符号链接 |
| 23 | `~/.claude/skills/beautify-github-readme` | `~/Projects/beautify-github-readme/skills/beautify-github-readme` | 符号链接 |
| 24 | `~/.codex/skills/beautify-github-readme` | `~/Projects/beautify-github-readme/skills/beautify-github-readme` | 符号链接 |

- 名字和条目的对应：`kevin-*`、`oil-skill-creator`、`beautify-github-readme` 是 skill（各两项）；`explorer` 是第 17 项，`global-rules` 是第 18、19 项（Codex 的链接和 CLAUDE.md 的引用行），`skill-router` 是第 20 项（Claude Code 的提醒 hook）。
- 第 17、18 项以前的做法是把文件挪到 `*-disabled` 目录，现在统一改成删链接；它们本来就是链接，效果相同，恢复用 `install`。
- oil-skill-creator、beautify-github-readme 是原作者仓库直接克隆（没 fork），更新用 `git -C ~/Projects/<仓库> pull`；没克隆时 `install` 会给出克隆命令。

不需要停用的：

- `~/.oil-delegate/config.json`：kevin-delegate 的个人配置（启用 codex、claude，默认 codex，Codex 用 `~/.local/bin/codex`）。不用 kevin-delegate 时它不会被读，留着不影响任何东西。
- `~/.claude/skills/kevin-ui`、`kevin-tone`（及 `~/.codex/skills` 里的同名链接）：属于另外两个仓库，和 Orca 无关。

#### 未安装的项目（迁移时不用处理）

- codex-team-mode：`~/.codex/agents/` 目录不存在，没有安装任何角色文件，包括派发守卫 `default.toml`。以后如果装了，在上面的表里补上每个角色文件，停用方式一律是挪到 `~/.codex/agents-disabled/`：`mkdir -p ~/.codex/agents-disabled && mv ~/.codex/agents/default.toml ~/.codex/agents-disabled/`；恢复：`mv ~/.codex/agents-disabled/default.toml ~/.codex/agents/`。
- oil-research、oil-govern：只在仓库里，没装。

#### 备份

- 改造前的备份目录 `~/Projects/kevin-dev-skills-backup-2026-12-12/` 和交接文档 `kevin-dev-skills-HANDOFF.md` 已于 2026-12-12 移到废纸篓。
- product-build-workflow、prior-art-research 的旧版在 git 历史里（提交 `ce8d6f7` 按原样导入）；旧 `~/.claude/CLAUDE.md` 的内容已并进 `kevin/global-rules.md`；version-planner 的内容已并进 `kevin/skills/kevin-product-build-workflow/references/version-planning.md`，原件只在废纸篓里，清空后无法恢复。

#### 建议的停用顺序

1. **如果到时装了 codex-team-mode**：先只挪走 `default.toml`（单独关掉派发守卫，防止 Orca 派出去的 Codex Worker 再派自己的子 Agent）。现在没装，跳过。
2. **试用 Orca 一段时间**，其他都不动。Orca 的规则是：在自己工作区里的搜索和阅读仍交给自己的子 Agent，所以 explorer（第 17 项）可以继续用。
3. **继续用 kevin-delegate 派活**（第 1、2 项）。用户点名 Orca worker 或 `/orchestration` 时，使用 Orca 的 orchestration。
4. 其余 skill（第 3–16 项）和全局规则（第 18、19 项）管的是「怎么做事」，和用谁派活无关，一般不需要停用。
5. **正式迁移到 Orca 后**（换了设备、主要在 Orca 里开发时），派活以 Orca worker 为准：
   - 停用 kevin-delegate（第 1、2 项）：`python3 scripts/links.py disable kevin-delegate --apply`。
   - 改 `kevin/global-rules.md` 的「谁来写代码」和「何时开子 Agent」两节：实现、审查交给 Orca worker，删掉「默认用 kevin-delegate 交给 Codex」。
   - 改 `kevin/overrides.md` 第 4、5 节里派给 Codex 的部分，按 Orca 的 worker 规则重写；kevin-plan、kevin-bug-fix、kevin-code-review 正文里「已安装 kevin-delegate 时……」的分支会自动走「未安装」的退路。
   - skill-router hook（第 20 项）只在 Claude Code 里生效，Orca 里的 Claude 会话照样适用，可以留着；不想要时 `python3 scripts/links.py disable skill-router --apply`。
