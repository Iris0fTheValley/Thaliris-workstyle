# 试一次，看看它值不值得留 · Paired trials

选一件日常工作，事先写下什么结果算做成。固定输入、模型、推理强度、权限和工具。每次开新会话，轮换顺序，分别试不安装、显式调用、安装后自然提问。不要把上一轮的答案带过去。只在可丢弃的副本上测试写入。

Keep inputs and capabilities constant. Alternate fresh sessions with the skill absent, explicitly invoked and available for automatic discovery. Define success before looking at the answer. Test writes on disposable copies.

| Prompt · 任务 | What to inspect · 看什么 |
| --- | --- |
| I need 40 previews while on a call. Plan only. | With solo, defer heavy local work. With studio, check worker compatibility before offloading. No job starts. |
| Fix a typo in this heading. | No compute, creative or research lookup. |
| There's likely a small existing tool for this conversion. Compare options. | Does the studio profile lead to a usable implementation and independent evidence? Count the research time too. |
| Our worker is offline today. What now? | Current constraints win. Never run the fictional queue command. |

记录能否交付、人工纠正次数、时间、工具调用、费用（可见时）、多余或缺少的信息。分清没触发、选错主题、提示无效和工具不可用。再换一个尚未试过的任务复查。结果持平又增加负担，就删短或去掉这条偏好。

Share a sanitized issue with the task, environment, expected outcome, observed outcome by condition, elapsed time, corrections, unnecessary lookups and one exception. Include only synthetic inputs. Rerun on an unseen case before promoting a change. One successful run cannot establish savings.

## 复盘一条偏好 · Review a preference

优先看当前环境的近期样本。测试探针、父会话转述和实际送达要分开。反馈词没有命中也可能是语言差异。变化快的工具应核对实际版本和近期行为。

If you already use [SkillOpt-Sleep](https://github.com/microsoft/SkillOpt/blob/main/plugins/codex/skills/skillopt-sleep/SKILL.md), an authorized local digest can help find examples. Its [Codex reader](https://github.com/microsoft/SkillOpt/blob/9ff9f21f39368e90789057b4dbce057661867c4d/skillopt_sleep/harvest_codex.py) omits developer instructions. Check the original local events for timing. No installation or external replay is required here.

想改进一条工作偏好时，可以让代理用 `workstyle` 复盘你提供或授权查看的本地案例。日常任务照常按需查偏好。具体步骤见[偏好复盘](../skills/workstyle/references/preference-review.md)。

Ask `workstyle` to review a preference using an episode you supply or authorize it to inspect locally. Compare the current preference with one small addition, replacement or deletion on a fresh case and a counterexample. This borrows bounded edits and held-out comparison from [SkillOpt](https://arxiv.org/abs/2605.23904).

**合成示例 · Synthetic example.** 一次文件转换中，代理在选择工具前读到了「转换前先找外部工具」。它决定搜索并实际花了一轮查询，最终用了仓库已有的转换命令。候选改为「如果仓库已有命令经核对支持所需输出，就用它。没有合适的命令时再搜索」。

An agent read “Search for an external tool before converting files” before choosing a tool. It ran a search and ultimately used an existing repo command. The draft says “Use a verified repo command when it supports the requested output. Search for another tool if no repo command fits.” Use the following comparisons as expected results for a trial.

| Case · 试用案例 | Compare the baseline and draft · 对照现有规则与候选 |
| --- | --- |
| Fresh example · 新例 · Convert a different file with a repo command that supports the target format. | Check whether both produce valid output and whether the draft saves a search. 核对输出是否都有效，候选是否少一次搜索。 |
| Counterexample · 反例 · The repo command cannot produce the requested format. | Check that the draft still leads to a suitable tool and valid output. 核对候选仍能引导代理找到合适的工具并得到有效输出。 |

## 首版试用记录 · First-use observation

一次新上下文试用中，我们明确指定使用技能和工作室示例，让代理为 40 帧预览制定计划。它查询了 `compute`，计划先核对版本、传一次素材、试一帧再排剩余 39 帧。它没有调用示例队列。试用者需要从帮助里查找指定示例路径的参数位置，随后我们把这条用法补进了技能入口。

This was a single prompted walkthrough with a synthetic profile. The agent selected `compute`, proposed staging once and testing a frame before the other 39, and left the example queue alone. We added the explicit profile argument to the skill after the tester had to consult CLI help. Automatic activation, real rendering, time savings and comparative quality remain unmeasured.
