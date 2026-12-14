#!/usr/bin/env python3
"""Resolve the independent Git checkouts that a workspace repo connects.

A workspace commits ``.workspace/repos.json`` (portable defaults) and ignores
``.workspace/local.json`` (machine-local overrides). For each repo this script
picks the override when one is recorded, otherwise the manifest's
workspace-relative fallback path, and validates the checkout through Git: it
must be the root of a work tree (a linked ``git worktree`` counts) and one of
its remotes must match the recorded clone URL. Equivalent SSH, HTTPS, and
scp-style remotes are the same identity, and a fork is accepted when its
``upstream`` (or any other) remote matches. A repo recorded without a clone
URL is validated by its Git root, and by ``root_commit`` when recorded.

The script only reads checkouts. It never switches branches, never edits the
committed manifest, and clones only when asked to.

Commands (``status`` is the default):
    status [--repo ID]...        report every repo (or the selected ones)
    path ID                      print one resolved checkout path
    override ID PATH             validate PATH, then record it (made absolute) in .workspace/local.json
    unset-override ID            remove one recorded override
    clone (ID... | --missing)    clone missing repos into their fallback paths

Options for every command: ``--workspace DIR`` (default: the workspace that
contains this script, else the current directory) and ``--json``.

Exit codes:
    0  every selected repo resolved
    1  a repo is missing (nothing else is wrong)
    2  usage error, or an invalid manifest or override file
    3  a checkout needs correction: stale override, identity mismatch, or a
       path that is not a Git checkout root (also: an override or clone that
       was refused)

Python 3.8+, standard library only, so it runs from a fresh clone.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

SCHEMA = 1
MANIFEST = ".workspace/repos.json"
LOCAL = ".workspace/local.json"
LEGACY_METADATA = ("workspace.repos.json", "workspace.local.json", ".workspace-scaffold.json")
COMMAND = ""  # Set by main to this package and the selected workspace, for runnable fixes.

EXIT_OK = 0
EXIT_MISSING = 1
EXIT_USAGE = 2
EXIT_PROBLEM = 3

RESOLVED = "resolved"
MISSING = "missing"
STALE = "stale-override"
MISMATCH = "identity-mismatch"
NOT_CHECKOUT = "not-a-checkout"
STATUSES = (RESOLVED, MISSING, STALE, MISMATCH, NOT_CHECKOUT)
PROBLEMS = {STALE, MISMATCH, NOT_CHECKOUT}

ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
SCP_RE = re.compile(r"^(?:[^@/\s]+@)?(?P<host>\[[^\]\s]+\]|[^:/\s\[\]]+):(?P<path>[^\s]+)$")
SCHEME_RE = re.compile(r"^(?P<scheme>[A-Za-z][A-Za-z0-9+.-]*)://(?P<rest>.*)$")
WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/]")
# Forges that treat repo paths case-insensitively; elsewhere `Team/App` and
# `team/app` can be two repos, so only the host is case-folded.
CASE_INSENSITIVE_HOSTS = {"github.com", "gitlab.com", "bitbucket.org", "dev.azure.com", "ssh.dev.azure.com"}
DEFAULT_PORTS = {"ssh": "22", "git": "9418", "http": "80", "https": "443"}

# Variables that would redirect `git -C <path>` to another repository.
GIT_ENV_DROP = (
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_PREFIX",
    "GIT_NAMESPACE", "GIT_CEILING_DIRECTORIES", "GIT_DISCOVERY_ACROSS_FILESYSTEM",
)


class WorkspaceError(Exception):
    """Invalid input; maps to exit code 2."""


# --------------------------------------------------------------------------
# Remote identity


def _strip_repo_suffix(path: str) -> str:
    path = path.strip().rstrip("/")
    if path.endswith("/.git"):
        path = path[: -len("/.git")]
    if path.endswith(".git"):
        path = path[: -len(".git")]
    return path.rstrip("/")


def _local_identity(path: str, base: Path | None) -> str:
    expanded = Path(os.path.expanduser(path))
    if not expanded.is_absolute():
        expanded = (base or Path.cwd()) / expanded
    return "file:" + os.path.normcase(_strip_repo_suffix(os.path.realpath(str(expanded))))


def _host_identity(host: str, path: str) -> str:
    host = host.casefold()
    path = re.split(r"[?#]", path, maxsplit=1)[0]
    path = re.sub(r"/+", "/", _strip_repo_suffix(path).strip("/"))
    # Azure DevOps spells one repo differently over SSH and HTTPS.
    if host == "ssh.dev.azure.com" and path.startswith("v3/"):
        host, path = "dev.azure.com", path[len("v3/"):]
    if host == "dev.azure.com":
        path = path.replace("/_git/", "/")
    if host in CASE_INSENSITIVE_HOSTS or host.endswith(".visualstudio.com"):
        path = path.casefold()
    return f"{host}/{path}"


def remote_key(url: str, base: Path | None = None) -> tuple[str, str, str]:
    """(identity, scheme, port) for a remote URL; scheme and port are "" for local paths."""
    url = url.strip()
    if not url:
        return "", "", ""
    match = SCHEME_RE.match(url)
    if match:
        scheme, rest = match.group("scheme").lower(), match.group("rest")
        if scheme == "file":
            return _local_identity(rest or "/", base), "", ""
        authority, _, path = rest.partition("/")
        host = authority.rsplit("@", 1)[-1]
        if host.startswith("["):
            host, _, port = host.partition("]")
            host, port = host + "]", port[1:] if port.startswith(":") else ""
        else:
            host, _, port = host.partition(":")
        scheme = "ssh" if scheme in {"ssh", "git+ssh", "ssh+git"} else scheme
        return _host_identity(host, path), scheme, port or DEFAULT_PORTS.get(scheme, "")
    if url.startswith(("/", "./", "../", "~")) or WINDOWS_DRIVE_RE.match(url) or "\\" in url:
        return _local_identity(url, base), "", ""
    match = SCP_RE.match(url)
    if match:
        return _host_identity(match.group("host"), match.group("path")), "ssh", DEFAULT_PORTS["ssh"]
    return _local_identity(url, base), "", ""


def normalize_remote(url: str, base: Path | None = None) -> str:
    """Canonical identity for a Git remote URL, comparable across transports.

    ``git@host:org/repo.git``, ``ssh://git@host:22/org/repo``, and
    ``https://user@host/org/repo/`` all become ``host/org/repo``. The host is
    case-folded; the path only on forges that ignore its case. Local paths
    and ``file://`` URLs become ``file:<real path>``; relative ones resolve
    from ``base``.
    """
    return remote_key(url, base)[0]


def same_remote(url: str, base: Path | None, expected: str, expected_base: Path | None) -> bool:
    """Equal identities; within one scheme a non-default port must match too."""
    identity, scheme, port = remote_key(url, base)
    want, want_scheme, want_port = remote_key(expected, expected_base)
    if not identity or identity != want:
        return False
    return not (scheme and scheme == want_scheme and port != want_port)


# --------------------------------------------------------------------------
# Git


def _git_env() -> dict[str, str]:
    env = {key: value for key, value in os.environ.items() if key not in GIT_ENV_DROP}
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["LC_ALL"] = "C"
    return env


def git(path: Path, *args: str) -> tuple[int, str, str]:
    try:
        completed = subprocess.run(
            ["git", "-C", str(path), *args],
            capture_output=True, text=True, env=_git_env(), check=False,
        )
    except FileNotFoundError as exc:
        raise WorkspaceError("git is not installed or not on PATH") from exc
    return completed.returncode, completed.stdout.strip(), completed.stderr.strip()


def remotes(path: Path) -> list[tuple[str, list[str]]]:
    """(name, urls) pairs, ordered origin, upstream, then by name.

    Each remote lists its effective URLs (``insteadOf`` rewrites applied) and
    then the raw configured ones, so either form can match the manifest.
    """
    code, out, _ = git(path, "remote")
    found: list[tuple[str, list[str]]] = []
    for name in (out.splitlines() if code == 0 else []):
        name = name.strip()
        urls: list[str] = []
        for args in (("remote", "get-url", "--all", name), ("config", "--get-all", f"remote.{name}.url")):
            code, listed, _ = git(path, *args)
            if code == 0:
                urls += [url.strip() for url in listed.splitlines() if url.strip() and url.strip() not in urls]
        if urls:
            found.append((name, urls))
    rank = {"origin": 0, "upstream": 1}
    return sorted(found, key=lambda item: (rank.get(item[0], 2), item[0]))


# --------------------------------------------------------------------------
# Manifest and overrides


def _load_json(path: Path, label: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise WorkspaceError(f"{label} is not valid JSON: {exc}") from exc
    except OSError as exc:
        raise WorkspaceError(f"cannot read {label}: {exc}") from exc


def _is_portable_relative(value: str) -> bool:
    return bool(value) and not (
        value.startswith(("/", "~", "\\")) or WINDOWS_DRIVE_RE.match(value)
    )


def machine_local_url(value: str) -> bool:
    """An absolute, ``~``, or ``file://`` clone URL: valid on one machine only."""
    value = value.strip()
    return value.lower().startswith("file:") or not _is_portable_relative(value)


def load_manifest(workspace: Path) -> list[dict]:
    directory = workspace / ".workspace"
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        raise WorkspaceError(".workspace must be a directory inside the workspace, not a symlink or file")
    legacy = [name for name in LEGACY_METADATA if os.path.lexists(workspace / name)]
    if legacy:
        raise WorkspaceError("legacy workspace metadata found: " + ", ".join(legacy) +
                             "; use the packaged scaffold's migrate command before resolution; local overrides are never silently ignored")
    path = workspace / MANIFEST
    if not path.is_file():
        raise WorkspaceError(f"no {MANIFEST} in {workspace}; pass --workspace or run from the workspace root")
    data = _load_json(path, MANIFEST)
    problems: list[str] = []
    if not isinstance(data, dict):
        raise WorkspaceError(f"{MANIFEST} must be a JSON object")
    if data.get("schema") != SCHEMA:
        problems.append(f"schema must be {SCHEMA}")
    repos = data.get("repos")
    if not isinstance(repos, list):
        raise WorkspaceError(f"{MANIFEST}: repos must be a list")
    seen: set[str] = set()
    for index, repo in enumerate(repos):
        where = f"repos[{index}]"
        if not isinstance(repo, dict):
            problems.append(f"{where} must be an object")
            continue
        repo_id = repo.get("id")
        if not isinstance(repo_id, str) or not ID_RE.match(repo_id):
            problems.append(f"{where}.id must match {ID_RE.pattern}")
        elif repo_id in seen:
            problems.append(f"duplicate repo id {repo_id!r}")
        else:
            seen.add(repo_id)
            where = repo_id
        if not isinstance(repo.get("purpose"), str) or not repo["purpose"].strip():
            problems.append(f"{where}: purpose must be a non-empty string")
        fallback = repo.get("path")
        if not isinstance(fallback, str) or not _is_portable_relative(fallback):
            problems.append(f"{where}: path must be a workspace-relative path (absolute and ~ paths belong in {LOCAL})")
        if "clone_url" in repo and (not isinstance(repo["clone_url"], str) or not repo["clone_url"].strip()):
            problems.append(f"{where}: clone_url must be a non-empty string when present")
        instructions = repo.get("instructions")
        if not isinstance(instructions, list) or not all(
            isinstance(item, str) and _is_portable_relative(item) for item in instructions
        ):
            problems.append(f"{where}: instructions must be a list of repo-relative file names")
        root_commit = repo.get("root_commit")
        if root_commit is not None and (not isinstance(root_commit, str) or not re.fullmatch(r"[0-9a-f]{7,64}", root_commit)):
            problems.append(f"{where}: root_commit must be a lowercase hex commit id")
    if problems:
        raise WorkspaceError(f"{MANIFEST} is invalid: " + "; ".join(problems))
    return repos


def load_local(workspace: Path) -> dict:
    path = workspace / LOCAL
    if not path.exists():
        return {"schema": SCHEMA, "repos": {}}
    data = _load_json(path, LOCAL)
    if not isinstance(data, dict) or not isinstance(data.get("repos", {}), dict):
        raise WorkspaceError(f'{LOCAL} must be an object like {{"schema": 1, "repos": {{"ID": {{"path": "..."}}}}}}')
    data.setdefault("repos", {})
    for repo_id, entry in data["repos"].items():
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str) or not entry["path"].strip():
            raise WorkspaceError(f"{LOCAL}: repos.{repo_id}.path must be a non-empty string")
    return data


def write_local(workspace: Path, data: dict) -> None:
    data = dict(data)
    data["schema"] = SCHEMA
    text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    # Write through a symlinked local file, and keep the file's mode.
    target = Path(os.path.realpath(str(workspace / LOCAL)))
    target.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(target.stat().st_mode) if target.exists() else 0o644
    handle, temp = tempfile.mkstemp(prefix=".workspace.local.", dir=str(target.parent))
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.chmod(temp, mode)
        os.replace(temp, target)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def _absolute(value: str, workspace: Path) -> Path:
    path = Path(os.path.expanduser(value))
    if not path.is_absolute():
        path = workspace / path
    return Path(os.path.normpath(str(path)))


# --------------------------------------------------------------------------
# Resolution


def inspect_checkout(path: Path, repo: dict, workspace: Path) -> dict:
    """Validate one candidate path; returns status, detail, and Git facts."""
    if not path.exists():
        return {"status": MISSING, "detail": f"{path} does not exist"}
    if not path.is_dir():
        return {"status": NOT_CHECKOUT, "detail": f"{path} is not a directory"}
    code, top, _ = git(path, "rev-parse", "--show-toplevel")
    if code != 0 or not top:
        return {"status": NOT_CHECKOUT, "detail": f"{path} is not inside a Git work tree"}
    if os.path.realpath(top) != os.path.realpath(str(path)):
        return {"status": NOT_CHECKOUT, "detail": f"{path} is inside the Git checkout at {top}, not its root"}

    result: dict = {"status": RESOLVED, "detail": ""}
    _, git_dir, _ = git(path, "rev-parse", "--absolute-git-dir")
    _, common_dir, _ = git(path, "rev-parse", "--git-common-dir")
    if common_dir and not os.path.isabs(common_dir):
        common_dir = os.path.join(str(path), common_dir)
    result["worktree"] = bool(git_dir and common_dir) and os.path.realpath(git_dir) != os.path.realpath(common_dir)
    code, branch, _ = git(path, "symbolic-ref", "--short", "-q", "HEAD")
    result["branch"] = branch if code == 0 and branch else "(detached)"

    clone_url = repo.get("clone_url")
    if clone_url:
        found = remotes(path)
        matched = next(
            (name for name, urls in found if any(same_remote(url, path, clone_url, workspace) for url in urls)), None
        )
        if matched is None:
            listed = ", ".join(f"{name}={urls[0]}" for name, urls in found) or "no remotes"
            return {
                "status": MISMATCH,
                "detail": f"no remote of {path} matches {clone_url} ({listed})",
                "branch": result["branch"],
                "worktree": result["worktree"],
            }
        result["identity"] = f"remote {matched}" + (" (fork)" if matched != "origin" else "")
    else:
        result["identity"] = "git root (no clone_url recorded)"

    root_commit = repo.get("root_commit")
    if root_commit:
        code, out, _ = git(path, "rev-list", "--max-parents=0", "HEAD")
        roots = out.split() if code == 0 else []
        _, shallow, _ = git(path, "rev-parse", "--is-shallow-repository")
        if any(root.startswith(root_commit) for root in roots):
            result["identity"] += f", root commit {root_commit[:12]}"
        elif shallow == "true" and git(path, "cat-file", "-e", f"{root_commit}^{{commit}}")[0] == 0:
            result["identity"] += f", root commit {root_commit[:12]}"
        elif shallow == "true":
            # A shallow clone stops before the root, so its absence proves nothing.
            result["identity"] += ", root commit not checked (shallow clone)"
            result["warning"] = f"shallow clone: root commit {root_commit} is outside the fetched history, so it was not checked"
        else:
            return {
                "status": MISMATCH,
                "detail": f"{path} does not descend from root commit {root_commit}",
                "branch": result["branch"],
                "worktree": result["worktree"],
            }

    instructions = repo.get("instructions", [])
    result["instructions"] = {
        "present": [name for name in instructions if (path / name).is_file()],
        "missing": [name for name in instructions if not (path / name).is_file()],
    }
    return result


def resolve_repo(repo: dict, workspace: Path, local: dict) -> dict:
    repo_id = repo["id"]
    override = local["repos"].get(repo_id)
    default_path = _absolute(repo["path"], workspace)
    entry: dict = {
        "id": repo_id,
        "source": "override" if override else "default",
        "configured_path": override["path"] if override else repo["path"],
    }
    candidate = _absolute(override["path"], workspace) if override else default_path
    entry["checked_path"] = str(candidate)
    found = inspect_checkout(candidate, repo, workspace)
    status = found["status"]
    if override and status in {MISSING, NOT_CHECKOUT}:
        status = STALE
    entry["status"] = status
    entry["path"] = str(candidate) if status == RESOLVED else None
    for key in ("branch", "worktree", "identity", "instructions", "warning"):
        if key in found:
            entry[key] = found[key]
    entry["detail"] = found["detail"]
    entry["fix"] = _fix(repo, status, override is not None, workspace, local)
    return entry


def _fix(repo: dict, status: str, has_override: bool, workspace: Path, local: dict) -> str:
    repo_id = repo["id"]
    if status == RESOLVED:
        return ""
    if status == MISSING:
        if repo.get("clone_url"):
            return f"clone it with `{COMMAND} clone {repo_id}`, or record an existing checkout with `{COMMAND} override {repo_id} PATH`"
        return f"no clone_url is recorded; record its local checkout with `{COMMAND} override {repo_id} PATH`"
    if status == STALE:
        default = inspect_checkout(_absolute(repo["path"], workspace), repo, workspace)
        tail = (
            f", or drop it with `{COMMAND} unset-override {repo_id}` (the default {repo['path']} resolves)"
            if default["status"] == RESOLVED else ""
        )
        return f"point the override at the intended checkout with `{COMMAND} override {repo_id} PATH`{tail}"
    if status == MISMATCH:
        where = "override" if has_override else "default path"
        return (
            f"the {where} holds a different repo: point `{COMMAND} override {repo_id} PATH` at the intended checkout, "
            f"or correct the checkout's remote or the manifest's identity"
        )
    return f"move that directory aside, or record the real checkout with `{COMMAND} override {repo_id} PATH`"


def summarize(entries: list[dict]) -> dict[str, int]:
    return {status.replace("-", "_"): sum(1 for e in entries if e["status"] == status) for status in STATUSES}


def exit_code_for(entries: list[dict]) -> int:
    statuses = {e["status"] for e in entries}
    if statuses & PROBLEMS:
        return EXIT_PROBLEM
    if MISSING in statuses:
        return EXIT_MISSING
    return EXIT_OK


def resolve_all(workspace: Path, only: list[str] | None = None) -> tuple[list[dict], list[str]]:
    repos = load_manifest(workspace)
    local = load_local(workspace)
    known = [repo["id"] for repo in repos]
    unknown = sorted(set(only or []) - set(known))
    if unknown:
        raise WorkspaceError(f"unknown repo id(s): {', '.join(unknown)}; known: {', '.join(known)}")
    warnings = [
        f"{LOCAL} has an override for {repo_id!r}, which is not in {MANIFEST}; it is ignored"
        for repo_id in sorted(local["repos"]) if repo_id not in known
    ]
    selected = [repo for repo in repos if not only or repo["id"] in only]
    for repo in selected:
        if repo.get("clone_url") and machine_local_url(repo["clone_url"]):
            warnings.append(
                f"{repo['id']}: clone_url {repo['clone_url']} is a machine-specific local path; commit a remote URL "
                f"or a workspace-relative path, and record this checkout with `{COMMAND} override {repo['id']} PATH`"
            )
    entries = [resolve_repo(repo, workspace, local) for repo in selected]
    for entry in entries:
        if entry.get("warning"):
            warnings.append(f"{entry['id']}: {entry['warning']}")
        missing = entry.get("instructions", {}).get("missing", [])
        if missing:
            warnings.append(f"{entry['id']}: instruction file(s) listed in {MANIFEST} are absent: {', '.join(missing)}")
    return entries, warnings


# --------------------------------------------------------------------------
# Output


def report(workspace: Path, entries: list[dict], warnings: list[str], as_json: bool,
           action: dict | None = None, code: int | None = None) -> int:
    code = exit_code_for(entries) if code is None else code
    if as_json:
        payload = {
            "schema": SCHEMA,
            "workspace": str(workspace),
            "exit_code": code,
            "summary": summarize(entries),
            "repos": entries,
            "warnings": warnings,
        }
        if action is not None:
            payload["action"] = action
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return code

    print(f"workspace: {workspace}")
    if action is not None:
        print(action["message"])
    width_id = max([len(e["id"]) for e in entries] + [2])
    width_status = max([len(e["status"]) for e in entries] + [6])
    for entry in entries:
        if entry["status"] == RESOLVED:
            where = f"{entry['path']} ({entry['source']}; {entry['identity']}; branch {entry['branch']}"
            where += "; worktree)" if entry.get("worktree") else ")"
        else:
            where = entry["detail"]
        print(f"  {entry['id']:<{width_id}}  {entry['status']:<{width_status}}  {where}")
        if entry["fix"]:
            print(f"  {'':<{width_id}}  {'':<{width_status}}  fix: {entry['fix']}")
    for warning in warnings:
        print(f"warning: {warning}")
    counts = summarize(entries)
    print(
        "summary: "
        + ", ".join(f"{counts[s.replace('-', '_')]} {s}" for s in STATUSES)
        + f" (exit {code})"
    )
    return code


# --------------------------------------------------------------------------
# Commands


def cmd_status(workspace: Path, args) -> int:
    entries, warnings = resolve_all(workspace, args.repo or None)
    return report(workspace, entries, warnings, args.json)


def cmd_path(workspace: Path, args) -> int:
    entries, _ = resolve_all(workspace, [args.id])
    entry = entries[0]
    if args.json:
        print(json.dumps(entry, indent=2, ensure_ascii=False))
    elif entry["status"] == RESOLVED:
        print(entry["path"])
    else:
        print(f"{entry['id']}: {entry['status']}: {entry['detail']}; {entry['fix']}", file=sys.stderr)
    return exit_code_for(entries)


def cmd_override(workspace: Path, args) -> int:
    repos = {repo["id"]: repo for repo in load_manifest(workspace)}
    if args.id not in repos:
        raise WorkspaceError(f"unknown repo id {args.id!r}; known: {', '.join(repos)}")
    local = load_local(workspace)
    path = Path(os.path.normpath(os.path.abspath(os.path.expanduser(args.path))))
    found = inspect_checkout(path, repos[args.id], workspace)
    if found["status"] != RESOLVED:
        message = f"refused: {args.id} override not recorded: {found['detail']}"
        entries, warnings = resolve_all(workspace, [args.id])
        return report(workspace, entries, warnings, args.json,
                      {"command": "override", "recorded": False, "message": message}, EXIT_PROBLEM)
    entry = dict(local["repos"].get(args.id, {}))
    entry["path"] = str(path)
    local["repos"][args.id] = entry
    write_local(workspace, local)
    entries, warnings = resolve_all(workspace, [args.id])
    report(workspace, entries, warnings, args.json, {
        "command": "override", "recorded": True, "message": f"recorded override for {args.id} in {LOCAL}",
    })
    return exit_code_for(entries)


def cmd_unset_override(workspace: Path, args) -> int:
    repos = {repo["id"] for repo in load_manifest(workspace)}
    local = load_local(workspace)
    if args.id not in repos and args.id not in local["repos"]:
        raise WorkspaceError(f"unknown repo id {args.id!r}")
    removed = local["repos"].pop(args.id, None) is not None
    if removed:
        write_local(workspace, local)
    message = f"removed override for {args.id}" if removed else f"no override recorded for {args.id}"
    action = {"command": "unset-override", "removed": removed, "message": message}
    if args.id not in repos:
        return report(workspace, [], [f"{args.id!r} is not in {MANIFEST}"], args.json, action)
    entries, warnings = resolve_all(workspace, [args.id])
    return report(workspace, entries, warnings, args.json, action)


def cmd_clone(workspace: Path, args) -> int:
    repos = load_manifest(workspace)
    local = load_local(workspace)
    known = [repo["id"] for repo in repos]
    if not args.ids and not args.missing:
        raise WorkspaceError("name the repo id(s) to clone, or pass --missing")
    unknown = sorted(set(args.ids) - set(known))
    if unknown:
        raise WorkspaceError(f"unknown repo id(s): {', '.join(unknown)}")
    selected = [repo for repo in repos if repo["id"] in args.ids or (args.missing and not args.ids)]
    messages: list[str] = []
    refused = False
    for repo in selected:
        entry = resolve_repo(repo, workspace, local)
        if entry["status"] == RESOLVED:
            if repo["id"] in args.ids:
                messages.append(f"{repo['id']}: already present at {entry['path']}")
            continue
        if entry["status"] != MISSING:
            refused = True
            messages.append(f"{repo['id']}: not cloned, {entry['status']}: {entry['detail']}")
            continue
        if not repo.get("clone_url"):
            messages.append(f"{repo['id']}: not cloned, no clone_url recorded")
            continue
        target = _absolute(repo["path"], workspace)
        url = repo["clone_url"]
        if normalize_remote(url, workspace).startswith("file:") and not SCHEME_RE.match(url):
            url = str(_absolute(url, workspace))
        code, _, err = git(workspace, "clone", "--quiet", "--", url, str(target))
        if code != 0:
            refused = True
            messages.append(f"{repo['id']}: git clone failed: {_clone_error(err)}")
        else:
            messages.append(f"{repo['id']}: cloned {repo['clone_url']} into {repo['path']}")
    entries, warnings = resolve_all(workspace, [repo["id"] for repo in selected] or None)
    return report(workspace, entries, warnings, args.json, {
        "command": "clone", "message": "\n".join(messages) or "nothing to clone",
    }, EXIT_PROBLEM if refused else None)


def _clone_error(stderr: str) -> str:
    lines = [line.strip() for line in stderr.splitlines() if line.strip()]
    fatal = [line for line in lines if line.startswith(("fatal:", "error:"))]
    return " ".join(fatal or lines) or "unknown error"


def default_workspace() -> Path:
    candidate = Path(__file__).resolve().parent.parent
    if (candidate / MANIFEST).is_file():
        return candidate
    return Path.cwd()


def build_parser() -> argparse.ArgumentParser:
    def common(target: argparse.ArgumentParser, suppress: bool) -> None:
        default_ws = argparse.SUPPRESS if suppress else None
        default_json = argparse.SUPPRESS if suppress else False
        target.add_argument("--workspace", type=Path, default=default_ws, help="workspace repo root")
        target.add_argument("--json", action="store_true", default=default_json, help="machine-readable output")

    parser = argparse.ArgumentParser(
        description="Resolve and validate the independent checkouts a workspace repo connects.",
        epilog="Exit codes: 0 resolved, 1 missing, 2 usage or invalid files, 3 needs correction.",
    )
    common(parser, suppress=False)
    parser.add_argument("--repo", action="append", default=[], metavar="ID", help="limit status to these repos")
    sub = parser.add_subparsers(dest="command")

    status = sub.add_parser("status", help="report every repo (default)")
    common(status, suppress=True)
    status.add_argument("--repo", action="append", default=argparse.SUPPRESS, metavar="ID")

    path = sub.add_parser("path", help="print one resolved checkout path")
    common(path, suppress=True)
    path.add_argument("id")

    override = sub.add_parser("override", help="validate and record a machine-local checkout path")
    common(override, suppress=True)
    override.add_argument("id")
    override.add_argument("path")

    unset = sub.add_parser("unset-override", help="remove one recorded override")
    common(unset, suppress=True)
    unset.add_argument("id")

    clone = sub.add_parser("clone", help="clone missing repos into their fallback paths")
    common(clone, suppress=True)
    clone.add_argument("ids", nargs="*", metavar="ID")
    clone.add_argument("--missing", action="store_true", help="clone every missing repo that has a clone_url")
    return parser


def main(argv: list[str] | None = None) -> int:
    global COMMAND
    parser = build_parser()
    args = parser.parse_args(argv)
    workspace = (args.workspace or default_workspace()).expanduser()
    workspace = Path(os.path.normpath(os.path.abspath(str(workspace))))
    COMMAND = " ".join(shlex.quote(part) for part in (
        sys.executable, str(Path(__file__).resolve()), "--workspace", str(workspace),
    ))
    handlers = {
        None: cmd_status, "status": cmd_status, "path": cmd_path, "override": cmd_override,
        "unset-override": cmd_unset_override, "clone": cmd_clone,
    }
    try:
        return handlers[args.command](workspace, args)
    except WorkspaceError as exc:
        if getattr(args, "json", False):
            print(json.dumps({"schema": SCHEMA, "workspace": str(workspace), "exit_code": EXIT_USAGE, "error": str(exc)}, indent=2))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
