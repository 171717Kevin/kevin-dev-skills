# 开发规则（kevin-dev-skills）

始终用简体中文回复。

## 用哪个 skill

和写代码、做产品相关的请求，按下表选 skill。用户点名某个 skill 时，以点名为准。

| 用户的请求 | 用 |
| --- | --- |
| 从零做新项目、网站、工具（「帮我做一个…」），复盘半成品项目，或把想法拆成版本（「拆版本」「MVP 怎么做」） | kevin-product-build-workflow |
| 要不要做、有没有同类、找开源参考 | kevin-prior-art-research |
| 已有项目里加功能、改功能、改一批问题（哪怕每项都小），写方案或审方案 | kevin-plan |
| 报错、崩溃、结果不对，而且原因不明 | kevin-bug-fix |
| 改完准备交付、提交、合并，或要求审查代码 | kevin-code-review |
| 摸清陌生仓库、跨模块查调用链 | kevin-explore |
| 把任务交给 Codex、Claude 等其他 Agent | kevin-delegate |
| 新建、评审、整改 Skill | oil-skill-creator |
| 美化或审查 GitHub README，做 README 头图、配图 | beautify-github-readme |

其他开发类 skill（superpowers、engineering 插件、skill-creator 等）和上表同时命中时，用上表的。

只有两种情况可以不走 skill：纯问答；或者只有一处改动、只动一个文件、几行以内、原因和改法都清楚。一次要改好几项（例如「W1–W8 都改」）、跨多个文件，或者是别的会话交接过来的一批任务，都不算小改动，先走 kevin-plan。kevin-plan 自己会按 L1 / L2 / L3 定轻重，小改动走 L1，不会小事大做。

## 谁来写代码

这是用户的长期规则，用户不必每次在消息里点名 kevin-delegate：

- 在 Claude Code 里当主 Agent 时，kevin-plan 定为 L2 或 L3 的实现，方案确认后默认用 kevin-delegate 交给 Codex（`--role implement`）。主 Agent 负责拆任务、写派发契约、审查结果、跑测试和收尾。
- L1 由主 Agent 自己改。
- 用户说「你自己做」，或者 Codex 不可用时，主 Agent 自己做，并说明原因。
- 在 Codex 里当主 Agent 时，实现由 Codex 自己做，这一节不适用。
- 派给谁、用什么模型的细节，见 `~/Projects/kevin-dev-skills/kevin/overrides.md` 第 5 节。

## 先拿证据，再说完成

说「完成了」「修好了」「测试通过」之前，先运行能证明它的命令（测试、构建、实际运行），在回复里给出真实结果。没运行或运行不了的，明确说没验证，不用推测代替。

## 先查后做

- 用任何库、框架或 API 前，先查官方文档的当前版本，不要凭记忆写；在计划里注明版本号。
- 优先从官方模板、starter 或 examples 起步，而不是从零写。
- 遇到报错：先读完整错误信息 → 查官方文档 → 查该库的 GitHub issues → 再动手改。同一个错误猜着改两次没好就停下来查资料。
