"""Check document structure and flag reading load. Run from a target checkout."""

import argparse
import json
import re
from pathlib import Path


def inspect_page(content):
    headings = []
    words = table_rows = code_lines = 0
    fence = None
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
        heading = re.match(r"^##\s+(.+?)\s*#*\s*$", line)
        if heading:
            headings.append(heading.group(1))
        if stripped.startswith("|") and not re.fullmatch(r"[| :\-]+", stripped):
            table_rows += 1
        visible = re.sub(r"\]\([^)]*\)", "]", line)
        words += len(re.findall(r"\b[\w]+(?:[-'][\w]+)*\b", visible))
    return headings, words, table_rows, code_lines, fence is not None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pages", nargs="+", metavar="TYPE=PATH")
    args = parser.parse_args()
    contracts = json.loads(Path(__file__).with_name("templates.json").read_text())
    failed = False
    for assignment in args.pages:
        kind, separator, path = assignment.partition("=")
        if not separator or kind not in contracts or not Path(path).is_file():
            parser.error(f"Unknown template or missing path: {assignment}")
        spec = contracts[kind]
        headings, words, rows, lines, unclosed = inspect_page(Path(path).read_text(encoding="utf-8"))
        valid = headings == spec["headings"] and not unclosed
        failed |= not valid
        limits = [(words, spec["words"], "words"), (rows, 25, "table rows"), (lines, 100, "fenced lines")]
        alerts = [f"{value}/{limit} {unit}" for value, limit, unit in limits if value > limit]
        print(f"{path}: structure={'PASS' if valid else 'FAIL'}; {words} words, {rows} table rows, {lines} fenced lines; "
              f"reading load={', '.join(alerts) or 'within budget'}")
        if not valid:
            print(f"  Expected H2s: {spec['headings']}; found {headings}; unclosed fence={unclosed}")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
