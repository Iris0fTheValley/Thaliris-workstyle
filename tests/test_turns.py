"""Exercise the rollout reader with isolated indexes and session files."""

from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automation import turns


NOW = 1_800_000_000


def event(offset, envelope, **payload):
    stamp = datetime.fromtimestamp(NOW + offset, timezone.utc).isoformat()
    return {"timestamp": stamp, "type": envelope, "payload": payload}


def start(offset, turn_id, trigger="composer", **attribution):
    return event(offset, "event_msg", type="task_started", turn_id=turn_id,
                 turn_attribution=dict(attribution, turn_trigger=trigger))


def message(offset, role, turn_id, value, phase=None):
    payload = dict(type="message", role=role, id=f"item-{offset}",
                   internal_chat_message_metadata_passthrough={"turn_id": turn_id})
    if phase:
        payload["phase"] = phase
    kind = "input_text" if role == "user" else "output_text"
    return event(offset, "response_item", **payload, content=[{"type": kind, "text": value}])


class RecentTurnsTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.sessions = self.home / "sessions"
        self.sessions.mkdir()
        self.archived = self.home / "archived_sessions"
        self.archived.mkdir()
        self.db = sqlite3.connect(self.home / "state_5.sqlite")
        self.addCleanup(self.db.close)
        with self.db as db:
            db.execute("CREATE TABLE threads (id TEXT, cwd TEXT, rollout_path TEXT, updated_at INTEGER,"
                       " memory_mode TEXT, source TEXT, originator TEXT, thread_source TEXT)")
        timer = patch.object(turns.time, "time", return_value=NOW)
        timer.start()
        self.addCleanup(timer.stop)

    def add_thread(self, id, path, *, cwd=r"C:\Example\Work", source="vscode", memory="enabled",
                   originator="Codex Desktop", thread_source="user", updated=NOW):
        with self.db as db:
            db.execute("INSERT INTO threads VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                       (id, cwd, str(path), updated, memory, source, originator, thread_source))

    def rollout(self, path, *events):
        content = "\n".join(json.dumps(entry, ensure_ascii=False) for entry in events) + "\n"
        path.write_text(content, encoding="utf-8")
        return path

    def test_genuine_prompt_pairing_and_bounded_excerpts(self):
        old = -turns._WINDOW - 20
        mixed = message(-40, "user", "actual", "placeholder")
        mixed["payload"]["content"] = [
            {"type": "input_text", "text": "metadata marked by kind"},
            {"type": "input_text", "text": "metadata marked by provenance"},
            {"type": "input_text", "text": "真" * 710},
        ]
        mixed["payload"]["internal_chat_message_metadata_passthrough"].update(
            content_item_kinds=["agents_md.instructions", "user.text", "user.text"],
            content_item_metadata=[{}, {"provenance": {"type": "harness"}},
                                   {"provenance": {"type": "user"}}],
        )
        path = self.rollout(
            self.sessions / "a.jsonl",
            event(old - 1, "session_meta", source="vscode", id="a", thread_source="user"),
            start(old, "old"), message(old + 1, "user", "old", "Old prompt"),
            message(old + 2, "assistant", "old", "Old answer", "final_answer"),
            start(-61, "run", "automation_heartbeat_scheduled"),
            message(-60, "user", "run", "Automation prompt"),
            message(-59, "assistant", "run", "Automation answer", "final_answer"),
            start(-51, "child", parent_turn_id="parent"),
            message(-50, "user", "child", "Child prompt"),
            start(-41, "actual"), mixed,
            message(-39, "assistant", "actual", "Commentary", "commentary"),
            message(-38, "assistant", "actual", "Actual answer", "final_answer"),
            event(-37, "event_msg", type="task_complete", turn_id="actual", last_agent_message="Duplicate"),
            start(-21, "pasted"), message(-20, "user", "pasted", "User: A\nAssistant: B"),
            message(-19, "assistant", "pasted", "Pasted answer", "final_answer"),
            start(-11, "heartbeat"), message(-10, "user", "heartbeat", "<heartbeat>Ignored</heartbeat>"),
            start(-3, "next"), message(-2, "user", "next", "Next prompt"),
        )
        self.add_thread("a", path)
        rows = turns.recent(self.home)
        self.assertEqual(len(rows), 2)
        self.assertEqual(set(rows[0]), {"id", "project", "thread", "text", "prior", "answer", "time",
                                        "loaded", "at_load", "actions", "failures", "feedback"})
        self.assertEqual([(row["time"], row["text"], row["prior"], row["answer"]) for row in rows],
                         [(NOW - 40, "真" * 700, "Old answer", "Actual answer"),
                          (NOW - 2, "Next prompt", "Actual answer", "")])
        self.assertEqual(turns.recent(self.home), rows)
        for key in ("id", "project", "thread"):
            self.assertRegex(rows[0][key], r"^[a-f0-9]{64}$")

    def test_tool_evidence_and_followup_stay_with_the_answer(self):
        marker = "<!-- workstyle-note:0123456789ab -->"
        call = event(-29, "response_item", type="custom_tool_call", name="exec", call_id="read",
                     input="Get-Content SKILL.md")
        shell = json.dumps({"exit_code": 0, "output": "private tool output\r\n" + marker + "\r\n" + marker})
        output = event(-28, "response_item", type="custom_tool_call_output", call_id="read", output=[
            {"type": "input_text", "text": "Script completed\nWall time 1 seconds\nOutput:\n"},
            {"type": "input_text", "text": shell}])
        path = self.rollout(
            self.sessions / "tools.jsonl", start(-31, "one"), message(-30, "user", "one", "Check"),
            call, call, output, output,
            event(-26, "response_item", type="function_call", call_id="other", turn_id="unrelated"),
            message(-25, "assistant", "one", "Done", "final_answer"),
            start(-23, "auto", "automation_heartbeat_scheduled"),
            message(-22, "user", "auto", "Ignore"), call, output,
            start(-21, "two"), message(-20, "user", "two", "Retry" * 200), output,
            start(-12, "three"), message(-11, "user", "three", "Last"),
        )
        self.add_thread("tools", path)
        rows = turns.recent(self.home)
        self.assertEqual([(r["actions"], r["failures"], r["loaded"], r["feedback"]) for r in rows],
                         [(1, 0, ["0123456789ab"], "Retry" * 140), (0, 0, [], ""), (0, 0, [], "")])
        self.assertNotIn("private tool output", str(rows))

    def test_failed_or_quoted_markers_are_not_loads(self):
        marker = "<!-- workstyle-note:0123456789ab -->"
        entries = [start(-32, "one"), message(-31, "user", "one", marker)]
        cases = [
            ("read", "Exit code: 1\nOutput:\n" + marker),
            ("read", "Script failed\nOutput:\n" + marker),
            ("read", json.dumps({"exit_code": 9, "output": marker})),
            ("read", json.dumps({"isError": True})),
            ("echo " + marker, marker),
            ("read", "Script running with cell ID 3\nOutput:\n" + marker),
            ("read", "    " + marker),
            ("read", "> " + marker + "\n```\n" + marker + "\n```\n" + marker.upper()),
            ("read", "Discuss errors: " + marker),
        ]
        for i, (arguments, output) in enumerate(cases):
            entries.extend([event(-30, "response_item", type="function_call", call_id=str(i), arguments=arguments),
                            event(-29, "response_item", type="function_call_output", call_id=str(i), output=output)])
        entries.append(message(-28, "assistant", "one", marker, "final_answer"))
        self.add_thread("quotes", self.rollout(self.sessions / "quotes.jsonl", *entries))
        row, = turns.recent(self.home)
        self.assertEqual((row["actions"], row["failures"], row["loaded"]), (len(cases), 4, []))

    def test_only_original_eligible_rollouts_from_newest_compatible_index(self):
        with closing(sqlite3.connect(self.home / "state_99.sqlite")) as db, db:
            db.execute("CREATE TABLE threads (id TEXT)")
        for id, directory, rules in [
            ("disabled", self.sessions, {"memory": "disabled"}),
            ("exec", self.sessions, {"source": "exec"}),
            ("automation", self.sessions, {"originator": "observatory-probe"}),
            ("child", self.sessions, {"thread_source": "agent_created_thread"}),
            ("outside", self.home, {}),
            ("old", self.sessions, {"updated": NOW - turns._WINDOW - 1}),
            ("live", self.sessions, {"cwd": r"\\?\C:\EXAMPLE\Work"}),
            ("archived", self.archived, {"cwd": "c:/example/work"}),
        ]:
            path = self.rollout(directory / f"{id}.jsonl", message(-4, "user", "turn", id))
            if id == "live" and sys.platform == "win32":
                path = Path("\\\\?\\" + str(path))
            self.add_thread(id, path, **rules)
        self.add_thread("missing", self.sessions / "missing.jsonl")
        rows = turns.recent(self.home)
        self.assertEqual({row["text"] for row in rows}, {"live", "archived"})
        self.assertEqual(len({row["project"] for row in rows}), 1)
        self.assertEqual(len({row["id"] for row in rows}), 2)

    def test_legacy_duplicate_and_oversized_tool_line(self):
        path = self.rollout(
            self.sessions / "legacy.jsonl",
            message(-10, "user", "turn", "Prompt"),
            event(-10, "event_msg", type="user_message", turn_id="turn", message="Prompt"),
            event(-8, "response_item", type="function_call_output", output="X" * (2 * 1024 * 1024)),
            event(-5, "event_msg", type="task_complete", turn_id="turn", last_agent_message="Final"),
        )
        self.add_thread("legacy", path)
        decode = json.loads
        with patch.object(turns.json, "loads", wraps=decode) as loads:
            rows = turns.recent(self.home)
            self.assertEqual(loads.call_count, 3)
        self.assertEqual([(row["text"], row["answer"]) for row in rows], [("Prompt", "Final")])

    @unittest.skipIf(turns.zstd is None, "Python has no standard-library Zstandard support")
    def test_compressed_original_sidecar(self):
        path = self.sessions / "compressed.jsonl"
        archive = path.with_suffix(".jsonl.zst")
        with turns.zstd.open(archive, "wb") as stream:
            stream.write(json.dumps(message(-10, "user", "turn", "Compressed prompt")).encode() + b"\n")
        damaged = self.sessions / "damaged.jsonl"
        damaged.with_suffix(".jsonl.zst").write_bytes(b"Invalid zstd data")
        self.add_thread("damaged", damaged)
        self.add_thread("compressed", path)
        self.assertEqual([row["text"] for row in turns.recent(self.home)], ["Compressed prompt"])


if __name__ == "__main__":
    unittest.main()
