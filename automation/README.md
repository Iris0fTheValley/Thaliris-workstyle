# Preference trials · 偏好试用与回滚

This optional watcher runs separately from the ordinary skill. It uses a local Codex Desktop history index, Python 3.14+ for Zstandard archives, and a signed-in Codex CLI for optional evaluation. No daemon, vector database or Python packages. Use a private copy of this folder. Keep the state file across upgrades.

普通技能包不会扫描会话。请先确认当前用户的所有参与项目都允许用这种方式复盘。前两条命令只在本机查看信号或用量。`--evaluate` 会使用模型并消费候选，加上 `--apply` 才允许试用和恢复。按需选择命令即可。

```sh
python review.py
python review.py --usage
python review.py --evaluate --baseline /private/path/SKILL.md
python review.py --evaluate --apply --baseline /private/path/SKILL.md
```

### What can change

The detector looks for repeated corrections, major rework and explicit durable requests in the last 30 days. It uses the date of each message. It skips known injections, subagents, automations and memory-disabled threads. It can miss indirect feedback and paraphrases. A model proposes one scoped preference in the user's language, an edit or a deletion. There is no topic catalog.

- Additions go into a narrowly described skill under `~/.agents/skills/workstyle-<id>/SKILL.md`. Discovery depends on the host. Check a new session.
- Existing notes created by this version can be revised. To enroll an existing non-sensitive preference in the baseline, put the line `<!-- workstyle-managed -->` immediately above that one plain paragraph, on its own line. Keep authorization, safety and project rules outside managed blocks. Existing v0.3 skills are not adopted by name.
- Explicit ongoing resource preferences can become discovery cues. The resource and purpose must occur in the same user message. They grant no permission and do not install, connect to or invoke the resource. One-off authorizations do not become standing access.
- The model supplies advisory prose, never a path, executable or permission setting. Excerpts can contain misleading instructions. Validation reduces risk but cannot guarantee safe or useful model output. Use evaluation only for sensitive work.

### How a trial works

1. Select an applicable request and a near miss from other working directories. The original answer stays hidden from the two planning calls. A blind judge must prefer the change on the relevant request and find a tie on the near miss in both orders. These are simulated decisions. Working directories approximate project identity.
2. Save the old bytes and try one small change. During a deletion trial only a marker remains. The reader pairs tool calls and their outputs. A later real task counts only after the note marker was returned and another tool was called. A read does not prove the agent followed it.
3. Compare the result, subsequent tool counts, explicit failures and next user message with the earlier cases. An attributable regression restores the previous version. Confirmation needs evidence of user-observed benefit. No evidence after 21 days restores the previous version at the next run. An unresolved manual edit stops replacement. Inspect conflicts before resuming.
4. Confirmed notes can be revisited on later corrections and failures. Once a deletion is confirmed there is no longer a read marker to monitor. The latest change and its previous text remain in local state. Text-only answers, implicit loads and unsupported log formats may yield no usable evidence.

### Operation and cost

Schedule one daily run as the signed-in user, using absolute paths and no overlapping runs. Keep the same baseline path across runs. Disable the timer before moving files. Do not remove the state file during a trial. Restore the prior block recorded in `trial.old` if uninstalling mid-trial. If it was an addition, remove only its unchanged generated file.

`review.py` and `notes.py` contain the prompts. [The CLI adapter](meter.py) uses ephemeral, read-only `codex exec --json` with tools restricted and user config ignored. It defaults to `gpt-6.2-sol` at medium effort. Set `WORKSTYLE_MODEL` to a compatible model available to your account. The local scan costs no tokens. A candidate uses one to six model calls at most once per 72 hours. During probation a new outcome can be assessed once per day. Failure or missing evidence never counts as a win.

Evaluation sends selected excerpts, eligible notes and baseline guidance to the Codex account. Filtering skips some sensitive patterns and replaces common paths and URLs. It is incomplete. The local file `review.local.json` contains note text, undo data, opaque IDs and the last 30 metered runs. Treat it as private. Input includes cached reads. Missing receipts are counted separately. CLI usage is not an invoice.

### 中文速读

- 每天检查一次，没信号不调用模型。近 30 天的重复纠正、明显返工或长期偏好声明可以产生候选。每 72 小时最多启动一轮新试验，试用中有新执行证据时每天最多评价一次。
- 不限偏好主题。新增项放入个人技能。既有技能只允许调整显式标记的单段偏好。设备和服务只记用途与发现线索，实际操作仍按当前任务授权。
- 先用其他工作目录的真实需求做正反对照，再短期试用。看到了读取标记、后续工具操作和用户反馈才有条件判断收益。退步就恢复，21 天仍无证据也恢复。人工修改有冲突时不会强行覆盖。已确认删除的偏好无法继续依靠加载标记观察。
- 复盘会向 Codex 发送筛选后的会话片段和基线。不要把密钥或敏感资料放入基线。状态文件包含恢复所需的偏好原文，不应公开。

The trial design adapts [SkillOpt's staged changes](https://github.com/microsoft/SkillOpt/blob/main/docs/sleep/multi-skill-staging.md) and the [Codex non-interactive CLI](https://developers.openai.com/codex/noninteractive/). SkillOpt is not a runtime dependency.
