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

## 首版试用记录 · First-use observation

一次新上下文试用中，我们明确指定使用技能和工作室示例，让代理为 40 帧预览制定计划。它查询了 `compute`，计划先核对版本、传一次素材、试一帧再排剩余 39 帧。它没有调用示例队列。试用者需要从帮助里查找指定示例路径的参数位置，随后我们把这条用法补进了技能入口。

This was a single prompted walkthrough with a synthetic profile. The agent selected `compute`, proposed staging once and testing a frame before the other 39, and left the example queue alone. We added the explicit profile argument to the skill after the tester had to consult CLI help. Automatic activation, real rendering, time savings and comparative quality remain unmeasured.
