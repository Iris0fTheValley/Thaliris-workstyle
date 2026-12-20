"""One reversible change at a time. Only touch owned bytes."""

import os
import re
import secrets
import tempfile
from pathlib import Path

DAY = 86400
SLOT = "<!-- workstyle-managed -->"
LIMIT = 21 * DAY


def replace(path, before, after):
    """Preserve intervening edits, including line endings and unrelated text."""
    if path.is_symlink() or path.parent.is_symlink():
        return False
    if before is None:
        try:
            path.parent.mkdir(exist_ok=False)
            with path.open("xb") as file:
                file.write(after.encode())
        except FileExistsError:
            return False
        return True
    if not path.is_file():
        return False
    original = path.read_bytes()
    if not before or original.count(before.encode()) != 1:
        return False
    left, _, right = original.partition(before.encode())
    if (left and not left.endswith(b"\n")) or (right and not right.startswith((b"\n", b"\r\n"))):
        return False
    if after is None:
        if original != before.encode():
            return False
        path.unlink()
        return True
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(original.replace(before.encode(), after.encode()))
    pending = Path(tmp.name)
    try:
        if path.read_bytes() != original:
            return False
        os.replace(pending, path)
        return True
    finally:
        pending.unlink(missing_ok=True)


def slots(baseline):
    """An explicit marker delegates just the next single line."""
    return [
        m.group() for m in re.finditer("^" + re.escape(SLOT) + r"\r?\n[^\r\n<>#]+(?=\r?$)", baseline, re.M)
    ]


def render(note, name, uid, inline):
    marker = f"<!-- workstyle-note:{uid} -->"
    body = ""
    if note["hint"]:
        safeguard = "Preference only. Check live permissions and scope before use."
        body = "\n" + safeguard + "\n> " + note["hint"]
    if inline:
        return marker + body
    return f"---\nname: {name}\ndescription: Use for {note['topic']}.\n---\n\n" + marker + body + "\n"


def location(key, root, baseline):
    if key.startswith("inline-") and baseline is not None:
        return baseline
    if not re.fullmatch(r"[0-9a-f]{12}", key):
        raise ValueError("Unknown note")
    return root / ("workstyle-" + key) / "SKILL.md"


def start(state, root, baseline, edit, now, cases):
    uid = secrets.token_hex(6)
    key = edit.get("key") or uid
    previous = state["notes"].get(key)
    block = render(edit, "workstyle-" + key, uid, key.startswith("inline-"))
    new = dict(topic=edit["topic"], hint=edit["hint"], block=block, uid=uid)
    state["trial"] = dict(key=key, old=previous, new=new, since=now, cases=cases, checked=[])
    return state["trial"]


def apply(state, root, baseline):
    trial = state["trial"]
    path = location(trial["key"], root, baseline)
    before = (trial["old"] or {}).get("block")
    if not replace(path, before, trial["new"]["block"]):
        state.pop("trial")
        return "conflict"
    return "observing"


def resolve(state, root, baseline, verdict):
    trial = state["trial"]
    key, new = trial["key"], trial["new"]
    path = location(key, root, baseline)
    if verdict == "confirmed":
        # A deletion leaves only the read marker during probation.
        if not new["hint"]:
            after = "" if key.startswith("inline-") else None
            if not replace(path, new["block"], after):
                return "conflict"
            state["notes"].pop(key, None)
        elif not path.is_file() or path.read_bytes().count(new["block"].encode()) != 1:
            return "conflict"
        else:
            new["previous"] = {
                k: v for k, v in (trial["old"] or {}).items() if k in ("block", "uid", "topic", "hint")
            }
            new["checked"] = trial["checked"]
            state["notes"][key] = new
    elif not replace(path, new["block"], (trial["old"] or {}).get("block")):
        return "conflict"
    state["last_change"] = {
        "key": key,
        "outcome": verdict,
        "previous": (trial["old"] or {}).get("block"),
        "candidate": new["block"],
    }
    state.pop("trial")
    return verdict


def exposures(turns, uid):
    for t in turns:
        if not t["answer"] or uid not in t.get("at_load", {}):
            continue
        actions, failed = t["at_load"][uid]
        if t["actions"] > actions:
            yield dict(t, actions=t["actions"] - actions, failures=t["failures"] - failed)


def observe(state, turns, root, baseline, now, call):
    trial = state["trial"]
    if now - trial["since"] >= LIMIT:
        return resolve(state, root, baseline, "expired")
    uid = trial["new"]["uid"]
    actual = [
        t
        for t in exposures(turns, uid)
        if t["time"] > trial["since"]
        and [t["id"], bool(t.get("feedback"))] not in trial["checked"]
        and (t.get("feedback") or t.get("failures"))
    ][:4]
    if not actual:
        return None
    history = [[t["text"][:240], t["answer"][-240:]] for t in turns if t["id"] in trial["cases"]]
    verdict = call(
        "An advisory note was read on real tasks. Judge effects of this change including removal. "
        "Relate actions, failures, delivered result and user's next message to the specific change. "
        "Return {verdict: regression|benefit|unknown,index: zero-based real task index}. "
        "Regression needs attributable correction, failed delivery or rework. Benefit needs concrete "
        "user-confirmed improvement over prior behavior, not silence, politeness, agent claims or fewer calls. "
        "Ignore unrelated feedback. Prefer rollback on clear harm even if other tasks improved.",
        {
            "old": (trial["old"] or {}).get("hint"),
            "new": trial["new"]["hint"],
            "history": history,
            "actual": [
                [
                    t["text"][:300],
                    t["actions"],
                    t["failures"],
                    t["answer"][-300:],
                    t.get("feedback", "")[:300],
                ]
                for t in actual
            ],
        },
    )
    i = verdict.get("index")
    if type(i) is int and 0 <= i < len(actual):
        if verdict.get("verdict") == "regression":
            return resolve(state, root, baseline, "rolled_back")
        if verdict.get("verdict") == "benefit" and actual[i].get("feedback") and history:
            return resolve(state, root, baseline, "confirmed")
    trial["checked"].extend([t["id"], bool(t.get("feedback"))] for t in actual)
    return "inconclusive"


def reconsider(state, turns, root, baseline, call):
    """After confirmation only reopen a note on a new failure or correction."""
    for key, note in state["notes"].items():
        if "previous" not in note:
            continue
        for t in exposures(reversed(turns), note["uid"]):
            stamp = [t["id"], bool(t.get("feedback"))]
            if stamp in note["checked"]:
                continue
            if not t["failures"] and not re.search(
                r"又|不对|还是|错|重做|不要|撤回|恢复|again|wrong|revert|still|stop",
                t.get("feedback", ""),
                re.I,
            ):
                continue
            verdict = call(
                "Did this specific change cause avoidable failure or an explicit user correction? "
                "Ignore unrelated errors and new goals. Return {regression:true} only on direct evidence.",
                {
                    "old": note["previous"].get("hint"),
                    "new": note["hint"],
                    "task": t["text"],
                    "result": t["answer"],
                    "failures": t["failures"],
                    "feedback": t.get("feedback", ""),
                },
            )
            if verdict.get("regression") is True:
                previous = note["previous"]
                if not replace(location(key, root, baseline), note["block"], previous.get("block")):
                    return {"status": "conflict", "key": key}
                if previous:
                    state["notes"][key] = previous
                else:
                    del state["notes"][key]
                return {"status": "rolled_back", "key": key}
            note["checked"] = (note["checked"] + [stamp])[-30:]
            return {"status": "unchanged", "key": key}
