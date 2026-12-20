"""Check simple relative file links in a local Markdown directory."""

import argparse
import re
import stat
from pathlib import Path, PurePosixPath
from urllib.parse import unquote


LINK = re.compile(r"(?<![!\\])\[[^\]\n]*\]\((?:<([^<>\n]+)>|([^\s()<>]+))\)")
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")


def is_link(info):
    # Windows junctions are reparse points, even when lstat sees a directory.
    attributes = getattr(info, "st_file_attributes", 0)
    return stat.S_ISLNK(info.st_mode) or bool(
        attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def relative_links(contents):
    fence = ""
    for line_number, line in enumerate(contents.splitlines(), 1):
        marker = FENCE.match(line)
        if marker:
            ticks, remainder = marker.groups()
            if not fence:
                fence = ticks
            elif ticks.startswith(fence) and not remainder.strip():
                fence = ""
            continue
        if fence:
            continue

        for match in LINK.finditer(CODE_SPAN.sub(" ", line)):
            target = match[1] or match[2]
            if target.startswith(("#", "/", "?")) or SCHEME.match(target):
                continue
            yield line_number, target


def link_problem(root, source, target):
    try:
        decoded = unquote(re.split(r"[?#]", target, maxsplit=1)[0], errors="strict")
    except UnicodeDecodeError:
        return "invalid UTF-8 escape in target"

    path = PurePosixPath(decoded)
    if path.is_absolute() or any(character in decoded for character in "\\:\0"):
        return "invalid relative file path"
    if root.drive and any(part.endswith((".", " ")) for part in path.parts if part != ".."):
        return "invalid Windows file path"
    if decoded.endswith(("/", "/.")):
        return "target is not a regular file"

    current = source.parent
    try:
        for index, part in enumerate(path.parts):
            if part == "..":
                if current == root:
                    return "target leaves the audit folder"
                current = current.parent
                continue

            current /= part
            info = current.lstat()
            if is_link(info):
                return "target crosses a symbolic link or reparse point"
            if index == len(path.parts) - 1:
                if stat.S_ISREG(info.st_mode):
                    return None
                return "target is not a regular file"
            if not stat.S_ISDIR(info.st_mode):
                return "target parent is not a directory"
    except FileNotFoundError:
        return "target is missing"
    except OSError:
        return "unable to inspect target"

    return "target is not a regular file"


def audit(root):
    files = links = issues = 0
    pending = [root]
    while pending:
        path = pending.pop()
        label = path.relative_to(root).as_posix()
        try:
            info = path.lstat()
            if is_link(info):
                continue
            if stat.S_ISDIR(info.st_mode):
                pending.extend(sorted(path.iterdir(), reverse=True))
                continue
            if path.suffix.lower() != ".md" or not stat.S_ISREG(info.st_mode):
                continue
            contents = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            print(f"{label}: unable to inspect or read as UTF-8 Markdown")
            issues += 1
            continue

        files += 1
        for line_number, target in relative_links(contents):
            links += 1
            problem = link_problem(root, path, target)
            if problem:
                print(f"{label}:{line_number}: {problem}: {target!r}")
                issues += 1

    print(f"Markdown files scanned: {files}; local links checked: {links}; issues: {issues}")
    return int(issues > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="local folder to audit")
    root = parser.parse_args().folder.absolute()

    if root.drive.startswith("\\\\"):
        parser.error("folder must be on a local drive")
    try:
        for directory in (*reversed(root.parents), root):
            info = directory.lstat()
            if is_link(info) or not stat.S_ISDIR(info.st_mode):
                parser.error("folder must be a directory without symlinked components")
    except OSError:
        parser.error("unable to inspect the folder")

    return audit(root)


if __name__ == "__main__":
    raise SystemExit(main())
