"""Exercise the public CLI with an isolated home and a separate project."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/workstyle/scripts/workstyle.py"


class ProfileTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.project = self.home / "project"
        self.project.mkdir()
        self.default = self.home / ".config/thaliris-workstyle/profile.json"
        self.sample = self.project / "sample profile.json"

    def cli(self, *args, status=0):
        result = subprocess.run(
            [sys.executable, "-I", "-S", "-B", str(SCRIPT), *args],
            cwd=self.project,
            env=dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home)),
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def test_absent_profile_ignores_project_and_writes_nothing(self):
        decoy = self.project / ".config/thaliris-workstyle/profile.json"
        decoy.parent.mkdir(parents=True)
        decoy.write_text('{"preferences":{"compute":"decoy"},"tools":[]}', encoding="utf-8")
        (self.project / "json.py").write_text("raise SystemExit(9)", encoding="utf-8")
        before = set(self.home.rglob("*"))
        self.assertIn("No profile", self.cli("show", "compute").stdout)
        self.cli("check", status=1)
        self.assertEqual(set(self.home.rglob("*")), before)

    def test_init_is_exclusive_and_empty(self):
        self.cli("init")
        self.assertEqual(json.loads(self.default.read_bytes()), {"preferences": {}, "tools": []})
        self.cli("check")
        if os.name == "posix":
            self.assertEqual(self.default.stat().st_mode & 0o077, 0)
            self.assertEqual(self.default.parent.stat().st_mode & 0o077, 0)
        self.default.write_bytes(b"preserve these bytes")
        self.cli("init", status=1)
        self.assertEqual(self.default.read_bytes(), b"preserve these bytes")
        self.cli("--profile", self.sample, "init")
        self.cli("--profile", self.sample, "check")

    def test_exact_scope_unicode_and_inert_example(self):
        example = 'echo example > ran.txt'
        data = {
            "preferences": {"compute": "按需分配", "compute-more": "hidden", "新主题": "🧭"},
            "tools": [
                {"name": "演示 tool", "topics": ["compute", "新主题", "other"],
                 "use": "prepare inputs", "example": example},
                {"name": "hidden", "topics": ["other"], "use": "hidden"},
            ],
        }
        self.sample.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        args = ("--profile", self.sample)
        checked = self.cli(*args, "check")
        self.assertEqual(checked.stdout + checked.stderr, "Profile is valid.\n")
        shown = self.cli(*args, "show", "新主题", "compute", "compute")
        self.assertEqual(shown.stderr, "")
        self.assertEqual(shown.stdout.splitlines(), [
            "新主题: 🧭", "compute: 按需分配", "- 演示 tool: prepare inputs", f"  Example: {example}",
        ])
        self.assertIn("No matching", self.cli(*args, "show", "Compute").stdout)
        self.assertFalse((self.project / "ran.txt").exists())
        self.assertFalse(self.default.exists())

    def test_issues_are_local_and_diagnostics_are_private(self):
        self.sample.write_text(r'''{
          "preferences": {"private": 0, "a": "keep", "a": "private", "b": "private\nline"},
          "tools": [
            null, {"name":"private", "topics":[{}], "use":"private"},
            {"name":"first", "topics":["a"], "use":"keep"},
            {"name":"first", "topics":["a"], "use":"private"},
            {"name":"private", "name":"duplicate", "topics":["a"], "use":"private"},
            {"name":"private", "topics":["a","a"], "use":"private"},
            {"name":"last", "topics":["a"], "use":"also valid"}
          ],
          "tools": [], "private": "private"
        }''', encoding="utf-8")
        args = ("--profile", self.sample)
        checked = self.cli(*args, "check", status=1)
        self.assertEqual(checked.stdout, "")
        for value in ("private", "keep", "also valid", "first", "last", str(self.sample)):
            self.assertNotIn(value, checked.stderr)
        self.assertIn("Preference 3", checked.stderr)
        self.assertIn("Tool 4", checked.stderr)
        shown = self.cli(*args, "show", "a")
        self.assertIn("check", shown.stderr)
        self.assertNotIn("private", shown.stderr)
        self.assertEqual(shown.stdout.splitlines(), ["a: keep", "- first: keep", "- last: also valid"])

    def test_invalid_documents_and_sections(self):
        for raw in (b"private", b"\xff", b"[]", b"{}", b'{"tools":{}, "preferences":[]}'):
            with self.subTest(raw=raw):
                self.sample.write_bytes(raw)
                checked = self.cli("--profile", self.sample, "check", status=1)
                self.assertNotIn("private", checked.stdout + checked.stderr)
        self.sample.write_bytes(b'{"preferences":{"a":"ok"}, "tools":"private"}')
        self.assertEqual(self.cli("--profile", self.sample, "show", "a").stdout, "a: ok\n")


if __name__ == "__main__":
    unittest.main()
