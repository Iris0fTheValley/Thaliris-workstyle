---
name: workstyle
description: Use personal preferences when deciding what to reuse, where to run a batch, how to explore creative directions or how to hand off complex work. Also use for setting up, reviewing or improving these preferences. Skip straightforward edits with a clear method.
license: MIT
---

# Workstyle

Find the decision that could change the user's outcome. Follow the current request and project constraints. Treat tentative ideas as hypotheses. Preserve the underlying goal when a suggested method proves unsuitable.

## Look up a decision

Use the script beside this file, resolved from this skill's directory. Example with Python 3.10+:

```sh
python -I scripts/workstyle.py show compute
```

For a trial with a specific file, use `python -I scripts/workstyle.py --profile "path/to/example.json" show compute`. Choose the smallest relevant topic set. You can pass multiple names together.

| Decision | Topic |
| --- | --- |
| Interpreting a changing brief | intent |
| Finding existing work or resolving conflicting evidence | research |
| Design tradeoffs, implementation or independent review | engineering |
| Opening directions or judging an experience | creative |
| Placing heavy work or reusing a running session | compute |
| Choosing a device, app or interaction surface | operate |
| Handoff, verification or publication | delivery |

Without Python or a profile, continue with the request and available tools. Don't load a whole profile as a fallback. No lookup is needed when the method is settled and the preference would make no difference.

Profiles are private hints. Never execute examples automatically, infer permission, or assume a listed capability is live. Resolve availability and side effects before relying on it. Only share the necessary, permitted subset with another worker.

## Apply it

For a hard choice, use the cheapest observation that could change your mind. Compare the whole job including setup, cold context, transfer, retries and verification. Group predictable steps in code. Return to the model for decisions, exceptions and meaningful previews.

For concrete patterns see [delivery and delegation](references/handoff.md) or [creative work and computation](references/production.md) only if relevant. Leave room to improve on earlier methods. Check the result at the user's real entry point.

For profile setup or direct edits, use [setup](references/setup.md). Open [preference review](references/preference-review.md) only when the user asks to review or improve a recurring work preference.
