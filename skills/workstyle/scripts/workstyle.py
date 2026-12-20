"""Read selected work preferences. Tool examples are text and are never run."""

import argparse
import json
import os
from pathlib import Path
import sys


class Object(tuple):
    """Keep JSON object pairs so duplicate keys survive parsing."""


def line(value):
    return isinstance(value, str) and value.isprintable() and bool(value.strip())


def label(value):
    return line(value) and value == value.strip()


def tool_error(tool):
    if not label(tool.get("name")):
        return "provide a nonblank name without surrounding whitespace"
    topics = tool.get("topics")
    if not isinstance(topics, list) or not topics or not all(map(label, topics)):
        return "provide a nonempty array of topic names"
    if len(set(topics)) != len(topics):
        return "remove duplicate topics"
    if not line(tool.get("use")) or ("example" in tool and not line(tool["example"])):
        return "use and optional example must be nonblank, printable lines"
    if tool.keys() - {"name", "topics", "use", "example"}:
        return "keep only name, topics, use and optional example"
    return None


def validate(data):
    preferences, tools, issues = {}, {}, []
    if not isinstance(data, Object):
        return preferences, tools, ["Use a JSON object with preferences and tools."]

    sections = {}
    for key, entries in data:
        if key in sections:
            issues.append("Remove the duplicate top-level field.")
        elif key not in ("preferences", "tools"):
            issues.append("Remove fields other than preferences and tools at the top level.")
        elif key == "preferences" and not isinstance(entries, Object):
            issues.append("preferences must be an object.")
        elif key == "tools" and not isinstance(entries, list):
            issues.append("tools must be an array.")
        else:
            sections[key] = entries
    for key in ("preferences", "tools"):
        if not any(field == key for field, _ in data):
            issues.append(f"Add the missing {key} field.")

    for index, (topic, value) in enumerate(sections.get("preferences", ()), 1):
        if not label(topic) or not line(value):
            issues.append(f"Preference {index} needs a topic and a printable, nonblank line.")
        elif topic in preferences:
            issues.append(f"Preference {index} repeats an earlier topic.")
        else:
            preferences[topic] = value

    for index, entry in enumerate(sections.get("tools", ()), 1):
        if not isinstance(entry, Object):
            issues.append(f"Tool {index} must be an object.")
            continue
        tool = dict(entry)
        if len(tool) != len(entry):
            issues.append(f"Tool {index} has duplicate fields.")
        elif error := tool_error(tool):
            issues.append(f"Tool {index} — {error}.")
        elif tool["name"] in tools:
            issues.append(f"Tool {index} repeats an earlier name.")
        else:
            tools[tool["name"]] = tool
    return preferences, tools, issues


def initialize(path):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(path, "x", encoding="utf-8", opener=lambda p, flags: os.open(p, flags, 0o600)) as stream:
        stream.write('{"preferences": {}, "tools": []}\n')
    print("Created an empty profile. Add preferences and tools, then run check.")


def show(topics, preferences, tools):
    selected = dict.fromkeys(topics)
    lines = [f"{topic}: {preferences[topic]}" for topic in selected if topic in preferences]
    for name, tool in tools.items():
        if selected.keys().isdisjoint(tool["topics"]):
            continue
        lines.append(f"- {name}: {tool['use']}")
        if "example" in tool:
            lines.append(f"  Example: {tool['example']}")
    print("\n".join(lines) or "No matching preferences or tools.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--profile", type=Path, help="explicit example or test file")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="create an empty profile without overwriting")
    commands.add_parser("check", help="report profile issues without printing values")
    query = commands.add_parser("show", help="show only the requested topics")
    query.add_argument("topics", nargs="+", metavar="TOPIC")
    args = parser.parse_args()
    path = args.profile
    if path is None:
        try:
            home = Path.home()
        except RuntimeError:
            parser.error("Set a home directory or use --profile PATH.")
        if not home.is_absolute():
            parser.error("Set an absolute home directory first.")
        path = home / ".config" / "thaliris-workstyle" / "profile.json"
    try:
        if args.command == "init":
            initialize(path)
            return 0
        data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=Object)
    except FileExistsError:
        print("Profile already exists. Edit it in place.", file=sys.stderr)
        return 1
    except FileNotFoundError:
        if args.command == "show":
            print("No profile. Continue with the task as given.")
            return 0
        print("Profile missing. Check the path or run init.", file=sys.stderr)
        return 1
    except OSError:
        print("Cannot access profile. Check the path and permissions.", file=sys.stderr)
        return 1
    except json.JSONDecodeError as error:
        print(f"Invalid JSON at line {error.lineno}, column {error.colno}.", file=sys.stderr)
        return 1
    except (ValueError, RecursionError):
        print("Invalid profile. Use UTF-8 and valid JSON.", file=sys.stderr)
        return 1

    preferences, tools, issues = validate(data)
    if args.command == "check":
        if issues:
            print(*issues, sep="\n", file=sys.stderr)
            return 1
        print("Profile is valid.")
    else:
        if issues:
            print("Profile has issues. Run check for details.", file=sys.stderr)
        show(args.topics, preferences, tools)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
