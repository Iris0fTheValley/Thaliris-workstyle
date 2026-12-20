# 自动发现反复纠正 · Optional correction watcher

这是可选的独立脚本，普通技能包不会扫描会话。适用于使用 Codex Desktop、允许使用这些项目历史并愿意用 Codex 比较决策的单用户环境。只想看本机是否有信号，可以只跑第一条命令。请在私人目录使用副本，避免自动执行仓库后续更新。

This opt-in companion is separate from the skill ZIP. Use a private copy of the three Python files, a signed-in Codex CLI and Python 3.14+ for compressed logs. No database server, background daemon or Python packages. Use only where history from **all included projects** is approved for this purpose.

```sh
python review.py
python review.py --evaluate --baseline /path/to/nonsecret-guidance.md
python review.py --evaluate --apply --baseline /path/to/nonsecret-guidance.md
```

Choose one mode. The first command only counts turns and lists grouped opaque IDs locally. The second evaluates and consumes new signals without installing anything. The third also permits adding one of the four fixed skills defined in `CARDS`. A successful evaluation consumes its signal even when no change wins. Do not run the second mode first if you want the third mode to consider the same cases.

**Privacy and cost.** Evaluation sends the baseline and selected history excerpts through your Codex account. This can include code, names and business data. The script skips some credential patterns and strips common paths and URLs. Filtering is incomplete. Keep evaluation off where that is insufficient. The model defaults to `gpt-6.2-sol`. Set `WORKSTYLE_MODEL` to a compatible model on your account. Check CLI flags before scheduling. One trial uses one to six ephemeral read-only CLI calls. No actual project operations are replayed.

**How it decides.** The local reader checks the last 30 days of eligible desktop messages in the current user's Codex index, including compressed archives. It excludes known wrappers, agents and memory-disabled threads. Two related corrections in one project or an explicit full redo can start a trial. A previous assistant answer must exist. Indirect feedback, alternate languages, long requests and changed log formats can be missed.

A candidate comes from the fixed catalog. Other working directories supply a separate real case and a counterexample. Directory identity is a proxy for project identity. Independent runs plan both cases with and without the hint. A judge must prefer the candidate on the first case and tie on the control, in both orders. This compares plans, not real execution, user satisfaction or savings. The same model can share blind spots across runs. Historical messages and model output never become installed instructions.

**Schedule.** Use an existing local timer once a day as the signed-in user, with a trusted Python executable, absolute paths and overlapping runs disabled. No eligible group means no model call. Trials are limited to one per 72 hours for this copy. A failed call waits for the cooldown before retrying. A full scan can read large files. The small `review.local.json` beside the script records timestamps, opaque IDs and the last outcome, without excerpts. Keep it private. A new skill goes in `~/.agents/skills/workstyle-<key>/SKILL.md`. Existing directories are left alone. Check discovery in a fresh session. To undo, disable the timer and remove only the generated skill you reviewed.

**中文摘要**。每天用普通用户身份运行一次即可，禁止任务重叠。仅第一条命令完全本地运行。另两条会把选中的片段和基线交给当前 Codex 账号处理，可能产生费用。第二条也会记住已处理信号。每 72 小时最多一次复盘，先检查是否真的反复纠正或返工，再从其他工作目录挑一个真实任务和一个不应受影响的反例。两次交换顺序都胜出且反例持平，最后一种模式才允许新增预先写好的技能。没有充分证据就保持原状。不会改写现有偏好、项目或授权。脚本只比较决策方案，无法证明实际执行收益。
