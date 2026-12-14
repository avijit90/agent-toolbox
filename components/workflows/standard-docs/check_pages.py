"""Check document structure and flag reading load. Run from a target checkout."""

import argparse
import json
import re
from pathlib import Path


def inspect_page(content):
    headings = []
    words = table_rows = code_lines = 0
    fence = None
    has_title = False
    for line in content.splitlines():
        stripped = line.lstrip()
        if fence:
            if re.fullmatch(re.escape(fence[0]) + "{" + str(len(fence)) + ",}", stripped.rstrip()):
                fence = None
            else:
                code_lines += 1
            continue
        opener = re.match(r"^(`{3,}|~{3,})", stripped)
        if opener:
            fence = opener.group(1)
            continue
        if re.match(r"^#\s+\S", line):
            has_title = True
        heading = re.match(r"^##\s+(.+?)\s*#*\s*$", line)
        if heading:
            headings.append(heading.group(1))
        if stripped.startswith("|") and not re.fullmatch(r"[| :\-]+", stripped):
            table_rows += 1
        visible = re.sub(r"\]\([^)]*\)", "]", line)
        words += len(re.findall(r"\b[\w]+(?:[-'][\w]+)*\b", visible))
    return headings, words, table_rows, code_lines, fence is not None, has_title


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pages", nargs="+", metavar="TYPE=PATH")
    args = parser.parse_args()
    contracts = json.loads(Path(__file__).with_name("templates.json").read_text())
    pages = []
    for assignment in args.pages:
        kind, separator, location = assignment.partition("=")
        path = Path(location)
        if kind == "architecture":
            if not separator or not location or not path.is_dir():
                parser.error("Use architecture=<directory containing INDEX.md, C3.md and C4.md>")
            pages.extend((spec, path / spec["file"]) for spec in contracts.values() if "file" in spec)
        elif separator and kind in contracts and "file" not in contracts[kind]:
            pages.append((contracts[kind], path))
        else:
            parser.error(f"Unknown template or missing path: {assignment}")

    failed = False
    for spec, path in pages:
        if not path.is_file():
            parser.error(f"Missing page: {path}")
        headings, words, rows, lines, unclosed, has_title = inspect_page(path.read_text(encoding="utf-8"))
        expected = spec.get("headings")
        valid = (expected is None or headings == expected) and not unclosed and has_title
        failed |= not valid
        limits = [(rows, 25, "table rows"), (lines, 100, "fenced lines")]
        alerts = [f"{value}/{limit} {unit}" for value, limit, unit in limits if value > limit]
        print(f"{path}: structure={'PASS' if valid else 'FAIL'}; {words} words, {rows} table rows, {lines} fenced lines; "
              f"reading load={', '.join(alerts) or 'within budget'}")
        if expected is None:
            print(f"  Review {spec['format']} content and navigation using the workflow.")
        if expected is not None and headings != expected:
            print(f"  Expected H2s: {expected}; found {headings}")
        if not has_title:
            print("  Missing Markdown page title")
        if unclosed:
            print("  Unclosed code fence")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
