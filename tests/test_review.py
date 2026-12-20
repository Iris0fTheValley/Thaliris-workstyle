import sys
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "automation"))
import review


def task(uid, message, project="a"):
    return dict(id=uid, text=message, project=project, thread=project, time=1,
                answer="Verified", prior="I stopped.")


SAMPLE = [task("1","不要只停在分析，执行到结束。"),task("2","你又停了，完成余下操作。"),
          task("3","Please finish the remaining export steps.", "b"),
          task("4","Please give advice only for this task.", "c")]


class Review(unittest.TestCase):
    def test_private_input_and_case_selection(self):
        self.assertFalse(list(review.sanitized([task("0","password secret")])))
        clean = next(review.sanitized([task("1","Look at https://example.org/a")]))
        self.assertEqual(clean["text"],"Look at [path]")
        self.assertEqual([t["project"] for t in review.diverse(SAMPLE,3)],["a","b","c"])

    def test_no_signal(self):
        for turns in ([], SAMPLE[2:], [SAMPLE[0],task("5","你又停了，密码 abc")]):
            self.assertIsNone(review.run(turns, {}, "", call=self.fail))

    def test_requires_holdout(self):
        result = review.run(SAMPLE[:2], {}, "", call=lambda *_: {"card":"finish"})
        self.assertEqual(result["status"],"no_control")

    def exercise(self, first, second, expected):
        votes = iter([first,second])
        def stub(task, data):
            if "options" in data:
                return {"card":"finish"}
            if "hint" in data:
                self.assertEqual(len(data["requests"]),2)
                return {"test":0,"control":1}
            if "preferences" in data:
                return {"plans":[data["preferences"]+"plan","no action"]}
            return {"winners":next(votes)}
        state = {}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = review.run(SAMPLE,state,"",root,stub,now=500000)
            self.assertEqual(out["status"],expected)
            self.assertIsNone(review.run(SAMPLE,state,"",root,self.fail,now=999999))
            self.assertIsNone(review.run(SAMPLE+[task("6","彻底重做")],state,"",root,self.fail,now=500001))
            if expected=="installed":
                self.assertEqual(review.activate(root,"finish"),"occupied")
                self.assertNotIn("Verified",(root/"workstyle-finish/SKILL.md").read_text(encoding="utf8"))
            else:
                self.assertFalse(list(root.iterdir()))

    def test_win_in_both_orders(self):
        self.exercise(["B","tie"],["A","tie"],"installed")

    def test_negative_control_and_order_bias(self):
        self.exercise(["B","A"],None,"no_gain")
        self.exercise(["B","tie"],["B","tie"],"no_gain")
