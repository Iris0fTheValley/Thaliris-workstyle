"""Synthetic examples only. No access to the host's history."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automation.signals import detect


def turn(uid, text, project="one", prior="Delivered."):
    return dict(id=uid, text=text, project=project, thread="thread", prior=prior)


class SignalTests(unittest.TestCase):
    def test_repeated_process_feedback(self):
        turns = [
            turn("a", "不要只停在计划，请执行。"),
            turn("b", "工具已经装了，为什么还让我手动操作？"),
            turn("c", "You keep stopping at the outline."),
            turn("d", "The converter is already installed. Don't ask me to install it."),
        ]
        self.assertEqual(detect(turns), [["a", "c"], ["b", "d"]])

    def test_separate_issues_and_projects(self):
        turns = [
            turn("a", "我说的是导出字幕。"),
            turn("b", "我要的是导出字幕文件。", "other"),
            turn("c", "我要的是背景颜色。"),
            turn("d", "I asked for timestamps."),
            turn("e", "还是没导出字幕文件。"),
            turn("f", "You missed timestamps again."),
        ]
        self.assertEqual(detect(turns), [["a", "e"], ["d", "f"]])

    def test_full_redo(self):
        self.assertEqual(detect([turn("a", "这一版全部推翻，从头重做。"),
                                 turn("b", "Scrap this and start over.")]), [["a"], ["b"]])

    def test_exclusions(self):
        turns = [
            turn("a", "从头重做", prior=""), turn("b", "计划全部重做。"),
            turn("c", "如果不行就全部重做"), turn("d", "不要从头重做"),
            turn("e", "Prompt: Redo everything."), turn("f", "Please try a new direction."),
            turn("g", "别再问了。"), turn("h", "别再问了！"), turn("g", "Stop asking me."),
            turn("i", "Should we rewrite everything?"), turn("j", "继续"),
            turn("k", "Do not rebuild everything."), turn("l", "无需全部推翻。"),
            turn("m", "我要的是画面左右两侧的边缘留白。"),
            turn("n", "我说的是画面配色和不同场景的过渡。"),
        ]
        self.assertEqual(detect(turns), [])
