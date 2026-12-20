import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent


def run_audit(folder):
    return subprocess.run(
        [sys.executable, str(HERE / "check_links.py"), str(folder)],
        capture_output=True,
        text=True,
        check=False,
    )


class LinkAuditTests(unittest.TestCase):
    def test_fixture_passes(self):
        result = run_audit(HERE / "fixture")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.strip(),
            "Markdown files scanned: 3; local links checked: 4; issues: 0",
        )

    def test_missing_file_and_escape_are_reported(self):
        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary).resolve()
            folder = parent / "docs"
            folder.mkdir()
            (parent / "outside.md").write_text("# Outside\n", encoding="utf-8")
            (folder / "page.md").write_text(
                "[missing](missing.md)\n"
                "[escape](%2e%2e/outside.md)\n"
                "`[example](missing.md)`\n"
                "```markdown\n[example](missing.md)\n```\n"
                "[web](https://example.org/missing.md)\n",
                encoding="utf-8",
            )
            result = run_audit(folder)

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(
            result.stdout.splitlines(),
            [
                "page.md:1: target is missing: 'missing.md'",
                "page.md:2: target leaves the audit folder: '%2e%2e/outside.md'",
                "Markdown files scanned: 1; local links checked: 2; issues: 2",
            ],
        )

    def test_symlinked_source_and_directory_are_skipped(self):
        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary).resolve()
            folder = parent / "docs"
            outside = parent / "outside"
            folder.mkdir()
            outside.mkdir()
            (outside / "page.md").write_text("[missing](missing.md)\n", encoding="utf-8")
            try:
                (folder / "linked.md").symlink_to(outside / "page.md")
                (folder / "linked-folder").symlink_to(outside, target_is_directory=True)
            except (NotImplementedError, OSError):
                self.skipTest("symlink creation unavailable")
            (folder / "page.md").write_text(
                "[linked](linked.md)\n[through a folder](linked-folder/page.md)\n",
                encoding="utf-8",
            )
            result = run_audit(folder)

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(
            result.stdout.splitlines(),
            [
                "page.md:1: target crosses a symbolic link or reparse point: 'linked.md'",
                "page.md:2: target crosses a symbolic link or reparse point: 'linked-folder/page.md'",
                "Markdown files scanned: 1; local links checked: 2; issues: 2",
            ],
        )


if __name__ == "__main__":
    unittest.main()
