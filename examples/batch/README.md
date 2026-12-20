# Batch-check Markdown links

Run from the repository root with Python 3.10 or newer.

```sh
python examples/batch/check_links.py examples/batch/fixture
```

```text
Markdown files scanned: 3; local links checked: 4; issues: 0
```

Replace `examples/batch/fixture` with a stable local folder you are authorized to read. The script scans UTF-8 `.md` files and checks simple inline relative links to files. It skips external URLs, anchor-only and root-relative links, images, and common code spans and fenced blocks. It checks the file portion of `guide.md#section`. Reference links, optional link titles, and nested link syntax are outside this example's scope.

Each issue reports where to look and what failed. The script exits with `0` for a clean scan, `1` for issues, or `2` for invalid input. It reads files inside the supplied folder, skips symlinks and Windows reparse points, and makes no network requests or changes to the input files.

An already authorized worker can run the same command against a local checkout or copy of the input folder it is allowed to read. Ask it to return the failures, totals, and exit status. One invocation covers the full folder, saving a dispatch and result collection step for each additional file while still checking each file's links locally.

Run the tests with `python -B -m unittest discover -s examples/batch`.
