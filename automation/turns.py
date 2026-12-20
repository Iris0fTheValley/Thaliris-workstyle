"""Read short excerpts from recent interactive Codex turns on this machine."""

from contextlib import closing
from datetime import datetime
import hashlib
import json
import ntpath
from pathlib import Path
import posixpath
import re
import sqlite3
import time

try:
    from compression import zstd
except ImportError:  # compression.zstd is available in Python 3.14 and later.
    zstd = None


_WINDOW = 30 * 24 * 60 * 60
_EXCERPT = 700
_COLUMNS = {"id", "cwd", "rollout_path", "updated_at", "memory_mode", "source"}
_INTERACTIVE = (None, "composer", "edit_user_message", "resume_interrupted_task",
                "send_user_message_async_question")
_ROLLOUT_ERRORS = (OSError, ValueError, RuntimeError, EOFError)
if zstd is not None:
    _ROLLOUT_ERRORS += (zstd.ZstdError,)
_HEADER = re.compile(
    rb'"type"\s*:\s*"(?:session_meta|task_started|task_complete|turn_aborted|'
    rb'user_message|(?:function|custom_tool)_call(?:_output)?)"|"role"\s*:\s*"(?:assistant|user)"'
)
_FINAL = re.compile(rb'"phase"\s*:\s*"final_answer"')
_MARKER = re.compile(r"<!-- workstyle-note:([a-f0-9]{12}) -->[ \t]*")
_EXIT = re.compile(r"^(?:Exit code:|Process exited with code)\s*(-?\d+)\b", re.M)
_CALLS = ("function_call", "custom_tool_call")
_OUTPUTS = tuple(kind + "_output" for kind in _CALLS)
_OUTPUT_TAGS = (b"workstyle-note:", b"Script failed", b"Exit code:", b"Process exited with code",
                b"exit_code", b"isError", b'"failed"', b'"error"')
_INJECTED = re.compile(
    r"^(?:# AGENTS\.md instructions\b|Message Type:\s|"
    r"<(?:environment_context|permissions(?:_instructions)?|turn_aborted|user_action|"
    r"send_user_message_question_reply|system(?:-reminder)?|developer|instructions|"
    r"subagent_notification|heartbeat|automation(?:_heartbeat)?|conversation(?:_transcript)?|"
    r"transcript|tool_result)(?:\s|>)|\[im_(?:start|end)\]|\[INST\])", re.I
)
_ROLE_LINE = re.compile(
    r"^\s*(?:>\s*)?(?:#{1,6}\s*)?(?:\*{1,2})?"
    r"(user|human|assistant|system|developer)(?:\*{1,2})?(?::|\s*$)",
    re.I | re.M,
)


def _hash(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _windows_path(value):
    value = ntpath.normcase(ntpath.normpath(value))
    if value.startswith("\\\\?\\unc\\"):
        return "\\\\" + value[8:]
    if value.startswith("\\\\?\\"):
        return value[4:]
    return value


def _project(cwd):
    if ntpath.splitdrive(cwd)[0] or "\\" in cwd:
        cwd = _windows_path(cwd)
    else:
        cwd = posixpath.normpath(cwd)
    return _hash(cwd)


def _thread_rows(home, cutoff):
    versions = [path for path in home.glob("state_*.sqlite")
                if path.stem[6:].isdigit()]
    for path in sorted(versions, key=lambda item: int(item.stem[6:]), reverse=True):
        try:
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
                columns = {column[1] for column in db.execute("PRAGMA table_info(threads)")}
                if not _COLUMNS <= columns:
                    continue
                filters = ["source = 'vscode'", "memory_mode = 'enabled'", "updated_at >= ?"]
                if "thread_source" in columns:
                    filters.append("(thread_source IS NULL OR thread_source = 'user')")
                for column in ("agent_path", "agent_role", "agent_nickname", "attached_thread_parent_id"):
                    if column in columns:
                        filters.append(f"COALESCE({column}, '') IN ('', '/root')")
                if "originator" in columns:
                    filters.append("COALESCE(originator, '') IN ('', 'Codex Desktop', 'codex_vscode')")
                return db.execute(
                    "SELECT id, cwd, rollout_path FROM threads WHERE " + " AND ".join(filters),
                    (cutoff,),
                ).fetchall()
        except (OSError, sqlite3.Error):
            continue
    return []


def _rollout(home, value):
    path = Path(value)
    if not path.is_absolute():
        path = home / path
    paths = [path]
    if zstd is not None and path.suffix == ".jsonl":
        paths.append(path.with_suffix(".jsonl.zst"))
    for candidate in paths:
        candidate = candidate.resolve()
        resolved = Path(_windows_path(str(candidate))) if candidate.drive else candidate
        if (any(resolved.is_relative_to(home / name) for name in ("sessions", "archived_sessions"))
                and candidate.name.endswith((".jsonl", ".jsonl.zst"))
                and (candidate.suffix != ".zst" or zstd is not None)
                and candidate.is_file()):
            return candidate
    return None


def _events(path):
    stream = zstd.open(path, "rb") if path.suffix == ".zst" else path.open("rb", buffering=1024 * 1024)
    with stream:
        for line in stream:
            # Skip large images and ordinary successful outputs before decoding.
            match = _HEADER.search(line[:384])
            if not match or (b"assistant" in match[0] and not _FINAL.search(line)):
                continue
            if b"_call_output" in match[0] and not any(tag in line for tag in _OUTPUT_TAGS):
                continue
            try:
                event = json.loads(line)
            except (ValueError, RecursionError):
                continue
            if isinstance(event, dict) and isinstance(event.get("payload"), dict):
                yield event


def _outcome(payload):
    """Inspect the tool envelope and any serialized shell result, never the prompt."""
    if payload.get("status") in ("failed", "error") or payload.get("isError") is True:
        return 1, []
    if payload.get("status") not in (None, "completed", "success"):
        return 0, []
    output = payload.get("output")
    parts = output if isinstance(output, list) else [output]
    loaded = []
    for part in parts:
        value = part.get("text") if isinstance(part, dict) else part
        if not isinstance(value, str):
            continue
        if value.startswith("Script failed"):
            return 1, []
        if value.startswith("Script running with cell ID"):
            return 0, []
        if value.startswith("{") and ("exit_code" in value or "isError" in value):
            try:
                shell = json.loads(value)
            except (ValueError, RecursionError):
                continue
            if shell.get("isError") is True:
                return 1, []
            if type(shell.get("exit_code")) is not int:
                continue
            if shell["exit_code"]:
                return 1, []
            value = shell.get("output")
            if not isinstance(value, str):
                continue
        elif (code := _EXIT.search(value[:200])) and int(code[1]):
            return 1, []
        if "workstyle-note:" in value:
            fenced = False
            for line in value.splitlines():
                if line.lstrip().startswith(("```", "~~~")):
                    fenced = not fenced
                elif not fenced and (match := _MARKER.fullmatch(line)):
                    loaded.append(match[1])
    return 0, loaded


def _timestamp(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return int(value / 1000 if value >= 10**12 else value)
    if isinstance(value, str):
        try:
            return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())
        except (OverflowError, ValueError, OSError):
            pass
    return None


def _message(payload, metadata, role):
    content = payload.get("content", [])
    if not isinstance(content, list):
        return ""
    kinds = metadata.get("content_item_kinds")
    entries = metadata.get("content_item_metadata")
    pieces = []
    for index, piece in enumerate(content):
        if not isinstance(piece, dict) or piece.get("type") != role:
            continue
        if role == "input_text":
            if isinstance(kinds, list) and (index >= len(kinds) or kinds[index] != "user.text"):
                continue
            if isinstance(entries, list) and index < len(entries) and isinstance(entries[index], dict):
                provenance = entries[index].get("provenance") or {}
                if not isinstance(provenance, dict) or provenance.get("type") not in (None, "user"):
                    continue
        value = piece.get("text")
        if isinstance(value, str) and value.strip():
            pieces.append(value.strip())
    return "\n".join(pieces)


def _prompt(value):
    if not isinstance(value, str):
        return ""
    value = value.strip()
    if _INJECTED.match(value):
        return ""
    if len(set(role.lower() for role in _ROLE_LINE.findall(value))) > 1:
        return ""
    return value


def _thread_turns(path, thread, project, cutoff):
    hashed_thread = _hash(thread)
    active_id = None
    interactive = True
    ignore_final = False
    last_final = ""
    pending = None
    pending_turn = pending_source = None
    calls = {}
    results = []
    for event in _events(path):
        payload = event["payload"]
        envelope, kind = event.get("type"), payload.get("type")
        if envelope == "session_meta":
            if (payload.get("source", "vscode") != "vscode"
                    or payload.get("thread_source") not in (None, "user")
                    or payload.get("id", thread) != thread):
                return []
            continue
        if envelope == "event_msg" and kind == "task_started":
            active_id = payload.get("turn_id")
            ignore_final = False
            attribution = payload.get("turn_attribution") or {}
            if not isinstance(attribution, dict):
                interactive = False
                continue
            trigger = attribution.get("turn_trigger")
            interactive = (trigger in _INTERACTIVE and not attribution.get("parent_turn_id")
                           and attribution.get("initiating_agent_path") in (None, "", "/root"))
            continue
        if not interactive:
            continue
        metadata = payload.get("internal_chat_message_metadata_passthrough") or {}
        if not isinstance(metadata, dict):
            continue
        turn_id = metadata.get("turn_id") or payload.get("turn_id") or active_id
        if turn_id and active_id and turn_id != active_id:
            continue
        if envelope == "response_item" and kind in _CALLS + _OUTPUTS:
            cid = payload.get("call_id")
            if (not pending or pending_turn != turn_id or pending["answer"] or ignore_final
                    or not isinstance(cid, str) or not cid):
                continue
            if kind in _CALLS and cid not in calls:
                pending["actions"] += 1
                # A command that contains the marker itself can just echo it back.
                args = payload.get("arguments") or payload.get("input") or ""
                calls[cid] = (kind + "_output", "workstyle-note:" in str(args))
            elif cid in calls and calls[cid][0] == kind:
                failed, loaded = _outcome(payload)
                pending["failures"] += failed
                if not calls[cid][1]:
                    for uid in loaded:
                        if uid not in pending["loaded"]:
                            pending["loaded"].append(uid)
                            pending["at_load"][uid] = [pending["actions"],pending["failures"]]
                calls[cid] = ("", False)
            continue
        user_text = final = ""
        if envelope == "response_item" and kind == "message":
            if payload.get("role") == "user":
                user_text = _message(payload, metadata, "input_text")
            elif (payload.get("role") == "assistant" and payload.get("phase") == "final_answer"
                  and payload.get("status", "completed") == "completed"):
                final = _message(payload, metadata, "output_text")
        elif envelope == "event_msg" and kind == "user_message":
            user_text = payload.get("message")
        elif envelope == "event_msg" and kind == "task_complete":
            final = payload.get("last_agent_message") or ""
        value = _prompt(user_text)
        if value:
            stamp = _timestamp(event.get("timestamp")) or _timestamp(metadata.get("create_time"))
            if stamp is None:
                continue
            if (pending and not pending["answer"] and pending_source != envelope
                    and pending_turn == turn_id and pending["text"] == value[:_EXCERPT]
                    and abs(pending["time"] - stamp) <= 3):
                continue  # Legacy logs can emit the same prompt in both forms.
            if pending and pending["time"] >= cutoff:
                if pending["answer"]:
                    pending["feedback"] = value[:_EXCERPT]
                results.append(pending)
            calls.clear()
            raw_id = payload.get("id") or (turn_id, event.get("timestamp"), value)
            pending = {"id": _hash(f"{thread}\0{raw_id}"), "project": project,
                       "thread": hashed_thread, "text": value[:_EXCERPT], "prior": last_final,
                       "answer": "", "time": stamp, "actions": 0, "failures": 0,
                       "loaded": [], "at_load": {}, "feedback": ""}
            pending_turn, pending_source = turn_id, envelope
            ignore_final = False
        elif user_text and (not pending or pending_turn != turn_id or pending["answer"]):
            ignore_final = True  # No answer from an excluded prompt should leak into prior context.
        elif isinstance(final, str) and final.strip() and not ignore_final:
            if kind == "task_complete" and pending and pending_turn == turn_id and pending["answer"]:
                continue  # The structured final has already been read.
            last_final = final.strip()[:_EXCERPT]
            if pending and pending_turn == turn_id:
                pending["answer"] = last_final
        elif envelope == "event_msg" and kind == "turn_aborted" and pending_turn == turn_id:
            if pending and pending["time"] >= cutoff:
                results.append(pending)
            pending = None
    if pending and pending["time"] >= cutoff:
        results.append(pending)
    return results


def recent(home: Path):
    """Return recent opted-in interactive prompts in Unix timestamp order."""
    home = home.resolve()
    if home.drive:
        home = Path(_windows_path(str(home)))
    cutoff = int(time.time()) - _WINDOW
    result = {}
    for thread, cwd, name in _thread_rows(home, cutoff):
        if not all(isinstance(value, str) and value for value in (thread, cwd, name)):
            continue
        try:
            path = _rollout(home, name)
            if path is not None:
                for turn in _thread_turns(path, thread, _project(cwd), cutoff):
                    result[turn["id"]] = turn
        except _ROLLOUT_ERRORS:
            continue  # A live rollout can disappear or be replaced during archival.
    return sorted(result.values(), key=lambda turn: turn["time"])
