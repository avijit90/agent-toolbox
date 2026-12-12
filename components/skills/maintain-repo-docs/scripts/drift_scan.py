#!/usr/bin/env python3
"""Find docs that a range of commits may have made stale.

Maps each change in <base>..<head> to the doc lines it touches:

- stale-path (critical): a doc mentions a file the range deleted or renamed;
- removed-command (critical): a doc mentions a package script or make target
  the range removed;
- changed-reference (review): a doc describes a file the range modified, so
  its claims about that file need re-reading;
- undocumented-command (minor): the range added a package script or make
  target no doc mentions;
- undocumented-env (minor): the range added a variable to .env.example that
  AGENTS.md and README.md don't mention.

It reports candidates, not verdicts: the skill reads each diff to decide.

Usage:
    drift_scan.py <repo> [--base REF] [--head REF] [--json]

Default range: from the merge-base with the default branch to HEAD; when HEAD
is on the default branch (after a merge), the last commit (HEAD~1..HEAD).
Exit status: 0 on success, 2 on bad usage or git errors.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from slop_scan import docs_in_scope  # noqa: E402

JS_RUNNERS = r"(?:npm run|pnpm run|yarn run|bun run|pnpm|yarn)"


class GitError(RuntimeError):
    pass


@dataclass
class Finding:
    kind: str
    severity: str
    doc: str
    line: int
    detail: str
    suggestion: str = ""


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise GitError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def show(repo: Path, ref: str, path: str) -> str | None:
    try:
        return git(repo, "show", f"{ref}:{path}")
    except GitError:
        return None


def default_range(repo: Path) -> tuple[str, str]:
    head = git(repo, "rev-parse", "HEAD").strip()
    for candidate in ("origin/HEAD", "main", "master", "origin/main", "origin/master"):
        try:
            default = git(repo, "rev-parse", "--verify", "--quiet", candidate).strip()
        except GitError:
            continue
        if not default:
            continue
        base = git(repo, "merge-base", "HEAD", default).strip()
        if base != head:
            return base, "HEAD"
        break
    return "HEAD~1", "HEAD"


def changes(repo: Path, base: str, head: str) -> list[tuple[str, str, str | None]]:
    """(status, path, new_path) for each changed file, renames detected."""
    out = []
    for line in git(repo, "diff", "--name-status", "-M", f"{base}..{head}").splitlines():
        parts = line.split("\t")
        status = parts[0][0]
        if status == "R":
            out.append(("R", parts[1], parts[2]))
        else:
            out.append((status, parts[1], None))
    return out


def scripts_at(repo: Path, ref: str) -> set[str]:
    text = show(repo, ref, "package.json")
    if not text:
        return set()
    try:
        return set((json.loads(text).get("scripts") or {}).keys())
    except json.JSONDecodeError:
        return set()


def make_targets_at(repo: Path, ref: str) -> set[str]:
    text = show(repo, ref, "Makefile") or ""
    return set(re.findall(r"^([A-Za-z0-9_.-]+):(?!=)", text, re.M)) - {".PHONY"}


def env_vars_at(repo: Path, ref: str) -> set[str]:
    text = show(repo, ref, ".env.example") or ""
    return set(re.findall(r"^([A-Z][A-Z0-9_]*)=", text, re.M))


def doc_lines(repo: Path):
    for path in docs_in_scope(repo):
        rel = str(path.relative_to(repo))
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            yield rel, number, line


def mentions_path(line: str, path: str) -> bool:
    return re.search(rf"(?<![A-Za-z0-9_./-]){re.escape(path)}(?![A-Za-z0-9_/-])", line) is not None


def scan(repo: Path, base: str, head: str) -> dict:
    changed = changes(repo, base, head)
    lines = list(doc_lines(repo))
    findings: list[Finding] = []

    gone = {old: new for status, old, new in changed if status in {"D", "R"}}
    modified = {path for status, path, _ in changed if status == "M"}
    for doc, number, line in lines:
        for old, new in gone.items():
            if mentions_path(line, old):
                findings.append(Finding("stale-path", "critical", doc, number,
                                        f"mentions `{old}`, which this range {'renamed' if new else 'deleted'}",
                                        f"now `{new}`" if new else ""))
        for path in modified:
            if mentions_path(line, path):
                findings.append(Finding("changed-reference", "review", doc, number,
                                        f"describes `{path}`, which this range modified"))

    old_scripts, new_scripts = scripts_at(repo, base), scripts_at(repo, head)
    old_targets, new_targets = make_targets_at(repo, base), make_targets_at(repo, head)
    # A command appears inline (`pnpm worker`) or as a line in a fenced block (pnpm worker).
    start = r"(?:`|^\s*(?:\$\s*)?)"
    removed = [(s, rf"{start}{JS_RUNNERS}\s+{re.escape(s)}(?![A-Za-z0-9:_-])") for s in sorted(old_scripts - new_scripts)]
    removed += [(t, rf"{start}make\s+{re.escape(t)}(?![A-Za-z0-9_-])") for t in sorted(old_targets - new_targets)]
    added_commands = sorted((new_scripts - old_scripts) | (new_targets - old_targets))
    for name, pattern in removed:
        for doc, number, line in lines:
            if re.search(pattern, line):
                findings.append(Finding("removed-command", "critical", doc, number,
                                        f"uses `{name}`, which this range removed",
                                        f"added in this range: {', '.join(added_commands)}" if added_commands else ""))
    corpus = "\n".join(line for _, _, line in lines)
    for name in added_commands:
        if not re.search(rf"(?<![A-Za-z0-9:_-]){re.escape(name)}(?![A-Za-z0-9:_-])", corpus):
            findings.append(Finding("undocumented-command", "minor", "AGENTS.md", 0,
                                    f"`{name}` was added in this range and no doc mentions it"))

    agent_docs = "\n".join(line for doc, _, line in lines if doc in {"AGENTS.md", "README.md"})
    for var in sorted(env_vars_at(repo, head) - env_vars_at(repo, base)):
        if var not in agent_docs:
            findings.append(Finding("undocumented-env", "minor", "AGENTS.md", 0,
                                    f"`{var}` was added to .env.example and AGENTS.md/README.md don't mention it"))

    rank = {"critical": 0, "review": 1, "minor": 2}
    findings.sort(key=lambda f: (rank[f.severity], f.doc, f.line))
    return {
        "base": git(repo, "rev-parse", "--short", base).strip(),
        "head": git(repo, "rev-parse", "--short", head).strip(),
        "changed": [{"status": s, "path": p, "new_path": n} for s, p, n in changed],
        "findings": [asdict(f) for f in findings],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repo")
    parser.add_argument("--base")
    parser.add_argument("--head", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    repo = Path(args.repo)
    if not repo.is_dir():
        print(f"not a directory: {repo}", file=sys.stderr)
        return 2
    try:
        base, head = default_range(repo) if not args.base else (args.base, args.head or "HEAD")
        if args.head:
            head = args.head
        result = scan(repo, base, head)
    except GitError as exc:
        print(f"git error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"range {result['base']}..{result['head']}: {len(result['changed'])} changed file(s)")
        for f in result["findings"]:
            where = f"{f['doc']}:{f['line']}" if f["line"] else f["doc"]
            hint = f" ({f['suggestion']})" if f["suggestion"] else ""
            print(f"[{f['severity']:8}] {f['kind']:20} {where}: {f['detail']}{hint}")
        print(f"{len(result['findings'])} finding(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
