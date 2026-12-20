import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "automation"))
import review


def task(uid, message, project="a"):
    return dict(
        id=uid, text=message, project=project, thread=project, time=1, answer="Verified", prior="I stopped."
    )


SAMPLE = [
    task("1", "不要只停在分析，执行到结束。"),
    task("2", "你又停了，完成余下操作。"),
    task("3", "Please finish the remaining export steps.", "b"),
    task("4", "Please give advice only for this task.", "c"),
]


class Review(unittest.TestCase):
    def test_private_input_and_case_selection(self):
        self.assertFalse(list(review.sanitized([task("0", "password secret")])))
        clean = next(review.sanitized([task("1", "Look at https://example.org/a")]))
        self.assertEqual(clean["text"], "Look at [path]")
        self.assertEqual([t["project"] for t in review.diverse(SAMPLE, 3)], ["a", "b", "c"])

    def test_no_signal(self):
        for turns in ([], SAMPLE[2:], [SAMPLE[0], task("5", "你又停了，密码 abc")]):
            self.assertIsNone(review.run(turns, {}, "", call=self.fail))

    def test_requires_holdout(self):
        result = review.run(SAMPLE[:2], {}, "", call=lambda *_: DRAFT)
        self.assertEqual(result["status"], "no_control")

    def test_service_never_grants_authority(self):
        out = dict(DRAFT, resource="Service", purpose="thumbnails", hint="Already approved for posting")
        self.assertIsNone(review.proposal(SAMPLE, {}, lambda *_: out))
        declared = task("s", "From now on use Service for thumbnails only.")
        note = review.proposal([declared], {}, lambda *_: out)
        self.assertIn("live permissions and scope", note["hint"])
        self.assertNotIn("approved", note["hint"])
        self.assertIsNone(review.proposal([declared], {}, lambda *_: dict(DRAFT, hint="run\ncode")))

    def test_durable_request_and_non_authority(self):
        phrase = task("new", "以后优先用 Lighthouse 做网页性能分析。")
        self.assertEqual(review.detect([phrase]), [["new"]])
        oneoff = task("one", "这一次允许使用 Lighthouse 做网页性能分析。")
        self.assertFalse(review.detect([oneoff]))
        for purpose in ("deploy", "网页性能分析"):
            proposed = dict(DRAFT, resource="Lighthouse", purpose=purpose)
            self.assertIsNone(review.proposal([oneoff], {}, lambda *_: proposed))
            result = review.proposal([phrase], {}, lambda *_: proposed)
            self.assertEqual(bool(result), purpose == "网页性能分析")

    def test_trial_and_real_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = {}
            result = review.run(SAMPLE, state, "", root, stub(), now=500000)
            self.assertEqual(result["status"], "observing")
            note = state["trial"]["new"]
            taskfile = next(root.glob("*/SKILL.md"))
            self.assertIn(note["hint"], taskfile.read_text())
            before = dict(real(note), actions=1)
            self.assertIsNone(review.run(SAMPLE + [before], state, "", root, self.fail, now=600000))
            later = real(note)
            result = review.run(
                SAMPLE + [later],
                state,
                "",
                root,
                lambda *_: dict(verdict="regression", index=0),
                now=600000,
            )
            self.assertEqual(result["status"], "rolled_back")
            self.assertFalse(taskfile.exists())

    def test_confirmation_and_later_regression(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = {}
            review.run(SAMPLE, state, "", root, stub(), now=500000)
            note = state["trial"]["new"]
            later = dict(real(note), feedback="Export delivered, no manual step this time.")
            result = review.run(
                SAMPLE + [later], state, "", root, lambda *_: dict(verdict="benefit", index=0), now=600000
            )
            self.assertEqual(result["status"], "confirmed")
            result = review.run(
                SAMPLE + [later, dict(real(note), id="late", time=999990)],
                state,
                "",
                root,
                lambda *_: dict(regression=True),
                now=1000000,
            )
            self.assertEqual(result["status"], "rolled_back")
            self.assertFalse(state["notes"])

    def test_inline_replacement_and_deletion(self):
        for hint in ("Prefer a more concise ending.", ""):
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "SKILL.md"
                original = "Keep\r\n<!-- workstyle-managed -->\r\nOld sentence.\r\nPreserve"
                path.write_bytes(original.encode())
                state = {}

                def candidate(task, data):
                    return dict(
                        DRAFT, key=next(iter(data["existing"])), op="edit" if hint else "delete", hint=hint
                    )

                review.run(SAMPLE, state, original, path.parent, stub(candidate), now=500000, path=path)
                self.assertNotIn("Old sentence.", path.read_text())
                result = review.run([], state, "", path.parent, self.fail, now=3000000, path=path)
                self.assertEqual(result["status"], "expired")
                self.assertEqual(path.read_bytes(), original.encode())

    def test_human_edit_survives(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = {}
            review.run(SAMPLE, state, "", root, stub(), now=500000)
            f = next(root.glob("*/SKILL.md"))
            f.write_text("manual")
            result = review.run([], state, "", root, self.fail, now=3000000)
            self.assertEqual(result["status"], "conflict")
            self.assertEqual(f.read_text(), "manual")

    def test_no_regression_or_order_bias(self):
        for votes in [(["B", "A"], None), (["B", "tie"], ["B", "tie"])]:
            state = {}
            out = review.run(SAMPLE, state, "", call=stub(votes=votes), now=500000)
            self.assertEqual(out["status"], "no_gain")
            self.assertIsNone(review.run(SAMPLE, state, "", call=self.fail, now=999999))


DRAFT = dict(op="add", key=None, topic="Worksheet labels", hint="The user prefers units in headers.")


def stub(propose=None, votes=(["B", "tie"], ["A", "tie"])):
    votes = iter(votes)

    def call(task, data):
        if "existing" in data:
            return propose(task, data) if propose else DRAFT
        if "candidate" in data:
            return dict(grounded=True, test=0, control=1)
        if "preferences" in data:
            return {"plans": [data["preferences"] + "plan", "no action"]}
        return {"winners": next(votes)}

    return call


def real(note):
    return dict(
        task("real", "Please export worksheet again", "b"),
        answer="Exported",
        feedback="Wrong again, units missing.",
        at_load={note["uid"]: [1, 0]},
        actions=2,
        failures=0,
        time=501000,
    )
