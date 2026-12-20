# Thaliris Workstyle

Optional [correction watcher](automation/README.md) for Codex Desktop. Screen locally, then opt into cross-project decision trials and reversible trials on real tasks.

[中文](README.md) · [Offline profile editor](https://github.com/Iris0fTheValley/Thaliris-workstyle/releases/latest/download/profile.html) · [Skill only](https://github.com/Iris0fTheValley/Thaliris-workstyle/releases/latest/download/workstyle.zip) · MIT

Give an agent the preference that changes its next decision. Start with one recurring annoyance. A single laptop and a single model are enough.

Imagine a batch of previews during a video call. A solo creator may want a local batch that pauses during calls. A studio may have an approved worker with a different renderer version. Both users want a typo fixed without discussing hardware.

## Try it before installation

Download the [release source](https://github.com/Iris0fTheValley/Thaliris-workstyle/releases/latest) and run these commands from its root with Python 3.10+ (use python3 where appropriate). No external packages or model accounts are needed.

```sh
python -I skills/workstyle/scripts/workstyle.py --profile examples/solo.json show compute
python -I skills/workstyle/scripts/workstyle.py --profile examples/studio.json show compute
python -I skills/workstyle/scripts/workstyle.py --profile examples/studio.json show creative
```

Only the third command should surface audience feedback. Tool names in these examples are fictional. Try [checking a folder in one tool call](examples/batch/README.md) for a working example of keeping intermediate results out of the conversation.

## Use it

1. Copy the entire [workstyle skill directory](skills/workstyle/SKILL.md) to one of the locations below. Review existing files before replacing anything.
2. Open `profile.html` locally and switch to English. Export your own profile or [initialize one in the terminal](skills/workstyle/references/setup.md). Place it at `~/.config/thaliris-workstyle/profile.json`, creating parent folders as needed. Keep this file private and outside the repository.
3. Run `python -I skills/workstyle/scripts/workstyle.py check` from the repository root. In a fresh session, invoke the skill explicitly and then try a natural request without naming it.

| Host | Install and try |
| --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `~/.agents/skills/workstyle/` or project `.agents/skills/workstyle/`, invoke `$workstyle` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/workstyle/` or project `.claude/skills/workstyle/`, invoke `/workstyle` |
| Other agents | From the trusted skill directory, run `python -I scripts/workstyle.py show compute` or choose another topic |
| Chat only | Copy only the selected preview text you want to share |
| Optional Thaliris | [Map decisions to roles](docs/thaliris.md) |

Try asking:

> Use workstyle to help me improve a recurring task. Ask what frustrated me last time and when the opposite choice would make sense. Propose one editable preference and say which decision it changes. Leave files and conversation history alone.

The helper selects hints by topic. It cannot force invocation, schedule jobs, switch models, grant permission or guarantee savings. Selected text can reach your model provider. Keep secrets out. Remove the installed skill directory to uninstall and keep or delete your separate profile as desired.

Use [paired trials](docs/trials.md) to decide whether it helps. Contributions with a reproducible failure, a counterexample and a sanitized fixture are welcome. See [design notes](docs/design.md) and the optional [Thaliris core](https://github.com/Iris0fTheValley/Thaliris).

To revisit an existing rule, ask `workstyle` to [review one preference](docs/trials.md#复盘一条偏好--review-a-preference) using a local episode you authorize. Compare a small proposed edit on a fresh example and a counterexample.
