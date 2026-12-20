# kevin-dev-skills 覆盖规则（优先级最高）

本文件是 kevin-dev-skills 自己的规则，所有从上游改名来的 Skill 共用这一份（各 Skill 的 `references/kevin-overrides.md` 都是指向这里的链接）。作者原文件里和这里冲突的说法，一律以这里为准。

优先级：用户本次的明确要求 > 本文件 > 仓库 `AGENTS.md` 等项目约定 > 各 Skill 原文的默认做法。

## 1. 名字对照

| 原文里的名字 | 指的是 | 安装状态 |
| --- | --- | --- |
| `oil-delegate` | kevin-delegate | 已安装 |
| `oil-explore` | kevin-explore | 已安装 |
| `oil-plan` | kevin-plan | 已安装 |
| `oil-bug-fix` | kevin-bug-fix | 已安装 |
| `oil-code-review` | kevin-code-review | 已安装 |
| `oil-research` | kevin-prior-art-research | 已安装，用模式 B（技术参考） |
| `oil-refactor` | kevin-refactor | 已安装 |
| `oil-govern` | —— | 未安装 |

**脚本和配置里的名字不改，照原文用：**

- 偏好命令的分节名仍是 `oil-explore`、`oil-plan`、`oil-research`（例如 `PREFS get oil-plan --host claude-code`），脚本只认这些名字。偏好文件仍在 `~/.oil-dev/preferences.md`。
- kevin-delegate 的配置仍在 `~/.oil-delegate/`，每次派活的记录在 `~/.oil-delegate/runs/`。
- 项目 `AGENTS.md` 里的开发约定小节，标题仍含 `oil-dev`，脚本靠它识别。

**原文建议转去未安装的 Skill 时：**

- 转 `oil-govern`（清理 worktree、分支、缓存、写自动检查）：只读列出清单给用户，每一项等用户决定，不自己删。

## 2. 和其他 Skill 同时命中时

- 同时命中 superpowers（如 systematic-debugging、writing-plans、subagent-driven-development、requesting-code-review、brainstorming）或 engineering 插件（如 code-review、debug）时，用对应的 kevin-xxx，不再走那边的流程。
- **kevin-product-build-workflow 和 kevin-plan 的分界**：从零开始的新项目或大改版，先走 kevin-product-build-workflow 的阶段 1–3（问题、需求、界面设计）；从阶段 4（技术方案）起交给 kevin-plan，开工前先读项目 `docs/` 里已确认的 BRIEF.md、SPEC.md、DESIGN.md，不重新定义需求。已有项目里加功能、改问题，直接用 kevin-plan。

## 3. 用户的工作规矩

- 用大白话讲，术语第一次出现时顺便解释。
- **一步一步做，每做完一步告诉用户结果。**不一口气跑完整个计划再汇报。
- 删除、改名、合并、推送之前，先问用户。提交前列出改了哪些文件。
- L2、L3 方案一律等用户点头再动手。原文里「无未决疑问且团队约定低摩擦推进时，说明默认方案后直接执行」这一条不适用。

## 4. 派活安全（kevin-delegate）

- kevin-delegate 默认用最高权限派活（外部 Agent 能改文件、跑命令）。**派可写任务前**，先确认工作区的改动已经提交，或者改在独立 worktree 里做；有没提交的改动时先问用户。
- 分析、调研、审查、方案挑刺、会诊，一律只读：用读类角色（`review`、`critique`、`diagnose`），或明确传 `--mode read`。
- 第一次配置时：启用 `codex`；本机的 Codex 用 `~/.local/bin/codex`（ChatGPT App 里自带的是测试版），运行 `DELEGATE config --set-bin codex=$HOME/.local/bin/codex`。
- 外部 Agent 自己说「全部通过」不算数：回来后按原文检查越界改动，亲自跑一次契约里的快测。

## 5. 派给谁（Claude Code 当主 Agent 时）

| 任务 | 派给谁 | 模型与推理强度 | 权限 |
| --- | --- | --- | --- |
| 小查找（没到全局规则的摸底门槛） | 主 Agent 自己 | —— | —— |
| 大范围摸底 | Claude 子 Agent `explorer`（已安装时），按 kevin-explore 的规则，每路 8–12 步 | Haiku（写在 explorer 的角色文件里） | 只读 |
| 方案确定后的实现 | Codex：`--role implement` | 跟随 Codex 默认 | 可写，只限契约里允许的文件 |
| kevin-refactor 的重构小包（分包方案经用户确认后） | 大包派 Codex：`--role implement`，一个小包派一次；小包主 Agent 自己做（门槛见表下） | 跟随 Codex 默认 | 可写，只限该小包涉及的文件 |
| 代码审查 | Codex：`--role review` | 跟随 Codex 默认 | 只读 |
| 方案挑刺 | `--role critique`（Codex，或返回 `USE_HOST` 时用 Claude 全新子 Agent） | Codex 时跟随默认 | 只读 |
| 卡住的问题 | `--role diagnose` 两路：一路 Codex，一路 Claude 全新子 Agent | Codex 那路跟随默认 | 只读 |
| 产品取舍、最终验收、提交与合并 | 主 Agent，并问用户 | —— | —— |

**派给 Codex 时不传 `--model`、`--effort`**：跟随 `~/.codex/config.toml` 里 `model` 和 `model_reasoning_effort` 两行的默认值（不在这里抄具体值，免得过期），要换模型只改那一处。kevin-delegate 的配置里也不存默认模型。Claude 子 Agent 只能用 Claude 模型，表里没写的沿用宿主默认。

**重构小包的门槛**：只动一两个文件、几十行以内的 A 类纯搬移，主 Agent 自己做；跨多个文件的搬移，以及所有 B 类等价重构，派给 Codex。派发契约里写明本包类别（A/B），并写明「不得混入行为变更，发现旧缺陷只记录不修」。Codex 交回后，主 Agent 亲自跑 `refactor_check.py` 和快测验收，再进入 kevin-code-review。

在 Codex 里当主 Agent 时，没有 `explorer`，摸底用 Codex 自己的子 Agent。能指定模型时用 gpt-6-luna、medium。这是为探索角色刻意固定的策略，独立于 Codex 默认模型，因此不读 `config.toml`。要调整就改本节。不能指定模型时由主 Agent 自己查。需要 Claude 帮忙时用 `--runner claude`。

派活原则：

1. **能少派就少派**：一个明确的问题派 1 个；只有几路能各自独立干活、互不等待时才多派，一次最多 4 路。
2. **审查、挑刺、会诊都用全新上下文**：不把主 Agent 的思路和猜测带过去。
3. **给线索，不给结论**：「可能是这个文件」只当线索，让子 Agent 自己判断。
4. **子 Agent 不再派自己的子 Agent**，派活时写进提示。
5. **一个文件只有一个写入者**：几个可写任务同时做时，允许修改的文件互不重叠。
6. **检查没通过是要汇报的结果**：子 Agent 跑测试失败，照实汇报就算完成，由主 Agent 决定下一步。
7. **不轮询、不盲目重试**：派出去就等结果；没回应不等于已经停了，先确认再处理；派发失败按报错处理，不换个说法重派。
8. **汇总时用子 Agent 给的证据**：只有证据有缺口或互相矛盾时，才自己重跑检查。

## 6. 进度账本

做 L3 任务，或者开了子 Agent 模式（主 Agent 只做决定、活全派出去）时，在项目的 `docs/PROGRESS.md` 里记账：

- 每派出一个任务、每验收完一个任务，加一行：任务、分支或 worktree、派活的会话编号（kevin-delegate 返回的 `session_id`）、状态（已派 / 已验收 / 返工中）、一句话结果。
- 对话被压缩或换了新对话后，先读这个文件和 `git log`，再接着做，不凭记忆，也不重复派已经验收过的任务。
- 走 kevin-product-build-workflow 的新项目已经有 `docs/PLAN.md` 勾选清单时，直接在它里面记，不另建文件。
- 任务全部合并后，把这个文件和 L3 规格一起归档或删除（按 kevin-plan 收尾清单第 7 条）。
