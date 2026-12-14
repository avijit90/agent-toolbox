#!/usr/bin/env python3
"""Generate a workspace repo from project facts, and update one safely later.

Every run renders the workspace files from ``assets/templates/`` and the facts
JSON (see ``references/scaffold-facts.md``), then decides per file:

  create     the file is missing                      -> written
  update     generated earlier, untouched, now stale  -> rewritten
  merge      .gitignore / .workspace/repos.json gaps   -> missing lines or repos appended
  unchanged  already matches                          -> nothing
  preserve   exists but was never generated (user-owned) -> nothing
  customized generated earlier, edited since, generator output unchanged -> nothing
  conflict   generated earlier, edited since, generator output changed   -> nothing, reported
  deleted    generated earlier, removed since         -> nothing (``--include-deleted`` restores)
  orphaned   generated earlier, no longer produced    -> nothing, reported (dropped
             from the record once removed; --adopt keeps it as user-owned)
  overwrite / resolve / adopt   explicit conflict resolutions (see flags)

The committed record ``.workspace/scaffold.json`` stores the template version,
the resolved layout, the facts, and a content hash per generated file. It is
how a later run tells an untouched generated file from a customized one. No
timestamps are recorded, so a rerun with the same inputs is byte-identical.

Commands:
    create     --workspace DIR --facts FILE         new workspace; refuses existing content
    plan       --workspace DIR [--facts FILE]       dry run: report what apply would do
    apply      --workspace DIR [--facts FILE]       fill gaps, refresh untouched files
    inventory  --workspace DIR                      classify the existing layout; facts skeleton

plan/apply reuse the recorded facts when --facts is omitted, and accept
--include-deleted, --overwrite PATH, --resolve PATH, --adopt PATH, --diff.
Every command accepts --json.

Exit codes:
    0  done (create/apply) or nothing blocking (plan, inventory)
    1  conflicts remain: nothing was overwritten for them (apply still wrote
       every non-conflicting change)
    2  usage error, invalid facts, unreadable record, a template slot left
       unfilled, or a write that failed (the record covers what was written)
    3  create refused: the target already has workspace content (use plan/apply)

Python 3.8+, standard library only.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import quote

TEMPLATE_VERSION = "4"
SCHEMA = 1
RECORD = ".workspace/scaffold.json"
MANIFEST = ".workspace/repos.json"
LOCAL = ".workspace/local.json"
LEGACY_METADATA = {"workspace.repos.json": MANIFEST, "workspace.local.json": LOCAL, ".workspace-scaffold.json": RECORD}
LEGACY_RESOLVER = "scripts/setup-workspace.py"
TODO = "TODO(workspace-repo):"

SCRIPTS = Path(__file__).resolve().parent
TEMPLATES = SCRIPTS.parent / "assets" / "templates"

EXIT_OK = 0
EXIT_CONFLICT = 1
EXIT_USAGE = 2
EXIT_EXISTS = 3

ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
SLOT_RE = re.compile(r"\{\{\s*([a-z][a-z0-9_]*)\s*\}\}")
WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/]")

LAYOUT_DEFAULTS = {
    "glossary": "GLOSSARY.md",
    "adr": "docs/adr",
    "conventions": "docs/conventions",
    "architecture": "docs/architecture",
    "journeys": "docs/journeys",
}
# Equivalent homes an existing workspace may already use, in preference order.
LAYOUT_CANDIDATES = {
    "glossary": ["GLOSSARY.md", "docs/GLOSSARY.md", "docs/glossary.md", "glossary.md"],
    "adr": ["docs/adr", "docs/decisions", "docs/architecture/decisions", "doc/adr", "adr", "decisions"],
    "conventions": ["docs/conventions", "docs/guidelines", "docs/standards", "conventions"],
    "architecture": ["docs/architecture", "docs/design", "architecture"],
    "journeys": ["docs/journeys", "docs/journey-maps", "journeys"],
}
REPO_DOC_KEYS = ("architecture", "features", "adr", "glossary")
FORGE_BLOB = {"github": "/blob/{branch}/", "gitlab": "/-/blob/{branch}/", "bitbucket": "/src/{branch}/"}
DECIDED = {"create", "update", "merge", "overwrite"}


class UNKNOWN_TYPE:
    """A fact the caller has not supplied (absent key): rendered as a TODO."""

    def __repr__(self) -> str:
        return "UNKNOWN"


UNKNOWN = UNKNOWN_TYPE()


class FactsError(Exception):
    pass


class UsageError(Exception):
    pass


# --------------------------------------------------------------------------
# Small helpers


# Every TODO message this run emitted, so the report quotes each one whole
# instead of scraping to the end of a (table) line.
EMITTED_TODOS: set[str] = set()


def todo(text: str) -> str:
    EMITTED_TODOS.add(text)
    return f"{TODO} {text}"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def slug(text: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", text.casefold()).strip("-")
    return value or "item"


def node_id(prefix: str, name: str) -> str:
    return prefix + "_" + re.sub(r"[^a-z0-9]+", "_", name.casefold()).strip("_")


def cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def inline(text: str) -> str:
    return " ".join(str(text).split())


def mermaid_label(text: str) -> str:
    return inline(text).replace('"', "#quot;")


def relative_link(from_file: str, target: str) -> str:
    start = os.path.dirname(from_file) or "."
    rel = os.path.relpath(target, start).replace(os.sep, "/")
    return quote(rel, safe="/#.-_~")


def portable_relative(value: str) -> bool:
    return bool(value) and not (value.startswith(("/", "~", "\\")) or WINDOWS_DRIVE_RE.match(value))


def machine_local(value: str) -> bool:
    """An absolute, ``~``, or ``file://`` location: valid on one machine only."""
    value = value.strip()
    return value.lower().startswith("file:") or not portable_relative(value)


def inside_relative(value: str) -> bool:
    if not portable_relative(value):
        return False
    parts = PurePosixPath(value).parts
    return ".." not in parts and bool(parts)


def norm_rel(value: str) -> str:
    return PurePosixPath(os.path.normpath(value).replace(os.sep, "/")).as_posix()


def dump_json(data) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def first_heading(path: Path) -> str | None:
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("# "):
                return line[2:].strip()
    except OSError:
        return None
    return None


# --------------------------------------------------------------------------
# Facts


def _opt(data: dict, key: str, kind, where: str, errors: list[str], allow_null: bool = False):
    """Absent -> UNKNOWN; null -> None (when allowed); else type-checked value."""
    if key not in data:
        return UNKNOWN
    value = data[key]
    if value is None:
        if allow_null:
            return None
        errors.append(f"{where}.{key} must not be null")
        return UNKNOWN
    if not isinstance(value, kind) or (isinstance(value, str) and not value.strip()):
        errors.append(f"{where}.{key} has the wrong type or is empty")
        return UNKNOWN
    return value


def _str_list(data: dict, key: str, where: str, errors: list[str]):
    value = data.get(key, UNKNOWN)
    if value is UNKNOWN:
        return UNKNOWN
    if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
        errors.append(f"{where}.{key} must be a list of non-empty strings")
        return UNKNOWN
    return value


def _known_keys(data, allowed: tuple[str, ...], where: str, errors: list[str]) -> None:
    if isinstance(data, dict):
        extra = sorted(set(data) - set(allowed))
        if extra:
            errors.append(f"{where} has unknown key(s) {', '.join(extra)} (known: {', '.join(allowed)})")


def _todo_values(value, where: str) -> list[str]:
    if isinstance(value, str):
        return [where] if TODO in value else []
    if isinstance(value, dict):
        return [found for key, item in value.items() for found in _todo_values(item, f"{where}.{key}")]
    if isinstance(value, list):
        return [found for index, item in enumerate(value) for found in _todo_values(item, f"{where}[{index}]")]
    return []


def _named_list(data: dict, key: str, where: str, errors: list[str], fields: tuple[str, ...]):
    value = data.get(key, UNKNOWN)
    if value is UNKNOWN:
        return UNKNOWN
    if not isinstance(value, list):
        errors.append(f"{where}.{key} must be a list")
        return UNKNOWN
    items = []
    for index, item in enumerate(value):
        here = f"{where}.{key}[{index}]"
        if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not item["name"].strip():
            errors.append(f"{here} needs a name")
            continue
        _known_keys(item, ("name",) + fields, here, errors)
        normalized = {"name": inline(item["name"])}
        for field in fields:
            normalized[field] = _opt(item, field, str, here, errors)
        items.append(normalized)
    return items


FACT_KEYS = ("schema", "project", "workspace", "forge", "repos", "infrastructure", "tracker", "systems",
             "journeys", "glossary", "layout", "claude_import", "docs_check")
REPO_KEYS = ("id", "purpose", "instructions", "path", "clone_url", "owner", "area", "web_url", "docs_base_url",
             "default_branch", "forge", "root_commit", "docs")


def _local_url_check(value, where: str, fix: str, errors: list[str]):
    """Machine-specific locations never reach the committed manifest or record."""
    if isinstance(value, str) and machine_local(value):
        errors.append(f"{where} {value!r} is a path on this machine; {fix}")
        return UNKNOWN
    return value


def normalize_facts(raw) -> dict:
    errors: list[str] = []
    if not isinstance(raw, dict):
        raise FactsError("facts must be a JSON object")
    leftover = _todo_values(raw, "facts")
    if leftover:
        raise FactsError(
            f"{', '.join(leftover)} still hold a {TODO} value from the inventory skeleton; "
            "replace each with the fact, or remove the key when the fact is unknown"
        )
    _known_keys(raw, FACT_KEYS, "facts", errors)
    if raw.get("schema", SCHEMA) != SCHEMA:
        errors.append(f"schema must be {SCHEMA}")
    facts: dict = {}

    project = raw.get("project")
    if not isinstance(project, dict) or not isinstance(project.get("name"), str) or not project["name"].strip():
        raise FactsError("project.name is required")
    _known_keys(project, ("name", "summary"), "project", errors)
    facts["project"] = {"name": inline(project["name"]), "summary": _opt(project, "summary", str, "project", errors)}

    workspace = raw.get("workspace", {})
    if not isinstance(workspace, dict):
        errors.append("workspace must be an object")
        workspace = {}
    ws_id = workspace.get("id", slug(project["name"]) + "-workspace")
    if not isinstance(ws_id, str) or not ID_RE.match(ws_id):
        errors.append("workspace.id must be an identifier")
    _known_keys(workspace, ("id", "clone_url"), "workspace", errors)
    facts["workspace"] = {"id": ws_id, "clone_url": _local_url_check(
        _opt(workspace, "clone_url", str, "workspace", errors), "workspace.clone_url",
        "use the workspace's remote URL, or leave it out", errors)}
    facts["forge"] = _opt(raw, "forge", str, "facts", errors)

    repos = raw.get("repos")
    if not isinstance(repos, list) or not repos:
        raise FactsError("repos must be a non-empty list")
    facts["repos"] = []
    seen: set[str] = set()
    for index, repo in enumerate(repos):
        where = f"repos[{index}]"
        if not isinstance(repo, dict):
            errors.append(f"{where} must be an object")
            continue
        repo_id = repo.get("id")
        if not isinstance(repo_id, str) or not ID_RE.match(repo_id):
            errors.append(f"{where}.id must match {ID_RE.pattern}")
            continue
        if repo_id in seen:
            errors.append(f"duplicate repo id {repo_id!r}")
            continue
        seen.add(repo_id)
        where = f"repos.{repo_id}"
        _known_keys(repo, REPO_KEYS, where, errors)
        if not isinstance(repo.get("purpose"), str) or not repo["purpose"].strip():
            errors.append(f"{where}.purpose is required")
        instructions = repo.get("instructions")
        if not isinstance(instructions, list) or not all(
            isinstance(item, str) and portable_relative(item) for item in instructions
        ):
            errors.append(f"{where}.instructions must list the repo's actual instruction files (may be empty)")
            instructions = []
        path = repo.get("path", f"../{repo_id}")
        if not isinstance(path, str) or not portable_relative(path):
            errors.append(f"{where}.path must be relative to the workspace root")
            path = f"../{repo_id}"
        docs = repo.get("docs", {})
        if not isinstance(docs, dict) or not all(
            key in REPO_DOC_KEYS and isinstance(value, str) and portable_relative(value) for key, value in docs.items()
        ):
            errors.append(f"{where}.docs maps {', '.join(REPO_DOC_KEYS)} to repo-relative paths")
            docs = {}
        root_commit = repo.get("root_commit", UNKNOWN)
        if root_commit is not UNKNOWN and (not isinstance(root_commit, str) or not re.fullmatch(r"[0-9a-f]{7,64}", root_commit)):
            errors.append(f"{where}.root_commit must be a lowercase hex commit id")
        facts["repos"].append({
            "id": repo_id,
            "purpose": inline(repo.get("purpose", "")),
            "instructions": list(instructions),
            "path": norm_rel(path),
            "clone_url": _local_url_check(
                _opt(repo, "clone_url", str, where, errors), f"{where}.clone_url",
                f"leave clone_url out (or use a remote URL or a workspace-relative path) and record this checkout "
                f"with the skill's packaged resolver (`override {repo_id} PATH`), which stays machine-local", errors),
            "owner": _opt(repo, "owner", str, where, errors, allow_null=True),
            "area": _opt(repo, "area", str, where, errors),
            "web_url": _local_url_check(_opt(repo, "web_url", str, where, errors), f"{where}.web_url",
                                        "use the published URL", errors),
            "docs_base_url": _local_url_check(_opt(repo, "docs_base_url", str, where, errors), f"{where}.docs_base_url",
                                              "use the published URL", errors),
            "default_branch": _opt(repo, "default_branch", str, where, errors),
            "forge": _opt(repo, "forge", str, where, errors),
            "root_commit": root_commit,
            "docs": dict(docs),
        })
    repo_ids = {repo["id"] for repo in facts["repos"]}

    if "infrastructure" not in raw:
        facts["infrastructure"] = UNKNOWN
    elif raw["infrastructure"] is None:
        facts["infrastructure"] = None
    else:
        infra = raw["infrastructure"]
        _known_keys(infra, ("repo", "environments", "inventory"), "infrastructure", errors)
        if not isinstance(infra, dict) or infra.get("repo") not in repo_ids:
            errors.append("infrastructure.repo must name a repo id")
            facts["infrastructure"] = UNKNOWN
        else:
            environments = infra.get("environments", UNKNOWN)
            if environments is not UNKNOWN:
                if not isinstance(environments, list):
                    errors.append("infrastructure.environments must be a list")
                    environments = UNKNOWN
                else:
                    normalized = []
                    for index, env in enumerate(environments):
                        if not isinstance(env, dict) or not isinstance(env.get("name"), str) or not env["name"].strip():
                            errors.append(f"infrastructure.environments[{index}] needs a name")
                            continue
                        _known_keys(env, ("name", "doc"), f"infrastructure.environments[{index}]", errors)
                        doc = env.get("doc", UNKNOWN)
                        if doc is not UNKNOWN and (not isinstance(doc, str) or not portable_relative(doc)):
                            errors.append(f"infrastructure.environments[{index}].doc must be repo-relative")
                            continue
                        normalized.append({"name": inline(env["name"]), "doc": doc})
                    environments = normalized
            inventory = infra.get("inventory", "docs/inventory/INDEX.md")
            if not isinstance(inventory, str) or not portable_relative(inventory):
                errors.append("infrastructure.inventory must be repo-relative")
                inventory = "docs/inventory/INDEX.md"
            facts["infrastructure"] = {"repo": infra["repo"], "environments": environments, "inventory": inventory}

    if "tracker" not in raw:
        facts["tracker"] = UNKNOWN
    elif raw["tracker"] is None:
        facts["tracker"] = None
    else:
        tracker = raw["tracker"]
        _known_keys(tracker, ("name", "workspace_issues", "relationships", "labels"), "tracker", errors)
        if not isinstance(tracker, dict) or not isinstance(tracker.get("name"), str) or not tracker["name"].strip():
            errors.append("tracker.name is required when tracker is an object")
            facts["tracker"] = UNKNOWN
        else:
            facts["tracker"] = {
                "name": inline(tracker["name"]),
                "workspace_issues": _opt(tracker, "workspace_issues", str, "tracker", errors),
                "relationships": _opt(tracker, "relationships", str, "tracker", errors),
                "labels": _str_list(tracker, "labels", "tracker", errors),
            }

    systems = raw.get("systems", UNKNOWN)
    if systems is not UNKNOWN and (not isinstance(systems, list) or not systems):
        errors.append("systems must be a non-empty list when present")
        systems = UNKNOWN
    if systems is UNKNOWN:
        facts["systems"] = UNKNOWN
    else:
        facts["systems"] = []
        system_ids: set[str] = set()
        for index, system in enumerate(systems):
            where = f"systems[{index}]"
            if not isinstance(system, dict) or not isinstance(system.get("name"), str) or not system["name"].strip():
                errors.append(f"{where}.name is required")
                continue
            system_id = system.get("id", slug(system["name"]))
            if not isinstance(system_id, str) or not SLUG_RE.match(system_id) or system_id in system_ids:
                errors.append(f"{where}.id must be a unique lowercase slug")
                continue
            system_ids.add(system_id)
            _known_keys(system, ("id", "name", "description", "actors", "external_systems", "containers", "relationships"), where, errors)
            normalized = {
                "id": system_id,
                "name": inline(system["name"]),
                "description": _opt(system, "description", str, where, errors),
                "actors": _named_list(system, "actors", where, errors, ("description",)),
                "external_systems": _named_list(system, "external_systems", where, errors, ("description",)),
                "containers": _named_list(system, "containers", where, errors, ("description", "technology", "repo")),
                "relationships": UNKNOWN,
            }
            names = [normalized["name"]]
            for key in ("actors", "external_systems", "containers"):
                if normalized[key] is not UNKNOWN:
                    names.extend(item["name"] for item in normalized[key])
            if len(set(names)) != len(names):
                errors.append(f"{where}: element names must be unique within a system")
            if normalized["containers"] is not UNKNOWN:
                for item in normalized["containers"]:
                    if item["repo"] is not UNKNOWN and item["repo"] not in repo_ids:
                        errors.append(f"{where}: container {item['name']!r} names unknown repo {item['repo']!r}")
            relationships = system.get("relationships", UNKNOWN)
            if relationships is not UNKNOWN:
                if not isinstance(relationships, list):
                    errors.append(f"{where}.relationships must be a list")
                else:
                    normalized["relationships"] = []
                    for rel_index, rel in enumerate(relationships):
                        here = f"{where}.relationships[{rel_index}]"
                        if not isinstance(rel, dict) or not all(
                            isinstance(rel.get(key), str) and rel[key].strip() for key in ("from", "to", "description")
                        ):
                            errors.append(f"{here} needs from, to, and description")
                            continue
                        _known_keys(rel, ("from", "to", "description"), here, errors)
                        for key in ("from", "to"):
                            if inline(rel[key]) not in names:
                                errors.append(f"{here}.{key} {rel[key]!r} is not an element of {normalized['name']!r}")
                        normalized["relationships"].append({
                            "from": inline(rel["from"]), "to": inline(rel["to"]), "description": inline(rel["description"]),
                        })
            facts["systems"].append(normalized)

    journeys = raw.get("journeys", [])
    facts["journeys"] = []
    if not isinstance(journeys, list):
        errors.append("journeys must be a list")
        journeys = []
    journey_ids: set[str] = set()
    for index, journey in enumerate(journeys):
        where = f"journeys[{index}]"
        if not isinstance(journey, dict) or not isinstance(journey.get("title"), str) or not journey["title"].strip():
            errors.append(f"{where}.title is required")
            continue
        journey_id = journey.get("id", slug(journey["title"]))
        if not isinstance(journey_id, str) or not SLUG_RE.match(journey_id) or journey_id in journey_ids or journey_id == "readme":
            errors.append(f"{where}.id must be a unique lowercase slug")
            continue
        journey_ids.add(journey_id)
        _known_keys(journey, ("id", "title", "summary", "trigger", "outcome", "features", "steps", "evidence"), where, errors)
        features = journey.get("features", [])
        normalized_features = []
        if not isinstance(features, list):
            errors.append(f"{where}.features must be a list")
            features = []
        for feature_index, feature in enumerate(features):
            here = f"{where}.features[{feature_index}]"
            if not isinstance(feature, dict) or feature.get("repo") not in repo_ids or not isinstance(feature.get("doc"), str) or not portable_relative(feature["doc"]):
                errors.append(f"{here} needs a known repo and a repo-relative doc")
                continue
            _known_keys(feature, ("repo", "doc", "name"), here, errors)
            name = feature.get("name", PurePosixPath(feature["doc"]).stem)
            normalized_features.append({"repo": feature["repo"], "doc": feature["doc"], "name": inline(str(name))})
        facts["journeys"].append({
            "id": journey_id,
            "title": inline(journey["title"]),
            "summary": _opt(journey, "summary", str, where, errors),
            "trigger": _opt(journey, "trigger", str, where, errors),
            "outcome": _opt(journey, "outcome", str, where, errors),
            "features": normalized_features,
            "steps": _str_list(journey, "steps", where, errors),
            "evidence": _str_list(journey, "evidence", where, errors),
        })

    glossary = raw.get("glossary", [])
    facts["glossary"] = []
    if not isinstance(glossary, list):
        errors.append("glossary must be a list")
        glossary = []
    for index, entry in enumerate(glossary):
        if not isinstance(entry, dict) or not all(isinstance(entry.get(k), str) and entry[k].strip() for k in ("term", "definition")):
            errors.append(f"glossary[{index}] needs term and definition")
            continue
        _known_keys(entry, ("term", "definition"), f"glossary[{index}]", errors)
        facts["glossary"].append({"term": inline(entry["term"]), "definition": inline(entry["definition"])})

    layout = raw.get("layout", {})
    if not isinstance(layout, dict):
        errors.append("layout must be an object")
        layout = {}
    facts["layout"] = {}
    for key, value in layout.items():
        if key not in LAYOUT_DEFAULTS or not isinstance(value, str) or not inside_relative(value):
            errors.append(f"layout.{key}: known slots are {', '.join(LAYOUT_DEFAULTS)}, with paths inside the workspace")
            continue
        facts["layout"][key] = norm_rel(value)

    claude_import = raw.get("claude_import", True)
    if not isinstance(claude_import, bool):
        errors.append("claude_import must be true or false")
        claude_import = True
    facts["claude_import"] = claude_import
    facts["docs_check"] = _opt(raw, "docs_check", str, "facts", errors)

    if errors:
        raise FactsError("; ".join(errors))
    return facts


# --------------------------------------------------------------------------
# Links


def web_url(repo: dict) -> str | None:
    if repo["web_url"] is not UNKNOWN:
        return repo["web_url"].rstrip("/")
    url = repo["clone_url"]
    if url is UNKNOWN:
        return None
    url = url.strip()
    match = re.match(r"^(?:https?|ssh|git)://(?:[^@/]+@)?([^/:]+)(?::\d+)?/(.+)$", url)
    if not match:
        match = re.match(r"^(?:[^@/\s]+@)?([^:/\s]+):(?!//)(.+)$", url)
    if not match or url.startswith(("/", ".", "~", "file:")):
        return None
    path = match.group(2).rstrip("/")
    if path.endswith(".git"):
        path = path[:-4]
    return f"https://{match.group(1)}/{path}"


def forge_kind(repo: dict, facts: dict, url: str) -> str | None:
    for value in (repo["forge"], facts["forge"]):
        if value is not UNKNOWN:
            return value.casefold()
    host = re.sub(r"^https?://", "", url).split("/", 1)[0].casefold()
    if host == "github.com" or host.endswith(".github.com"):
        return "github"
    if host == "gitlab.com" or "gitlab" in host:
        return "gitlab"
    if host == "bitbucket.org":
        return "bitbucket"
    return None


def docs_base(repo: dict, facts: dict) -> str | None:
    if repo["docs_base_url"] is not UNKNOWN:
        base = repo["docs_base_url"]
        return base if base.endswith("/") else base + "/"
    url = web_url(repo)
    if not url:
        return None
    kind = forge_kind(repo, facts, url)
    if kind not in FORGE_BLOB:
        return None
    branch = repo["default_branch"] if repo["default_branch"] is not UNKNOWN else "HEAD"
    return url + FORGE_BLOB[kind].format(branch=quote(branch, safe=""))


def repo_link(repo: dict, facts: dict, path: str, label: str | None = None) -> str:
    """Published default-branch link to a doc in another repo, or a plain locator."""
    base = docs_base(repo, facts)
    shown = label or f"`{path}`"
    if base:
        return f"[{shown}]({base}{quote(path, safe='/#.-_~')})"
    if label:
        return f"{label} (`{path}` in `{repo['id']}`)"
    return f"`{path}` in `{repo['id']}`"


def instruction_ref(repo: dict, facts: dict, name: str) -> str:
    """An instruction file as a path in the repo's resolved checkout, plus its published copy when known."""
    base = docs_base(repo, facts)
    published = f" ([published]({base}{quote(name, safe='/#.-_~')}))" if base else ""
    return f"`{name}`{published}"


# --------------------------------------------------------------------------
# Rendering


class Workspace:
    def __init__(self, root: Path):
        self.root = root

    def path(self, rel: str) -> Path:
        return self.root / rel

    def exists(self, rel: str) -> bool:
        return self.path(rel).exists()

    def actual(self, rel: str) -> str | None:
        current = self.root
        parts = []
        for part in Path(rel).parts:
            if not current.is_dir():
                return None
            names = [p.name for p in current.iterdir()]
            name = part if part in names else (
                next((n for n in names if n.casefold() == part.casefold()), None)
                if (current / part).exists() else None
            )
            if name is None:
                return None
            parts.append(name)
            current = current / name
        return "/".join(parts)

    def read(self, rel: str) -> bytes | None:
        target = self.path(rel)
        return target.read_bytes() if target.is_file() else None

    def markdown_files(self, rel_dir: str, exclude: set[str]) -> list[str]:
        directory = self.path(rel_dir)
        if not directory.is_dir():
            return []
        return sorted(p.name for p in directory.iterdir() if p.is_file() and p.suffix == ".md" and p.name not in exclude)


def navigation_index(ws: Workspace, directory: str) -> str:
    """New navigation uses INDEX; legacy/user-owned names stay until explicit migration."""
    candidates = [f"{directory}/{name}" for name in ("INDEX.md", "README.md", "index.md")]
    record = load_record(ws) or {"files": {}}
    directory_path = ws.path(directory)
    names = {p.name for p in directory_path.iterdir()} if directory_path.is_dir() else set()
    for candidate in candidates:
        if Path(candidate).name in names or candidate in record["files"]:
            return candidate
    return candidates[0]


def render_template(name: str, slots: dict[str, str]) -> bytes:
    text = (TEMPLATES / name).read_text(encoding="utf-8")
    missing = sorted({m.group(1) for m in SLOT_RE.finditer(text)} - set(slots))
    if missing:
        raise UsageError(f"template {name} has unfilled slot(s): {', '.join(missing)}")
    # Check the template, not the output: fact text may contain braces.
    bare = SLOT_RE.sub("", text)
    if "{{" in bare or "}}" in bare:
        raise UsageError(f"template {name} has a malformed slot")
    text = SLOT_RE.sub(lambda m: slots[m.group(1)], text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip("\n") + "\n"
    return text.encode("utf-8")


def resolve_layout(facts: dict, record: dict | None, ws: Workspace) -> tuple[dict, dict]:
    layout, origin = {}, {}
    recorded = (record or {}).get("layout", {})
    for key, default in LAYOUT_DEFAULTS.items():
        if key in facts["layout"]:
            layout[key], origin[key] = facts["layout"][key], "facts"
        elif key in recorded:
            layout[key], origin[key] = recorded[key], "record"
        elif ws.actual(default) is not None:
            layout[key], origin[key] = ws.actual(default), "default"
        else:
            found = next((actual for c in LAYOUT_CANDIDATES[key] if (actual := ws.actual(c)) is not None), None)
            layout[key], origin[key] = (found, "detected") if found else (default, "default")
    return layout, origin


def system_files(facts: dict, layout: dict) -> list[tuple[dict | None, str, str]]:
    arch = layout["architecture"]
    systems = facts["systems"]
    if systems is UNKNOWN or len(systems) == 1:
        system = None if systems is UNKNOWN else systems[0]
        return [(system, f"{arch}/c1-context.md", f"{arch}/c2-containers.md")]
    return [(s, f"{arch}/c1-{s['id']}-context.md", f"{arch}/c2-{s['id']}-containers.md") for s in systems]


def _repo_map(facts: dict) -> str:
    infra = facts["infrastructure"]
    infra_id = infra["repo"] if isinstance(infra, dict) else None

    def table(repos: list[dict]) -> str:
        lines = ["| Repo | Purpose | Owner | Default checkout | Instructions |", "|---|---|---|---|---|"]
        for repo in repos:
            purpose = cell(repo["purpose"]) + (" (owns the IaC and deployment docs)" if repo["id"] == infra_id else "")
            if repo["owner"] is UNKNOWN:
                owner = todo("record the owner")
            elif repo["owner"] is None:
                owner = "unassigned"
            else:
                owner = cell(repo["owner"])
            if repo["instructions"]:
                instructions = ", ".join(instruction_ref(repo, facts, name) for name in repo["instructions"])
            else:
                instructions = "none in the repo"
            lines.append(f"| `{repo['id']}` | {purpose} | {owner} | `{repo['path']}` | {instructions} |")
        return "\n".join(lines)

    repos = facts["repos"]
    if not any(repo["area"] is not UNKNOWN for repo in repos):
        return table(repos)
    areas: list[str] = []
    for repo in repos:
        area = repo["area"] if repo["area"] is not UNKNOWN else "Other"
        if area not in areas:
            areas.append(area)
    if "Other" in areas:
        areas.remove("Other")
        areas.append("Other")
    blocks = []
    for area in areas:
        members = [r for r in repos if (r["area"] if r["area"] is not UNKNOWN else "Other") == area]
        blocks.append(f"### {inline(area)}\n\n{table(members)}")
    return "\n\n".join(blocks)


def _tracker_rules(facts: dict) -> str:
    tracker = facts["tracker"]
    if tracker is UNKNOWN:
        return todo("record whether the project uses a tracker for cross-repo work, and which one (facts: tracker).")
    if tracker is None:
        return "The project has no shared tracker. Each repo keeps its own workflow; link related PRs to each other when a change spans repos."
    where = tracker["workspace_issues"]
    if where is UNKNOWN:
        where_text = "in the workspace repo's tracker"
    elif re.match(r"^https?://", where):
        where_text = f"in [{cell(tracker['name'])}]({where})"
    else:
        where_text = f"in {inline(where)}"
    relationships = tracker["relationships"]
    rel_text = f"using {inline(relationships)}" if relationships is not UNKNOWN else "using the tracker's issue relationships"
    labels = tracker["labels"]
    label_text = (
        "Use the existing labels: " + ", ".join(f"`{label}`" for label in labels) + "."
        if labels is not UNKNOWN and labels else "Follow the project's existing label vocabulary."
    )
    return (
        f"{tracker['name']} tracks work. When an outcome spans repo owners, open a workspace issue {where_text} "
        f"and link each owner's issue or PR to it {rel_text}. Work owned by one repo stays in that repo's issue workflow. "
        f"{label_text}"
    )


def _where_to_look(facts: dict, layout: dict, from_file: str, ws: Workspace) -> str:
    def link(target: str, label: str) -> str:
        return f"[{label}]({relative_link(from_file, target)})"

    lines = [
        f"- Project-wide terms: {link(layout['glossary'], layout['glossary'])}. Terms used by one repo live in that repo's glossary.",
        f"- Decisions that bind several repos: {link(navigation_index(ws, layout['adr']), layout['adr'] + '/')}. Read the relevant record before changing what it covers.",
        f"- Where a doc belongs, link rules, and cross-repo issue rules: {link(layout['conventions'] + '/workspace-ownership.md', layout['conventions'] + '/workspace-ownership.md')}. Read before adding, moving, or linking a doc.",
        f"- System context and containers (C1/C2): {link(navigation_index(ws, layout['architecture']), layout['architecture'] + '/')}. Component and code views live in the owning repo.",
        f"- Cross-repo Journeys: {link(navigation_index(ws, layout['journeys']), layout['journeys'] + '/')}. Each Journey links the Feature docs of the repos that own them.",
    ]
    infra = facts["infrastructure"]
    if infra is UNKNOWN:
        lines.append("- Deployment and infrastructure: " + todo("name the repo that owns the IaC and deployment docs (facts: infrastructure)."))
    elif infra is not None:
        lines.append(
            f"- Deployment environments and the stack inventory: owned by `{infra['repo']}`, which owns the IaC; "
            f"linked from {link(navigation_index(ws, layout['architecture']), navigation_index(ws, layout['architecture']))}."
        )
    return "\n".join(lines)


def _context_body(system: dict) -> str:
    sections = []
    actors, externals = system["actors"], system["external_systems"]
    containers = system["containers"] if system["containers"] is not UNKNOWN else []
    container_names = {c["name"] for c in containers}
    ids = _element_ids(system)
    nodes = ["flowchart LR"]
    for actor in actors if actors is not UNKNOWN else []:
        nodes.append(f'  {ids[actor["name"]]}(["{mermaid_label(actor["name"])}"])')
    nodes.append(f'  {ids[system["name"]]}["{mermaid_label(system["name"])}"]')
    for ext in externals if externals is not UNKNOWN else []:
        nodes.append(f'  {ids[ext["name"]]}["{mermaid_label(ext["name"])} (external)"]')
    edges: dict[tuple[str, str], list[str]] = {}
    for rel in system["relationships"] if system["relationships"] is not UNKNOWN else []:
        source = system["name"] if rel["from"] in container_names else rel["from"]
        target = system["name"] if rel["to"] in container_names else rel["to"]
        if source == target:
            continue
        descriptions = edges.setdefault((source, target), [])
        if rel["description"] not in descriptions:
            descriptions.append(rel["description"])
    for (source, target), descriptions in edges.items():
        nodes.append(f'  {ids[source]} -->|"{mermaid_label("; ".join(descriptions))}"| {ids[target]}')
    sections.append("```mermaid\n" + "\n".join(nodes) + "\n```")

    sections.append("## People\n\n" + _element_table(actors, "Person", "record who uses or operates the system (facts: systems[].actors)."))
    sections.append("## External systems\n\n" + _element_table(externals, "System", "record the external systems this system depends on or serves (facts: systems[].external_systems)."))
    if system["relationships"] is UNKNOWN:
        sections.append("## Relationships\n\n" + todo("record how the people and systems interact (facts: systems[].relationships)."))
    elif edges:
        sections.append("## Relationships\n\n" + "\n".join(
            f"- {source} → {target}: {'; '.join(descriptions)}" for (source, target), descriptions in edges.items()
        ))
    return "\n\n".join(sections)


def _element_ids(system: dict) -> dict[str, str]:
    ids: dict[str, str] = {}
    used: set[str] = set()

    def assign(prefix: str, name: str) -> None:
        base = node_id(prefix, name).rstrip("_") or prefix
        candidate, counter = base, 2
        while candidate in used:
            candidate, counter = f"{base}_{counter}", counter + 1
        used.add(candidate)
        ids[name] = candidate

    assign("s", system["name"])
    for key, prefix in (("actors", "p"), ("external_systems", "x"), ("containers", "c")):
        for item in system[key] if system[key] is not UNKNOWN else []:
            assign(prefix, item["name"])
    return ids


def _element_table(items, label: str, missing: str) -> str:
    if items is UNKNOWN:
        return todo(missing)
    if not items:
        return "None recorded."
    lines = [f"| {label} | Description |", "|---|---|"]
    for item in items:
        description = item["description"] if item["description"] is not UNKNOWN else todo("describe it")
        lines.append(f"| {cell(item['name'])} | {cell(description)} |")
    return "\n".join(lines)


def _containers_body(system: dict, facts: dict) -> str:
    containers = system["containers"]
    if containers is UNKNOWN:
        return todo("record the containers inside this system and the repo that owns each (facts: systems[].containers).")
    repos = {repo["id"]: repo for repo in facts["repos"]}
    ids = _element_ids(system)
    lines = ["flowchart LR"]
    for actor in system["actors"] if system["actors"] is not UNKNOWN else []:
        lines.append(f'  {ids[actor["name"]]}(["{mermaid_label(actor["name"])}"])')
    lines.append(f'  subgraph {ids[system["name"]]}["{mermaid_label(system["name"])}"]')
    for container in containers:
        tech = f" ({container['technology']})" if container["technology"] is not UNKNOWN else ""
        lines.append(f'    {ids[container["name"]]}["{mermaid_label(container["name"] + tech)}"]')
    lines.append("  end")
    for ext in system["external_systems"] if system["external_systems"] is not UNKNOWN else []:
        lines.append(f'  {ids[ext["name"]]}["{mermaid_label(ext["name"])} (external)"]')
    relationships = system["relationships"] if system["relationships"] is not UNKNOWN else []
    for rel in relationships:
        lines.append(f'  {ids[rel["from"]]} -->|"{mermaid_label(rel["description"])}"| {ids[rel["to"]]}')
    sections = ["```mermaid\n" + "\n".join(lines) + "\n```"]
    if containers:
        table = ["| Container | Technology | Owning repo | Description |", "|---|---|---|---|"]
        for container in containers:
            tech = cell(container["technology"]) if container["technology"] is not UNKNOWN else "not recorded"
            if container["repo"] is UNKNOWN:
                owner = todo("name the owning repo")
            else:
                repo = repos[container["repo"]]
                owner = f"`{repo['id']}`"
                if "architecture" in repo["docs"]:
                    owner += " (" + repo_link(repo, facts, repo["docs"]["architecture"], "component views") + ")"
            description = container["description"] if container["description"] is not UNKNOWN else todo("describe it")
            table.append(f"| {cell(container['name'])} | {tech} | {owner} | {cell(description)} |")
        sections.append("## Containers\n\n" + "\n".join(table))
    else:
        sections.append("## Containers\n\nNone recorded.")
    if relationships:
        sections.append("## Relationships\n\n" + "\n".join(
            f"- {rel['from']} → {rel['to']}: {rel['description']}" for rel in relationships
        ))
    return "\n\n".join(sections)


def _repo_docs(facts: dict, key: str, heading: str) -> str:
    repos = [repo for repo in facts["repos"] if key in repo["docs"]]
    if not repos:
        return ""
    return f"## {heading}\n\n" + "\n".join(f"- `{repo['id']}`: {repo_link(repo, facts, repo['docs'][key])}" for repo in repos)


def _deployment_section(facts: dict) -> str:
    infra = facts["infrastructure"]
    if infra is UNKNOWN:
        return todo("name the repo that owns the IaC, its deployment environments, and its stack inventory (facts: infrastructure).")
    if infra is None:
        return f"{facts['project']['name']} records no deployment environments or infrastructure-as-code."
    repo = next(r for r in facts["repos"] if r["id"] == infra["repo"])
    lines = [f"`{repo['id']}` owns the infrastructure-as-code, a deployment diagram per environment, and the stack inventory."]
    if infra["environments"] is UNKNOWN:
        lines.append(todo(f"list the deployment environments documented in `{repo['id']}` (facts: infrastructure.environments)."))
    elif not infra["environments"]:
        lines.append("No deployment environments are recorded.")
    items = [
        f"- {env['name']}: " + (
            repo_link(repo, facts, env["doc"]) if env["doc"] is not UNKNOWN
            else todo(f"record the path of this environment's deployment doc in `{repo['id']}` (facts: infrastructure.environments[].doc).")
        )
        for env in (infra["environments"] if infra["environments"] is not UNKNOWN else [])
    ]
    items.append(f"- Stack inventory and IaC links: {repo_link(repo, facts, infra['inventory'])}")
    lines.append("\n".join(items))
    return "\n\n".join(lines)


def _journey_body(journey: dict, facts: dict) -> dict[str, str]:
    repos = {repo["id"]: repo for repo in facts["repos"]}
    features = "\n".join(
        f"- {feature['name']}: {repo_link(repos[feature['repo']], facts, feature['doc'])}" for feature in journey["features"]
    ) or todo("link the Feature docs this Journey connects (facts: journeys[].features).")
    steps = (
        "\n".join(f"{i}. {inline(step)}" for i, step in enumerate(journey["steps"], start=1))
        if journey["steps"] is not UNKNOWN and journey["steps"]
        else todo("walk the Journey from trigger to outcome and record each step and handoff.")
    )
    evidence = (
        "\n".join(f"- {inline(item)}" for item in journey["evidence"])
        if journey["evidence"] is not UNKNOWN and journey["evidence"]
        else todo("link a PR, commit permalink, test, or recorded run that shows the outcome.")
    )
    return {
        "journey_title": journey["title"],
        "journey_summary": journey["summary"] if journey["summary"] is not UNKNOWN else todo("summarize the Journey in one sentence (facts: journeys[].summary)."),
        "journey_trigger": journey["trigger"] if journey["trigger"] is not UNKNOWN else todo("record what starts this Journey."),
        "journey_outcome": journey["outcome"] if journey["outcome"] is not UNKNOWN else todo("record the observable outcome."),
        "journey_features": features,
        "journey_steps": steps,
        "journey_evidence": evidence,
    }


class Planned:
    def __init__(self, path: str, kind: str, content: bytes | None, template: str | None = None, error: str | None = None):
        self.path = path
        self.kind = kind  # template | manifest | gitignore
        self.content = content
        self.template = template
        self.error = error


def manifest_entries(facts: dict) -> list[dict]:
    entries = []
    for repo in facts["repos"]:
        entry = {"id": repo["id"], "purpose": repo["purpose"]}
        if repo["clone_url"] is not UNKNOWN:
            entry["clone_url"] = repo["clone_url"]
        entry["path"] = repo["path"]
        entry["instructions"] = repo["instructions"]
        if repo["root_commit"] is not UNKNOWN:
            entry["root_commit"] = repo["root_commit"]
        entries.append(entry)
    return entries


def nested_checkouts(facts: dict) -> list[str]:
    return [
        f"/{repo['path'].strip('/')}/" for repo in facts["repos"]
        if repo["path"] not in {".", ""} and not repo["path"].startswith("..")
    ]


def plan_manifest(facts: dict, ws: Workspace, advisories: list[str]) -> Planned:
    entries = manifest_entries(facts)
    current = ws.read(MANIFEST)
    if current is None:
        data = {"schema": SCHEMA, "workspace": facts["workspace"]["id"], "repos": entries}
        return Planned(MANIFEST, "manifest", dump_json(data).encode("utf-8"))
    try:
        data = json.loads(current.decode("utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("repos"), list):
            raise ValueError("repos must be a list")
    except (ValueError, UnicodeDecodeError) as exc:
        return Planned(MANIFEST, "manifest", None, error=f"existing {MANIFEST} cannot be merged ({exc}); fix it by hand")
    existing = {repo.get("id"): repo for repo in data["repos"] if isinstance(repo, dict)}
    additions = [entry for entry in entries if entry["id"] not in existing]
    for entry in entries:
        old = existing.get(entry["id"])
        if old is None:
            continue
        differing = sorted(key for key, value in entry.items() if old.get(key) != value)
        if differing:
            advisories.append(
                f"{MANIFEST}: entry {entry['id']!r} differs from the facts in {', '.join(differing)}; kept as is, edit it by hand if the facts are right"
            )
    fact_ids = {entry["id"] for entry in entries}
    for repo_id in existing:
        if repo_id not in fact_ids:
            advisories.append(f"{MANIFEST}: repo {repo_id!r} is not in the facts; kept as is")
    if not additions:
        return Planned(MANIFEST, "manifest", current)
    data["repos"] = list(data["repos"]) + additions
    return Planned(MANIFEST, "manifest", dump_json(data).encode("utf-8"))


def plan_gitignore(facts: dict, ws: Workspace) -> Planned:
    nested = nested_checkouts(facts)
    current = ws.read(".gitignore")
    if current is None:
        block = ""
        if nested:
            block = "\n# Repos checked out inside this workspace; each stays an independent Git checkout\n" + "\n".join(nested)
        return Planned(".gitignore", "gitignore", render_template("gitignore.tmpl", {"nested_checkouts": block}), "gitignore.tmpl")
    text = current.decode("utf-8", errors="replace")
    present = {line.strip().rstrip("/").lstrip("/") for line in text.splitlines()}
    wanted = [LOCAL, ".workspace/runs/"] + nested
    missing = [line for line in wanted if line.strip("/") not in present]
    if not missing:
        return Planned(".gitignore", "gitignore", current)
    addition = "# Workspace checkout overrides and nested checkouts\n" + "\n".join(missing) + "\n"
    separator = "" if not text or text.endswith("\n\n") else ("\n" if text.endswith("\n") else "\n\n")
    return Planned(".gitignore", "gitignore", (text + separator + addition).encode("utf-8"))


def plan_files(facts: dict, layout: dict, ws: Workspace, advisories: list[str]) -> list[Planned]:
    project = facts["project"]["name"]
    summary = facts["project"]["summary"]
    summary_text = summary if summary is not UNKNOWN else todo("describe the project in one or two sentences (facts: project.summary).")
    base = {"project_name": project, "project_summary": summary_text}
    planned: list[Planned] = []

    def add(path: str, template: str, slots: dict[str, str]) -> None:
        planned.append(Planned(path, "template", render_template(template, {**base, **slots}), template))

    tracker_rules = _tracker_rules(facts)
    tracker_section = "" if facts["tracker"] is None else "\n## Cross-repo work\n\n" + tracker_rules
    add("AGENTS.md", "AGENTS.md.tmpl", {
        "repo_map": _repo_map(facts),
        "where_to_look": _where_to_look(facts, layout, "AGENTS.md", ws),
        "tracker_section": tracker_section,
    })
    if facts["claude_import"]:
        add("CLAUDE.md", "CLAUDE.md.tmpl", {})

    repo_list = "\n".join(
        f"- `{repo['id']}`: {inline(repo['purpose'])}" + (f" (`{repo['clone_url']}`)" if repo["clone_url"] is not UNKNOWN else " (no shared remote; record its local checkout with `override`)")
        for repo in facts["repos"]
    )
    ws_url = facts["workspace"]["clone_url"]
    clone_step = "1. Clone this repo next to the repos you work on" + (f": `git clone {ws_url}`." if ws_url is not UNKNOWN else ".")
    layout_lines = [
        "- `AGENTS.md`: agent entry point and repo map",
        "- `.workspace/`: workspace configuration, internal metadata, and future workspace tooling",
    ]
    if facts["claude_import"]:
        layout_lines.append("- `CLAUDE.md`: imports `AGENTS.md`")
    layout_lines += [
        f"- `{layout['glossary']}`: project-wide terms",
        f"- `{MANIFEST}`: committed repo map with default checkout paths",
        f"- `{LOCAL}`: ignored machine-local overrides, created when needed",
        f"- `{layout['adr']}/`: decisions that bind several repos",
        f"- `{layout['conventions']}/`: working rules for every repo, including where each doc belongs",
        f"- `{layout['architecture']}/`: system context, containers, and deployment links",
        f"- `{layout['journeys']}/`: cross-repo Journeys",
        f"- `{RECORD}`: record of generated files, used to refresh them without overwriting edits",
    ]
    add("README.md", "README.md.tmpl", {
        "repo_list": repo_list, "clone_step": clone_step, "layout_list": "\n".join(layout_lines),
    })

    glossary = "\n".join(f"- **{entry['term']}**: {entry['definition']}" for entry in facts["glossary"]) or "No project-wide terms are recorded yet."
    add(layout["glossary"], "GLOSSARY.md.tmpl", {
        "glossary_entries": glossary, "repo_glossaries": _repo_docs(facts, "glossary", "Repo glossaries"),
    })

    planned.append(plan_manifest(facts, ws, advisories))
    planned.append(plan_gitignore(facts, ws))

    adr_dir = layout["adr"]
    adrs = ws.markdown_files(adr_dir, {"README.md", "INDEX.md", "index.md"})
    adr_index = "\n".join(f"- [{first_heading(ws.path(adr_dir) / name) or name}]({quote(name)})" for name in adrs) or "No project-level decisions are recorded yet."
    add(navigation_index(ws, adr_dir), "docs/adr/INDEX.md.tmpl", {
        "adr_index": adr_index, "repo_adrs": _repo_docs(facts, "adr", "Repo decisions"),
    })

    conv_dir = layout["conventions"]
    conventions = ["- [Workspace ownership](workspace-ownership.md): where each doc lives, how to link across repos, and how cross-repo work is tracked."]
    conventions += [
        f"- [{first_heading(ws.path(conv_dir) / name) or name}]({quote(name)})"
        for name in ws.markdown_files(conv_dir, {"README.md", "INDEX.md", "index.md", "workspace-ownership.md"})
    ]
    add(navigation_index(ws, conv_dir), "docs/conventions/INDEX.md.tmpl", {"conventions_index": "\n".join(conventions)})

    infra = facts["infrastructure"]
    rows = [
        f"| Project-wide terms | `{layout['glossary']}` in this workspace |",
        "| Terms used by one repo | that repo's `GLOSSARY.md` |",
        f"| Decisions that bind several repos | `{layout['adr']}/` in this workspace |",
        "| Decisions inside one repo | that repo's `docs/adr/` |",
        f"| Working rules for every repo | `{layout['conventions']}/` in this workspace |",
        "| A repo's operating and tracker guidance | that repo's `docs/agents/` |",
        "| Feature | the owning repo's `docs/features/` |",
        f"| Journey | `{layout['journeys']}/` in this workspace |",
        f"| System context (C1) and containers (C2) | `{layout['architecture']}/` in this workspace |",
        "| Components (C3) and selected code views (C4) | that repo's `docs/architecture/c3/` and `docs/architecture/c4/` |",
    ]
    if infra is UNKNOWN:
        rows.append("| Deployment diagrams and stack inventory | " + todo("name the repo that owns the IaC (facts: infrastructure).") + " |")
    elif infra is not None:
        rows.append(f"| Deployment diagram per environment | `docs/architecture/deployment/` in `{infra['repo']}`, which owns the IaC |")
        rows.append(f"| Stack or layer inventory with IaC links | `{infra['inventory']}` in `{infra['repo']}` |")
    docs_check = facts["docs_check"]
    add(f"{conv_dir}/workspace-ownership.md", "docs/conventions/workspace-ownership.md.tmpl", {
        "ownership_rows": "\n".join(rows),
        "agents_link": relative_link(f"{conv_dir}/workspace-ownership.md", "AGENTS.md"),
        "architecture_dir": f"`{layout['architecture']}/`",
        "link_check": f" Check links with `{docs_check}`." if docs_check is not UNKNOWN else "",
        "tracker_rules": tracker_rules,
    })

    arch = layout["architecture"]
    systems = system_files(facts, layout)
    if facts["systems"] is UNKNOWN:
        system_views = (
            f"- [System context (C1)]({relative_link(navigation_index(ws, arch), systems[0][1])}) · "
            f"[containers (C2)]({relative_link(navigation_index(ws, arch), systems[0][2])})"
        )
    else:
        system_views = "\n".join(
            f"- **{system['name']}**: [system context (C1)]({relative_link(navigation_index(ws, arch), c1)}) · "
            f"[containers (C2)]({relative_link(navigation_index(ws, arch), c2)})"
            for system, c1, c2 in systems
        )
    with_views = [repo for repo in facts["repos"] if "architecture" in repo["docs"]]
    without = [repo["id"] for repo in facts["repos"] if "architecture" not in repo["docs"]]
    repo_views = ["\n".join(f"- `{repo['id']}`: {repo_link(repo, facts, repo['docs']['architecture'])}" for repo in with_views)]
    if without:
        repo_views.append("No architecture views are recorded yet for " + ", ".join(f"`{r}`" for r in without) + ".")
    repo_views = [block for block in repo_views if block]
    produced = {PurePosixPath(path).name for _, c1, c2 in systems for path in (c1, c2)}
    other_docs = [
        f"- [{first_heading(ws.path(arch) / name) or name}]({quote(name)})"
        for name in ws.markdown_files(arch, {"README.md", "INDEX.md", "index.md"} | produced)
    ]
    if other_docs:
        system_views += "\n\nOther architecture docs in this folder:\n\n" + "\n".join(other_docs)
    add(navigation_index(ws, arch), "docs/architecture/INDEX.md.tmpl", {
        "system_views": system_views,
        "repo_views": "\n\n".join(repo_views),
        "deployment_section": _deployment_section(facts),
    })
    for system, c1, c2 in systems:
        c1_name, c2_name = PurePosixPath(c1).name, PurePosixPath(c2).name
        if system is None:
            name, description = project, todo("state the system boundary these views describe (facts: systems).")
            context = todo(f"record the people, external systems, and relationships around {project} (facts: systems).")
            containers = todo(f"record the containers inside {project} and the repo that owns each (facts: systems[].containers).")
        else:
            name = system["name"]
            description = system["description"] if system["description"] is not UNKNOWN else todo("describe what this system does and for whom.")
            context = _context_body(system)
            containers = _containers_body(system, facts)
        add(c1, "docs/architecture/c1-context.md.tmpl", {
            "system_name": name, "system_description": description, "context_body": context, "c2_file": c2_name,
        })
        add(c2, "docs/architecture/c2-containers.md.tmpl", {
            "system_name": name, "containers_body": containers, "c1_file": c1_name,
        })

    journeys_dir = layout["journeys"]
    generated = {f"{journey['id']}.md" for journey in facts["journeys"]}
    index = []
    for journey in facts["journeys"]:
        detail = journey["summary"] if journey["summary"] is not UNKNOWN else ""
        index.append(f"- [{journey['title']}]({journey['id']}.md)" + (f": {inline(detail)}" if detail else ""))
        if len(journey["features"]) < 2:
            advisories.append(f"journey {journey['id']!r} links {len(journey['features'])} Feature(s); a Journey connects two or more")
    index += [
        f"- [{first_heading(ws.path(journeys_dir) / name) or name}]({quote(name)})"
        for name in ws.markdown_files(journeys_dir, {"README.md", "INDEX.md", "index.md"} | generated)
    ]
    journey_index = "\n".join(index) or (
        "No Journeys are mapped yet. Map one from its trigger to its outcome, linking the Feature docs of each repo it crosses."
    )
    add(navigation_index(ws, journeys_dir), "docs/journeys/INDEX.md.tmpl", {
        "journey_index": journey_index, "repo_features": _repo_docs(facts, "features", "Feature docs by repo"),
    })
    for journey in facts["journeys"]:
        add(f"{journeys_dir}/{journey['id']}.md", "docs/journeys/journey.md.tmpl", _journey_body(journey, facts))
    return planned


# --------------------------------------------------------------------------
# Record and decisions


def check_metadata_layout(ws: Workspace, allow_legacy: bool = False) -> None:
    directory = ws.path(".workspace")
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        raise UsageError(".workspace must be a directory inside the workspace, not a symlink or file")
    if escapes(ws, RECORD):
        raise UsageError(f"{RECORD} points outside the workspace")
    legacy = [path for path in LEGACY_METADATA if os.path.lexists(ws.path(path))]
    if legacy and not allow_legacy:
        raise UsageError("legacy workspace metadata found: " + ", ".join(legacy) +
                         "; run the packaged scaffold's migrate --workspace WORKSPACE --json, review its plan, then add --apply")


def migrate_metadata(ws_root: Path, apply: bool) -> tuple[int, dict]:
    """Move legacy metadata explicitly; dry-run by default and never overwrite."""
    ws = Workspace(ws_root)
    check_metadata_layout(ws, allow_legacy=True)
    moves, conflicts = [], []
    record_content = None
    for source, target in LEGACY_METADATA.items():
        old = ws.path(source)
        if not os.path.lexists(old):
            continue
        if old.is_symlink() or not old.is_file():
            conflicts.append(f"{source}: expected a regular file; reconcile this path before migration")
        if os.path.lexists(ws.path(target)):
            conflicts.append(f"{target} already exists; reconcile duplicate metadata before migration")
        if old.is_file() and not old.is_symlink():
            try:
                data = json.loads(old.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    raise ValueError("expected an object")
                if target == RECORD:
                    files, adopted = data.get("files", {}), data.get("adopted", [])
                    if not isinstance(files, dict) or not isinstance(adopted, list) or not all(isinstance(p, str) for p in adopted):
                        raise ValueError("invalid scaffold record")
                    renamed = {LEGACY_METADATA.get(path, path): entry for path, entry in files.items()}
                    if len(renamed) != len(files):
                        raise ValueError("duplicate file entries after path migration")
                    data["files"] = renamed
                    data["adopted"] = [LEGACY_METADATA.get(path, path) for path in adopted]
                    record_content = dump_json(data).encode("utf-8")
            except (OSError, ValueError, UnicodeDecodeError) as exc:
                conflicts.append(f"{source}: cannot migrate JSON ({exc})")
        moves.append({"source": source, "path": target, "action": "move"})
    ignore = ws.read(".gitignore") or b""
    ignore_text = ignore.decode("utf-8", errors="replace")
    present = {line.strip().strip("/") for line in ignore_text.splitlines()}
    missing_ignores = [pattern for pattern in (LOCAL, ".workspace/runs/") if pattern.strip("/") not in present]
    if moves and missing_ignores:
        ignore_text += ("\n" if ignore_text and not ignore_text.endswith("\n") else "") + "\n".join(missing_ignores) + "\n"
    ignore_path = ws.path(".gitignore")
    if moves and (ignore_path.is_symlink() or (ignore_path.exists() and not ignore_path.is_file())):
        conflicts.append(".gitignore must be a regular file inside the workspace before migration")
    report = {"mode": "migrate", "workspace": str(ws_root), "applied": False,
              "actions": moves, "conflicts": conflicts,
              "gitignore_update": bool(moves and ignore_text.encode("utf-8") != ignore)}
    if conflicts:
        return EXIT_CONFLICT, report
    if apply and moves:
        try:
            ws.path(".workspace").mkdir(exist_ok=True)
            # Ignore personal metadata before moving it into the new location.
            if report["gitignore_update"]:
                ws.path(".gitignore").write_text(ignore_text, encoding="utf-8")
            for move in moves:
                target = ws.path(move["path"])
                if os.path.lexists(target):
                    raise OSError(f"{move['path']} appeared during migration; kept both files")
                ws.path(move["source"]).rename(target)
                if move["path"] == RECORD:
                    target.write_bytes(record_content)
            report["applied"] = True
        except OSError as exc:
            report["error"] = f"migration stopped ({exc}); completed moves are kept; review and rerun"
            return EXIT_USAGE, report
    return EXIT_OK, report


def migrate_indexes(ws_root: Path, apply: bool) -> tuple[int, dict]:
    """Plan explicit README -> INDEX moves only for untouched recorded navigation."""
    ws = Workspace(ws_root)
    check_metadata_layout(ws)
    record = load_record(ws) or {"files": {}, "adopted": []}
    layout = {key: value["path"] for key, value in inventory(ws_root)["layout"].items()}
    moves, conflicts = [], []
    for slot in ("adr", "conventions", "architecture", "journeys"):
        source, target = f"{layout[slot]}/README.md", f"{layout[slot]}/INDEX.md"
        old = ws.path(source)
        if not os.path.lexists(old):
            continue
        entry = record["files"].get(source)
        if old.is_symlink() or not old.is_file() or escapes(ws, source):
            conflicts.append(f"{source}: expected a regular file inside the workspace")
        elif not entry or sha256(old.read_bytes()) != entry.get("sha256"):
            conflicts.append(f"{source}: user-owned or customized; keep it or reconcile an explicit rename first")
        if os.path.lexists(ws.path(target)) or target in record["files"]:
            conflicts.append(f"{target} already exists or is recorded; reconcile competing indexes first")
        moves.append({"source": source, "path": target, "action": "move"})
    report = {"mode": "migrate-indexes", "workspace": str(ws_root), "applied": False,
              "actions": moves, "conflicts": conflicts, "gitignore_update": False}
    if conflicts:
        return EXIT_CONFLICT, report
    if apply and moves:
        try:
            for move in moves:
                target = ws.path(move["path"])
                if os.path.lexists(target):
                    raise OSError(f"{move['path']} appeared during migration; kept both files")
                ws.path(move["source"]).rename(target)
                entry = record["files"].pop(move["source"])
                if isinstance(entry.get("template"), str):
                    entry["template"] = str(PurePosixPath(entry["template"]).with_name(PurePosixPath(entry["template"]).name.replace("README", "INDEX")))
                record["files"][move["path"]] = entry
                # Record each completed move so a filesystem failure can be resumed safely.
                ws.path(RECORD).write_text(dump_json(record), encoding="utf-8")
            report["applied"] = True
        except OSError as exc:
            report["error"] = f"index migration stopped ({exc}); completed moves are kept; review the scaffold record and rerun"
            return EXIT_USAGE, report
    return EXIT_OK, report


def load_record(ws: Workspace) -> dict | None:
    data = ws.read(RECORD)
    if data is None:
        return None
    try:
        record = json.loads(data.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise UsageError(f"{RECORD} is not valid JSON: {exc}") from exc
    if not isinstance(record, dict) or not isinstance(record.get("files", {}), dict) or not isinstance(record.get("adopted", []), list):
        raise UsageError(f"{RECORD} has an unexpected shape")
    record.setdefault("files", {})
    record.setdefault("adopted", [])
    layout = record.get("layout", {})
    if not isinstance(layout, dict) or not all(
        key in LAYOUT_DEFAULTS and isinstance(value, str) and inside_relative(value) for key, value in layout.items()
    ):
        raise UsageError(f"{RECORD}: layout must map {', '.join(LAYOUT_DEFAULTS)} to paths inside the workspace")
    for path in list(record["files"]) + record["adopted"]:
        if not isinstance(path, str) or not inside_relative(path):
            raise UsageError(f"{RECORD}: {path!r} is not a path inside the workspace")
    return record


def blocked_parent(ws: Workspace, rel: str) -> str | None:
    """The first ancestor of rel that exists but is not a directory."""
    parts = PurePosixPath(rel).parts[:-1]
    for depth in range(1, len(parts) + 1):
        parent = "/".join(parts[:depth])
        if ws.exists(parent) and not ws.path(parent).is_dir():
            return parent
    return None


def escapes(ws: Workspace, rel: str) -> bool:
    """True when rel resolves outside the workspace root, e.g. through a symlinked folder."""
    root = os.path.realpath(str(ws.root))
    target = os.path.realpath(str(ws.path(rel)))
    return os.path.commonpath([root, target]) != root


def decide(item: Planned, ws: Workspace, record: dict, options) -> dict:
    path = item.path
    action = {"path": path, "kind": item.kind}
    entry = record["files"].get(path)
    current = ws.read(path)
    if item.error:
        return {**action, "action": "conflict", "reason": item.error}
    parent = blocked_parent(ws, path)
    if parent is not None:
        return {**action, "action": "conflict", "reason": f"{parent} is a file where a folder is needed; move it aside"}
    if escapes(ws, path):
        return {**action, "action": "conflict", "reason": "resolves outside the workspace (through a symlink); kept as is"}
    proposed_hash = sha256(item.content)
    if path in record["adopted"]:
        return {**action, "action": "preserve", "reason": "adopted: user-owned by request"}
    if ws.path(path).is_symlink():
        # A symlink is a user choice (CLAUDE.md -> AGENTS.md is common). Writing
        # through it would replace its target, so only an explicit --overwrite
        # touches it, and then the link itself is replaced.
        link = os.readlink(ws.path(path))
        if path in options.overwrite:
            return {**action, "action": "overwrite", "reason": f"symlink to {link} replaced with a regular file by request; {link} is left as is"}
        return {**action, "action": "preserve", "reason": f"symlink to {link}; kept as is and never written through (--overwrite {path} replaces the link with a regular file)"}
    if current is None:
        if ws.exists(path):
            return {**action, "action": "conflict", "reason": "a non-file is in the way"}
        if entry and not options.include_deleted:
            return {**action, "action": "deleted", "reason": "generated earlier and since removed; pass --include-deleted to restore"}
        return {**action, "action": "create", "reason": "missing"}
    current_hash = sha256(current)
    if item.kind in {"manifest", "gitignore"}:
        if current_hash == proposed_hash:
            return {**action, "action": "unchanged", "reason": "already contains the required entries"}
        return {**action, "action": "merge", "reason": "appends missing entries; existing content kept"}
    if current_hash == proposed_hash:
        return {**action, "action": "unchanged", "reason": "matches the generated content"}
    if path in options.overwrite:
        return {**action, "action": "overwrite", "reason": "replaced with generated content by request"}
    if path in options.adopt:
        return {**action, "action": "adopt", "reason": "kept as is and no longer managed, by request"}
    if entry is None:
        return {**action, "action": "preserve", "reason": "user-owned: not generated by the scaffold"}
    if current_hash == entry.get("sha256"):
        return {**action, "action": "update", "reason": "generated earlier and untouched; refreshed"}
    if proposed_hash == entry.get("sha256"):
        return {**action, "action": "customized", "reason": "edited since generated; generator output unchanged, so kept"}
    if path in options.resolve:
        return {**action, "action": "resolve", "reason": "conflict marked resolved: current content kept, new generated content becomes the base"}
    return {**action, "action": "conflict", "reason": "edited since generated, and the generated content changed; kept as is"}


def build_record(record: dict, facts_raw: dict, layout: dict, planned: list[Planned], actions: list[dict]) -> dict:
    files = dict(record["files"])
    adopted = list(record["adopted"])
    by_path = {item.path: item for item in planned}
    def entry_for(item: Planned) -> dict:
        entry = {"kind": item.kind, "sha256": sha256(item.content)}
        if item.kind == "template" and item.template:
            entry["template"] = item.template
        return entry

    for action in actions:
        path = action["path"]
        item = by_path.get(path)
        if action["action"] in DECIDED or action["action"] == "resolve":
            files[path] = entry_for(item)
        elif action["action"] == "unchanged" and item is not None and item.content is not None:
            files[path] = entry_for(item)
        elif action["action"] == "adopt":
            files.pop(path, None)
            if path not in adopted:
                adopted.append(path)
        elif action["action"] == "deleted" and item is None:
            files.pop(path, None)
    return {
        "schema": SCHEMA,
        "generator": "workspace-repo scaffold",
        "template_version": TEMPLATE_VERSION,
        "layout": layout,
        "facts": facts_raw,
        "files": {path: files[path] for path in sorted(files)},
        "adopted": sorted(adopted),
    }


def find_todos(ws: Workspace, planned: list[Planned], actions: list[dict]) -> list[dict]:
    results = []
    by_path = {item.path: item for item in planned}
    for action in actions:
        item = by_path.get(action["path"])
        if item is None:
            continue
        content = item.content if action["action"] in DECIDED and item.content is not None else ws.read(action["path"])
        if content is None:
            continue
        for number, line in enumerate(content.decode("utf-8", errors="replace").splitlines(), start=1):
            if TODO in line:
                results.append({"path": action["path"], "line": number, "text": todo_text(line.split(TODO, 1)[1].strip())})
    return results


def todo_text(rest: str) -> str:
    """The emitted TODO message at the start of rest; else the text up to the table cell's end."""
    known = [message for message in EMITTED_TODOS if rest.startswith(message)]
    if known:
        return max(known, key=len)
    return re.split(r"(?<!\\)\|", rest, maxsplit=1)[0].strip()


def advise_user_owned(ws: Workspace, facts: dict, layout: dict, actions: list[dict], advisories: list[str]) -> None:
    by_path = {action["path"]: action["action"] for action in actions}
    kept = {"preserve", "customized", "conflict"}
    if by_path.get("README.md") in kept:
        text = (ws.read("README.md") or b"").decode("utf-8", errors="replace")
        if not all(name in text for name in (MANIFEST, LOCAL, "AGENTS.md")):
            advisories.append("README.md lacks portable checkout setup; explain shared defaults, ignored local overrides, and the AGENTS.md checkout instructions")
    glossary = layout["glossary"]
    if by_path.get(glossary) in kept:
        text = (ws.read(glossary) or b"").decode("utf-8", errors="replace").casefold()
        for entry in facts["glossary"]:
            if entry["term"].casefold() not in text:
                advisories.append(f"{glossary} does not define {entry['term']!r} from the facts; add it by hand, since the file is kept as is")
    if by_path.get("AGENTS.md") in kept:
        text = (ws.read("AGENTS.md") or b"").decode("utf-8", errors="replace")
        if not all(needle in text for needle in (MANIFEST, LOCAL, "rev-parse --show-toplevel", "remote -v")):
            advisories.append("AGENTS.md lacks self-contained checkout resolution; explain shared defaults, local override precedence, and Git root and remote validation without requiring a skill")
        for repo in facts["repos"]:
            if repo["id"] not in text:
                advisories.append(f"AGENTS.md does not mention repo {repo['id']!r}; add it to the repo map with its instruction files")
            else:
                for name in repo["instructions"]:
                    if name not in text:
                        advisories.append(f"AGENTS.md does not point to {repo['id']}'s instruction file {name}")
    if by_path.get("CLAUDE.md") in kept:
        text = (ws.read("CLAUDE.md") or b"").decode("utf-8", errors="replace")
        same_file = os.path.realpath(ws.path("CLAUDE.md")) == os.path.realpath(ws.path("AGENTS.md"))
        if "@AGENTS.md" not in text and not same_file:
            advisories.append("CLAUDE.md does not import AGENTS.md (@AGENTS.md)")


def checkout_dirs(ws: Workspace, facts: dict) -> dict[str, Path]:
    """Each repo's checkout folder (override, else default path) when it exists; read-only and best effort."""
    try:
        local = json.loads((ws.read(LOCAL) or b"{}").decode("utf-8")).get("repos", {})
    except (ValueError, UnicodeDecodeError, AttributeError):
        local = {}
    found = {}
    for repo in facts["repos"]:
        override = local.get(repo["id"]) if isinstance(local, dict) else None
        raw = override["path"] if isinstance(override, dict) and isinstance(override.get("path"), str) else repo["path"]
        path = Path(os.path.expanduser(raw))
        path = path if path.is_absolute() else ws.root / path
        if path.is_dir():
            found[repo["id"]] = path
    return found


def advise_links(ws: Workspace, facts: dict, advisories: list[str]) -> None:
    """Flag a generated link to a repo-relative doc that its checkout does not have."""
    links: list[tuple[str, str, str]] = []
    for repo in facts["repos"]:
        links += [(f"repos.{repo['id']}.docs.{key}", repo["id"], value) for key, value in repo["docs"].items()]
    infra = facts["infrastructure"]
    if isinstance(infra, dict):
        for env in infra["environments"] if infra["environments"] is not UNKNOWN else []:
            if env["doc"] is not UNKNOWN:
                links.append((f"environment {env['name']!r}", infra["repo"], env["doc"]))
        links.append(("infrastructure.inventory", infra["repo"], infra["inventory"]))
    for journey in facts["journeys"]:
        links += [(f"journey {journey['id']!r} feature {feature['name']!r}", feature["repo"], feature["doc"]) for feature in journey["features"]]
    checkouts = checkout_dirs(ws, facts)
    for label, repo_id, rel in links:
        if repo_id in checkouts and not (checkouts[repo_id] / rel).exists():
            advisories.append(f"{label} links `{rel}`, which is not in the `{repo_id}` checkout; fix the path or write the doc")


def run(mode: str, ws_root: Path, facts_path: Path | None, options) -> tuple[int, dict]:
    EMITTED_TODOS.clear()
    ws = Workspace(ws_root)
    check_metadata_layout(ws)
    record = load_record(ws)
    if facts_path is not None:
        try:
            facts_raw = json.loads(facts_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise UsageError(f"cannot read facts {facts_path}: {exc}") from exc
    elif record is not None and isinstance(record.get("facts"), dict):
        facts_raw = record["facts"]
    else:
        raise UsageError("no facts: pass --facts FILE (none are recorded in this workspace)")
    try:
        facts = normalize_facts(facts_raw)
    except FactsError as exc:
        raise UsageError(f"invalid facts: {exc}") from exc

    if mode == "create" and record is not None:
        return EXIT_EXISTS, {"error": f"{RECORD} already exists: this workspace was scaffolded before; use plan/apply"}
    base_record = record or {"files": {}, "adopted": []}
    layout, origin = resolve_layout(facts, record, ws)
    advisories: list[str] = []
    planned = plan_files(facts, layout, ws, advisories)
    for slot in ("adr", "conventions", "architecture", "journeys"):
        old, modern = f"{layout[slot]}/README.md", f"{layout[slot]}/INDEX.md"
        if ws.exists(old):
            advisories.append(f"{old} is a legacy navigation index; retained without creating a competing INDEX.md. Use migrate-indexes to review an ownership-safe rename")
            if ws.exists(modern):
                advisories.append(f"both {old} and {modern} exist; review their roles and keep one canonical navigation index")
    if ws.exists(LEGACY_RESOLVER):
        advisories.append(f"{LEGACY_RESOLVER} is a legacy workspace copy; kept as is. Use the self-contained checkout instructions or optional packaged resolver, review local customizations, and remove the copy when ready")
    advise_links(ws, facts, advisories)
    paths = [item.path for item in planned]
    duplicates = sorted({p for p in paths if paths.count(p) > 1})
    if duplicates:
        raise UsageError(f"layout maps several generated files to the same path: {', '.join(duplicates)}")
    actions = [decide(item, ws, base_record, options) for item in planned]
    orphans = sorted(set(base_record["files"]) - set(paths))
    for path in orphans:
        action = {"path": path, "kind": base_record["files"][path].get("kind", "template")}
        if not ws.exists(path):
            actions.append({**action, "action": "deleted", "reason": "no longer produced by these facts and since removed; dropped from the record"})
        elif path in options.adopt:
            actions.append({**action, "action": "adopt", "reason": "no longer produced; kept as is and no longer managed, by request"})
        else:
            actions.append({**action, "action": "orphaned",
                            "reason": "generated earlier but no longer produced by these facts; kept, remove it by hand or --adopt it"})
    known = set(paths) | set(orphans)
    unknown = sorted((set(options.overwrite) | set(options.resolve) | set(options.adopt)) - known)
    if unknown:
        raise UsageError(f"not a file this scaffold manages or would generate: {', '.join(unknown)}")
    advise_user_owned(ws, facts, layout, actions, advisories)

    if mode == "create":
        # A repo started with only a README (or LICENSE, which is never generated) is still new:
        # the README is kept as user-owned, like .gitignore is merged.
        blocking = [
            a for a in actions
            if a["action"] != "create" and a["kind"] != "gitignore" and not (a["path"] == "README.md" and a["action"] == "preserve")
        ]
        if blocking:
            report = {
                "error": "the target already has workspace content; run plan, then apply, to update it in place",
                "existing": [a["path"] for a in blocking],
            }
            return EXIT_EXISTS, report

    by_path = {item.path: item for item in planned}
    if options.diff:
        for action in actions:
            item = by_path.get(action["path"])
            if action["action"] in {"update", "merge", "conflict", "overwrite"} and item is not None and item.content is not None:
                current = (ws.read(action["path"]) or b"").decode("utf-8", errors="replace")
                action["diff"] = "".join(difflib.unified_diff(
                    current.splitlines(keepends=True), item.content.decode("utf-8").splitlines(keepends=True),
                    fromfile=f"current/{action['path']}", tofile=f"generated/{action['path']}",
                ))
    applied = mode in {"create", "apply"}
    failures: list[str] = []
    if applied:
        for action in actions:
            if action["action"] in DECIDED:
                target = ws.path(action["path"])
                try:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if target.is_symlink():
                        target.unlink()  # replace the link itself, never write through it
                    target.write_bytes(by_path[action["path"]].content)
                except OSError as exc:
                    reason = exc.strerror or str(exc)
                    failures.append(f"{action['path']}: {reason}")
                    action["action"], action["reason"] = "failed", f"could not be written ({reason}); not recorded"
        # Record whatever was written, so a rerun after a partial failure stays accurate.
        new_record = dump_json(build_record(base_record, facts_raw, layout, planned, actions)).encode("utf-8")
        try:
            if ws.read(RECORD) != new_record:
                ws.path(RECORD).parent.mkdir(parents=True, exist_ok=True)
                ws.path(RECORD).write_bytes(new_record)
        except OSError as exc:
            failures.append(f"{RECORD}: {exc.strerror or exc}")

    todos = find_todos(ws, planned, actions)
    conflicts = [a["path"] for a in actions if a["action"] == "conflict"]
    summary: dict[str, int] = {}
    for action in actions:
        summary[action["action"]] = summary.get(action["action"], 0) + 1
    report = {
        "schema": SCHEMA,
        "mode": mode,
        "applied": applied,
        "workspace": str(ws_root),
        "template_version": TEMPLATE_VERSION,
        "recorded_template_version": (record or {}).get("template_version"),
        "layout": {key: {"path": layout[key], "from": origin[key]} for key in LAYOUT_DEFAULTS},
        "actions": actions,
        "conflicts": conflicts,
        "advisories": advisories,
        "todos": todos,
        "summary": {key: summary[key] for key in sorted(summary)},
    }
    if failures:
        report["error"] = "some files could not be written: " + "; ".join(failures)
        return EXIT_USAGE, report
    return (EXIT_CONFLICT if conflicts else EXIT_OK), report


def inventory(ws_root: Path) -> dict:
    ws = Workspace(ws_root)
    check_metadata_layout(ws)
    record = load_record(ws)
    recorded_layout = (record or {}).get("layout", {})
    layout = {}
    for key, default in LAYOUT_DEFAULTS.items():
        if key in recorded_layout:
            layout[key] = {"path": recorded_layout[key], "from": "record"}
        else:
            found = next((actual for c in LAYOUT_CANDIDATES[key] if (actual := ws.actual(c)) is not None), None)
            origin = "default (absent)" if found is None else ("default" if found == default else "detected")
            layout[key] = {"path": found or default, "from": origin}
    paths = ["AGENTS.md", "CLAUDE.md", "README.md", layout["glossary"]["path"], ".gitignore", MANIFEST,
             navigation_index(ws, layout["adr"]["path"]), navigation_index(ws, layout["conventions"]["path"]),
             f"{layout['conventions']['path']}/workspace-ownership.md", navigation_index(ws, layout["architecture"]["path"]),
             navigation_index(ws, layout["journeys"]["path"])]
    if ws.exists(LEGACY_RESOLVER):
        paths.append(LEGACY_RESOLVER)
    files = (record or {}).get("files", {})
    for path in files:
        if path not in paths:
            paths.append(path)
    entries = []
    for path in paths:
        current = ws.read(path)
        entry = files.get(path)
        if path in (record or {}).get("adopted", []):
            status = "adopted" if current is not None else "missing"
        elif current is None:
            status = "deleted" if entry else "missing"
        elif entry is None:
            status = "user-owned"
        elif sha256(current) == entry.get("sha256"):
            status = "generated"
        else:
            status = "customized"
        entries.append({"path": path, "status": status})
    manifest: dict = {"present": ws.read(MANIFEST) is not None, "valid": False, "repos": []}
    skeleton_repos = []
    manifest_workspace = None
    if manifest["present"]:
        try:
            data = json.loads(ws.read(MANIFEST).decode("utf-8"))
            manifest["repos"] = [repo.get("id") for repo in data.get("repos", [])]
            manifest["valid"] = True
            if isinstance(data.get("workspace"), str) and ID_RE.match(data["workspace"]):
                manifest_workspace = data["workspace"]
            for repo in data.get("repos", []):
                skeleton_repos.append({key: repo[key] for key in ("id", "purpose", "clone_url", "path", "instructions", "root_commit") if key in repo})
        except (ValueError, AttributeError, UnicodeDecodeError):
            pass
    gitignore = (ws.read(".gitignore") or b"").decode("utf-8", errors="replace")
    ignores_local = any(line.strip().strip("/") == LOCAL for line in gitignore.splitlines())
    ignores_runs = any(line.strip().strip("/") == ".workspace/runs" for line in gitignore.splitlines())
    if record is not None and isinstance(record.get("facts"), dict):
        skeleton, source = record["facts"], "record"
    else:
        skeleton = {
            "schema": SCHEMA,
            "project": {"name": todo("project name"), "summary": todo("one or two sentences")},
            "repos": skeleton_repos,
        }
        if manifest_workspace:
            skeleton["workspace"] = {"id": manifest_workspace}
        if any(layout[key]["from"] == "detected" for key in layout):
            skeleton["layout"] = {key: value["path"] for key, value in layout.items() if value["from"] == "detected"}
        source = "manifest" if skeleton_repos else "empty"
    return {
        "schema": SCHEMA,
        "workspace": str(ws_root),
        "scaffolded": record is not None,
        "recorded_template_version": (record or {}).get("template_version"),
        "template_version": TEMPLATE_VERSION,
        "layout": layout,
        "files": entries,
        "manifest": manifest,
        "gitignore_ignores_local": ignores_local,
        "gitignore_ignores_runs": ignores_runs,
        "local_overrides_present": ws.read(LOCAL) is not None,
        "facts_skeleton_source": source,
        "facts_skeleton": skeleton,
    }


# --------------------------------------------------------------------------
# CLI


def print_report(report: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return
    if "error" in report and "actions" not in report:
        print(f"error: {report['error']}", file=sys.stderr)
        for path in report.get("existing", []):
            print(f"  exists: {path}", file=sys.stderr)
        return
    if report.get("mode") in {"migrate", "migrate-indexes"}:
        print(f"workspace: {report['workspace']} (metadata migration, {'applied' if report['applied'] else 'planned'})")
        for move in report["actions"]:
            print(f"  move {move['source']} -> {move['path']}")
        if report["gitignore_update"]:
            print(f"  .gitignore: add {LOCAL}")
        for conflict in report["conflicts"]:
            print(f"  conflict: {conflict}")
        if report.get("error"):
            print(report["error"], file=sys.stderr)
        return
    if "files" in report and "actions" not in report:
        print(f"workspace: {report['workspace']} ({'scaffolded' if report['scaffolded'] else 'not scaffolded'})")
        for key, value in report["layout"].items():
            print(f"  layout {key:<12} {value['path']} ({value['from']})")
        for entry in report["files"]:
            print(f"  {entry['status']:<11} {entry['path']}")
        print(f"  manifest: {'valid' if report['manifest']['valid'] else 'absent or invalid'}; repos: {', '.join(map(str, report['manifest']['repos'])) or 'none'}")
        print(f"  .gitignore ignores {LOCAL}: {'yes' if report['gitignore_ignores_local'] else 'no'}")
        return
    verb = "applied" if report["applied"] else "planned"
    print(f"workspace: {report['workspace']} ({report['mode']}, {verb})")
    recorded = report["recorded_template_version"]
    print(f"template version: {report['template_version']}" + (f" (recorded {recorded})" if recorded else ""))
    for key, value in report["layout"].items():
        print(f"  layout {key:<12} {value['path']} ({value['from']})")
    width = max(len(a["action"]) for a in report["actions"])
    for action in report["actions"]:
        print(f"  {action['action']:<{width}}  {action['path']}  ({action['reason']})")
        if action.get("diff"):
            print("    " + action["diff"].replace("\n", "\n    ").rstrip())
    for advisory in report["advisories"]:
        print(f"advisory: {advisory}")
    for item in report["todos"]:
        print(f"todo: {item['path']}:{item['line']} {item['text']}")
    print("summary: " + ", ".join(f"{count} {name}" for name, count in report["summary"].items())
          + f"; {len(report['todos'])} todo(s), {len(report['conflicts'])} conflict(s)")
    if "error" in report:
        print(f"error: {report['error']}", file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a workspace repo from project facts, or update one without overwriting edits.",
        epilog="Exit codes: 0 ok, 1 conflicts remain, 2 usage or invalid facts, 3 create refused (existing content).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--workspace", type=Path, default=Path.cwd(), help="workspace repo root (default: current directory)")
        p.add_argument("--json", action="store_true", help="machine-readable report")

    create = sub.add_parser("create", help="scaffold a new workspace")
    common(create)
    create.add_argument("--facts", type=Path, required=True)
    for name, help_text in (("plan", "dry run: report what apply would change"), ("apply", "fill gaps and refresh untouched generated files")):
        p = sub.add_parser(name, help=help_text)
        common(p)
        p.add_argument("--facts", type=Path, help="facts JSON (default: the facts recorded in the workspace)")
        p.add_argument("--include-deleted", action="store_true", help="recreate generated files that were deleted")
        p.add_argument("--overwrite", action="append", default=[], metavar="PATH", help="replace this customized file with generated content")
        p.add_argument("--resolve", action="append", default=[], metavar="PATH", help="mark this conflict resolved by hand (keep content)")
        p.add_argument("--adopt", action="append", default=[], metavar="PATH", help="keep this file as user-owned; stop managing it")
        p.add_argument("--diff", action="store_true", help="include diffs for updates, merges, and conflicts")
    inv = sub.add_parser("inventory", help="classify an existing workspace's files; print a facts skeleton")
    common(inv)
    migration = sub.add_parser("migrate", help="plan migration of legacy root metadata into .workspace")
    common(migration)
    migration.add_argument("--apply", action="store_true", help="apply the reviewed metadata migration")
    indexes = sub.add_parser("migrate-indexes", help="plan ownership-safe internal README index renames")
    common(indexes)
    indexes.add_argument("--apply", action="store_true", help="apply reviewed navigation index moves")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    ws_root = Path(os.path.normpath(os.path.abspath(os.path.expanduser(str(args.workspace)))))
    try:
        if args.command in {"migrate", "migrate-indexes"}:
            if not ws_root.is_dir():
                raise UsageError(f"{ws_root} is not a directory")
            migrate = migrate_metadata if args.command == "migrate" else migrate_indexes
            code, report = migrate(ws_root, args.apply)
            print_report(report, args.json)
            return code
        if args.command == "inventory":
            if not ws_root.is_dir():
                raise UsageError(f"{ws_root} is not a directory")
            print_report(inventory(ws_root), args.json)
            return EXIT_OK
        if args.command == "create":
            # The folder is made only when the first file is written, so a refused
            # or invalid create leaves nothing behind.
            args.include_deleted, args.overwrite, args.resolve, args.adopt, args.diff = False, [], [], [], False
        elif not ws_root.is_dir():
            raise UsageError(f"{ws_root} is not a directory")
        for flag in ("overwrite", "resolve", "adopt"):
            setattr(args, flag, {norm_rel(p) for p in getattr(args, flag)})
        code, report = run(args.command, ws_root, args.facts, args)
    except UsageError as exc:
        print_report({"error": str(exc)}, args.json)
        return EXIT_USAGE
    print_report(report, args.json)
    return code


if __name__ == "__main__":
    sys.exit(main())
