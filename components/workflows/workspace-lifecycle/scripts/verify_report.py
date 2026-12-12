#!/usr/bin/env python3
"""Validate Workspace Lifecycle reports and inspect declared artifacts read-only.

Standard library only. Exit 0 means a valid report/check, not necessarily completed
work: always inspect the report's outcome. Semantic evidence and reviewer identity
still require human/agent review; this script cannot establish either by itself.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
from urllib.parse import unquote, urlsplit

DIMENSIONS = ("evidence", "ownership", "navigation", "verification", "portability", "maintainability")
KINDS = {"entry", "index", "glossary", "adr", "convention", "architecture", "implementation", "feature", "journey", "metadata"}
ACTIONS = {"created", "updated", "renamed", "preserved", "observed", "retired", "proposed"}
AGREEMENT = {"accepted", "proposed", "rejected", "deprecated", "superseded", "user-supplied", "unknown"}
SUBSTANTIVE = KINDS - {"entry", "index", "metadata"}
SETUP_ENTRY_PATHS = {"readme": "README.md", "agents": "AGENTS.md", "claude": "CLAUDE.md"}
SHARED_METADATA_PATHS = (".workspace/repos.json", ".workspace/scaffold.json")
SETUP_COLLECTIONS = {"adr": "adr", "conventions": "convention", "features": "feature", "journeys": "journey"}
SETUP_ARCHITECTURE_FAMILIES = {"c1", "c2", "c3", "c4"}
SETUP_FAMILY_KINDS = {**dict.fromkeys(SETUP_ENTRY_PATHS, "entry"), **SETUP_COLLECTIONS,
                      **dict.fromkeys(SETUP_ARCHITECTURE_FAMILIES, "architecture"),
                      "glossary": "glossary", "metadata": "metadata"}
SETUP_SHARED_FAMILIES = set(SETUP_ENTRY_PATHS) | {"glossary", "adr", "conventions"}
SETUP_WORKSPACE_FAMILIES = SETUP_SHARED_FAMILIES | {"c1", "c2", "journeys", "metadata"}
SETUP_CHILD_FAMILIES = SETUP_SHARED_FAMILIES | {"c3", "c4", "features"}
ATTEMPT_STATUSES = {"passed", "failed", "unverified"}
PLANNED_MODES = ("update", "discover")
PROOF_LEVELS = ("source", "runtime")
EXTERNAL_FINDINGS = {
    "update": {"product-regression"},
    "discover": {"product-regression", "documentation-drift", "confirmed-anomaly"},
}
WRITE_ACTIONS = {"created", "updated", "renamed", "retired"}
LOCAL_OVERRIDES = {".workspace/local.json", "workspace.local.json"}
GIT_ENV_DROP = {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR", "GIT_PREFIX", "GIT_NAMESPACE"}
LINK = re.compile(r"(?<!!)\[[^\]]*\]\((<[^>]+>|[^\s)]+)(?:\s+[\"'][^\n]*?[\"'])?\)")
FENCE = re.compile(r"^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?^[ \t]*\1[ \t]*$", re.M | re.S)
COMMENT = re.compile(r"<!--.*?-->", re.S)
MARKDOWN_HEADING = re.compile(r"^#{1,6}(?:\s|$)")


class InputError(ValueError):
    pass


def json_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=json_object,
                          parse_constant=lambda value: (_ for _ in ()).throw(ValueError(f"non-finite JSON number: {value}")))
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as exc:
        raise InputError(f"cannot read JSON: {exc}") from exc


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def evidence(value):
    return isinstance(value, list) and bool(value) and all(nonempty(item) for item in value)


def relative_path(value):
    if not nonempty(value) or "\\" in value or value.startswith(("/", "~")) or re.match(r"^[A-Za-z]:", value):
        return False
    parts = PurePosixPath(value).parts
    return bool(parts) and value not in {".", ""} and ".." not in parts


def member(root, rel):
    target = (root / rel).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError:
        raise InputError(f"artifact path escapes its owning repository: {rel}")
    return target


def roots_from_args(values):
    roots = {}
    for value in values:
        name, sep, path = value.partition("=")
        if not sep or not nonempty(name) or not nonempty(path) or name in roots:
            raise InputError("--repo-root must be a unique ID=PATH")
        root = Path(path).expanduser().resolve()
        if not root.is_dir():
            raise InputError(f"repository root is not a directory: {name}")
        roots[name] = root
    return roots


def git_result(root, *args):
    env = {key: value for key, value in os.environ.items() if key not in GIT_ENV_DROP}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, env=env, timeout=20)


def git_read(root, *args):
    result = git_result(root, *args)
    if result.returncode:
        raise InputError(f"cannot inspect Git state for {root.name}: {result.stderr.strip()}")
    return result.stdout.rstrip("\n")


def git_revision(root, allow_unborn=False):
    result = git_result(root, "rev-parse", "--verify", "HEAD")
    if result.returncode == 0:
        return result.stdout.strip()
    if allow_unborn:
        status = git_read(root, "status", "--porcelain=v2", "--branch", "--untracked-files=no")
        if "# branch.oid (initial)" in status.splitlines():
            return "unborn"
    raise InputError(f"cannot inspect Git revision for {root.name}: {result.stderr.strip()}")


def snapshot(roots):
    def traversal_error(error):
        raise InputError(f"cannot inspect snapshot subtree: {error}")

    repos = {}
    for repo, root in roots.items():
        files = {".": {"kind": "directory", "mode": stat.S_IMODE(root.stat().st_mode)}}
        other_roots = set(roots.values()) - {root}
        for directory, directories, names in os.walk(root, followlinks=False, onerror=traversal_error):
            directories[:] = sorted(name for name in directories
                                    if name != ".git" and Path(directory) / name not in other_roots)
            paths = [Path(directory) / name for name in sorted(names) if name != ".git"]
            paths += [Path(directory) / name for name in directories]
            for path in paths:
                rel = path.relative_to(root).as_posix()
                mode = stat.S_IMODE(path.lstat().st_mode)
                if path.is_symlink():
                    digest = hashlib.sha256(os.fsencode(os.readlink(path))).hexdigest()
                    files[rel] = {"kind": "symlink", "sha256": digest, "mode": mode}
                elif path.is_file():
                    files[rel] = {"kind": "file", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "mode": mode}
                elif path.is_dir():
                    files[rel] = {"kind": "directory", "mode": mode}
                else:
                    raise InputError(f"cannot snapshot non-regular source file: {repo}:{rel}")
        if Path(git_read(root, "rev-parse", "--show-toplevel")).resolve() != root.resolve():
            raise InputError(f"snapshot root is not a repository checkout root: {repo}")
        revision = git_revision(root, allow_unborn=True)
        branch = (git_read(root, "symbolic-ref", "--short", "HEAD") if revision == "unborn"
                  else git_read(root, "rev-parse", "--abbrev-ref", "HEAD"))
        # Hash logical entries rather than stat-cache bytes. The cached diff
        # distinguishes intent-to-add from a staged empty file.
        index = [
            git_read(root, "-c", "core.quotePath=true", "ls-files", "--stage", "-v"),
            git_read(root, "-c", "core.quotePath=true", "diff", "--cached", "--raw", "--no-renames",
                     "--no-ext-diff", "--ita-invisible-in-index"),
        ]
        repos[repo] = {"root": str(root), "revision": revision, "branch": branch,
                       "index_sha256": hashlib.sha256(json.dumps(index).encode("utf-8")).hexdigest(),
                       "status": git_read(root, "status", "--porcelain=v1", "--untracked-files=all"),
                       "files": files}
    return {"schema": 1, "repos": repos}


def validate(report, roots=None, baseline=None, setup_plan=None, mode_plan=None):
    roots = roots or {}
    errors, warnings = [], []

    def fail(code, location, message):
        errors.append({"code": code, "location": location, "message": message})

    def need(condition, location, message, code="shape"):
        if not condition:
            fail(code, location, message)
        return bool(condition)

    if not isinstance(report, dict):
        fail("shape", "$", "report must be an object")
        return result(report, errors, warnings, roots, baseline)
    need(type(report.get("schema")) is int and report.get("schema") == 1, "schema", "schema must be 1")
    mode, outcome = report.get("mode"), report.get("outcome")
    need(mode in {"setup", "update", "discover"} if isinstance(mode, str) else False, "mode", "unknown mode")
    need(outcome in {"complete", "partial", "blocked"} if isinstance(outcome, str) else False, "outcome", "unknown outcome")
    complete = outcome == "complete"
    sequences = {}
    for key in ("scope", "artifacts", "checks", "findings"):
        value = report.get(key)
        if need(isinstance(value, list), key, "must be an array"):
            sequences[key] = value
        else:
            sequences[key] = []
    scope = {}
    need(bool(sequences["scope"]), "scope", "declare at least one scoped repository")
    for index, item in enumerate(sequences["scope"]):
        loc = f"scope[{index}]"
        if not need(isinstance(item, dict), loc, "scope entry must be an object"):
            continue
        repo = item.get("repo")
        if not need(nonempty(repo), loc + ".repo", "repo id is required"):
            continue
        need(repo not in scope, loc + ".repo", "duplicate repo id")
        scope[repo] = item
        need(nonempty(item.get("revision")), loc + ".revision", "record the inspected revision")
        need(nonempty(item.get("path")), loc + ".path", "record the inspected local checkout path")
        if repo in roots and nonempty(item.get("path")):
            try:
                need(Path(item["path"]).expanduser().resolve() == roots[repo], loc + ".path", "scope path does not match the supplied repository root", "ownership")
                need(Path(git_read(roots[repo], "rev-parse", "--show-toplevel")).resolve() == roots[repo], loc + ".path", "supplied path is not a Git checkout root", "ownership")
                need(git_revision(roots[repo], allow_unborn=mode == "setup") == item.get("revision"), loc + ".revision", "reported revision does not match the checked checkout", "revision")
            except (InputError, OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                fail("ownership", loc, str(exc))
    for repo in roots:
        need(repo in scope, "--repo-root", f"root supplied for undeclared repository {repo}", "ownership")
    if complete:
        need(set(roots) == set(scope), "scope", "complete claims require --repo-root for every scoped repository", "filesystem-scope")
    elif not roots:
        warnings.append("Report-only validation: filesystem, link, and snapshot checks were not performed.")

    artifacts, canonical_ids, index_dirs = [], {}, {}
    seen_paths = set()
    for index, item in enumerate(sequences["artifacts"]):
        loc = f"artifacts[{index}]"
        if not need(isinstance(item, dict), loc, "artifact must be an object"):
            continue
        repo, path, kind, action = (item.get(key) for key in ("repo", "path", "kind", "action"))
        kind = kind if isinstance(kind, str) else None
        action = action if isinstance(action, str) else None
        repo_ok = isinstance(repo, str) and repo in scope
        need(repo_ok, loc + ".repo", "artifact repo must be declared in scope", "ownership")
        need(isinstance(item.get("owner"), str) and item.get("owner") == repo, loc + ".owner", "owner must equal the artifact's physical repo", "ownership")
        path_ok = need(relative_path(path), loc + ".path", "use a safe repository-relative path", "path")
        kind_ok = need(kind in KINDS if isinstance(kind, str) else False, loc + ".kind", "unknown artifact kind")
        action_ok = need(action in ACTIONS if isinstance(action, str) else False, loc + ".action", "unknown artifact action")
        need(evidence(item.get("evidence")), loc + ".evidence", "cite source, rationale, or verification evidence", "evidence")
        if repo_ok and path_ok:
            key = (repo, path)
            need(key not in seen_paths, loc + ".path", "artifact is listed more than once", "duplicate")
            seen_paths.add(key)
            if kind == "index" and action not in {"retired", "proposed"}:
                parent = (repo, str(PurePosixPath(path).parent))
                need(parent not in index_dirs, loc, "two canonical navigation indexes are declared in one directory", "duplicate-index")
                index_dirs[parent] = path
            if kind == "index" and action in {"created", "renamed"}:
                need(PurePosixPath(path).name == "INDEX.md", loc + ".path", "new navigation indexes use INDEX.md; preserve historical user-owned layouts explicitly", "index-name")
        if mode == "discover":
            need(action not in WRITE_ACTIONS, loc + ".action", "the discovery report must remain read-only; authorized writing is a separate setup/update report", "discovery-write")
        canonical = item.get("canonical_id")
        if canonical is not None:
            if need(nonempty(canonical), loc + ".canonical_id", "canonical_id must be a non-empty stable fact id") and action not in {"proposed", "retired"}:
                need(canonical not in canonical_ids, loc, "a canonical fact is owned by more than one artifact; link to its owner", "duplicate-ownership")
                canonical_ids[canonical] = (repo, path)
        if kind == "adr":
            decision = item.get("decision")
            if need(isinstance(decision, dict), loc + ".decision", "ADR artifacts must preserve agreement and rationale status", "decision"):
                agreement, rationale = decision.get("agreement"), decision.get("rationale")
                need(isinstance(agreement, str) and agreement in AGREEMENT, loc + ".decision.agreement", "record accepted/proposed/rejected/deprecated/superseded/user-supplied/unknown agreement", "decision")
                need(isinstance(rationale, str) and rationale in {"known", "unknown", "inferred"}, loc + ".decision.rationale", "record known/unknown/inferred rationale", "decision")
                if agreement == "accepted":
                    need(evidence(decision.get("evidence")), loc + ".decision", "accepted agreement requires explicit decision-status/authority evidence", "unsupported-decision")
                    if action not in {"preserved", "observed", "renamed"}:
                        need(rationale == "known", loc + ".decision", "new or rewritten accepted ADRs require supported known rationale; preserve historical gaps honestly", "unsupported-decision")
        references = item.get("references", [])
        if need(isinstance(references, list), loc + ".references", "references must be an array"):
            for ref_index, ref in enumerate(references):
                ref_loc = f"{loc}.references[{ref_index}]"
                if not need(isinstance(ref, dict), ref_loc, "reference must be {repo,path}"):
                    continue
                need(isinstance(ref.get("repo"), str) and ref["repo"] in scope, ref_loc, "reference owner must be declared in scope", "ownership")
                need(relative_path(ref.get("path")), ref_loc, "reference must use a safe owner-relative path", "path")
        if repo_ok and path_ok and kind_ok and action_ok:
            artifacts.append((item, loc))

    check_ids = set()
    required = []
    for index, item in enumerate(sequences["checks"]):
        loc = f"checks[{index}]"
        if not need(isinstance(item, dict), loc, "check must be an object"):
            continue
        check_id = item.get("id")
        if need(nonempty(check_id), loc + ".id", "check id is required"):
            key = (item.get("repo") if isinstance(item.get("repo"), str) else "", check_id)
            need(key not in check_ids, loc, "duplicate check id in repository", "duplicate")
            check_ids.add(key)
        need(isinstance(item.get("repo"), str) and item["repo"] in scope, loc + ".repo", "check repo must be scoped", "ownership")
        need(isinstance(item.get("status"), str) and item["status"] in ATTEMPT_STATUSES, loc + ".status", "unknown check status")
        need(type(item.get("required")) is bool, loc + ".required", "required must be a boolean")
        need(evidence(item.get("evidence")), loc + ".evidence", "record check evidence or the concrete unmet prerequisite", "evidence")
        if item.get("required") is True:
            required.append(item)
            if complete:
                need(item.get("status") == "passed", loc, "a failed or unverified required check prevents completion", "required-check")
    if complete:
        need(bool(required), "checks", "complete claims require at least one required check", "required-check")
        for repo in scope:
            need(any(item.get("repo") == repo for item in required), "checks", f"declare a required check for {repo}", "required-check")
    for index, item in enumerate(sequences["findings"]):
        loc = f"findings[{index}]"
        if not need(isinstance(item, dict), loc, "finding must be an object"):
            continue
        severity = item.get("severity")
        severity = severity if isinstance(severity, str) else None
        need(isinstance(severity, str) and severity in {"blocker", "major", "minor"}, loc + ".severity", "unknown severity")
        category = item.get("category")
        need(nonempty(category), loc + ".category", "classify the finding")
        need(evidence(item.get("evidence")), loc + ".evidence", "finding evidence is required", "evidence")
        need(nonempty(item.get("action")), loc + ".action", "record the concrete repair, prune, or owner decision")
        need(type(item.get("resolved")) is bool, loc + ".resolved", "resolved must be a boolean")
        handoff = False
        if "disposition" in item:
            handoff = (item["disposition"] == "handoff" and item.get("resolved") is False
                       and mode in PLANNED_MODES and isinstance(category, str)
                       and category in EXTERNAL_FINDINGS[mode])
            need(handoff, loc + ".disposition", "only an unresolved, confirmed finding owned outside this mode's work can be handed off", "finding-disposition")
        if complete and severity in {"blocker", "major"}:
            need(item.get("resolved") is True or handoff, loc, "unresolved blocker/major findings prevent completion unless eligible for handoff", "unresolved-finding")
    rubric = report.get("rubric")
    if need(isinstance(rubric, dict), "rubric", "rubric must be an object"):
        need(set(rubric) == set(DIMENSIONS), "rubric", "score exactly the six documented dimensions")
        for dimension in DIMENSIONS:
            rating = rubric.get(dimension)
            loc = "rubric." + dimension
            if not need(isinstance(rating, dict), loc, "dimension must contain score and evidence"):
                continue
            score = rating.get("score")
            valid_score = type(score) is int and 0 <= score <= 4
            need(valid_score, loc + ".score", "score must be an integer from 0 through 4; booleans and non-finite values are invalid", "score")
            need(evidence(rating.get("evidence")), loc + ".evidence", "cite the assessment basis; do not launder scores", "evidence")
            if complete:
                need(valid_score and score >= 3, loc, "each dimension must meet 3 individually; averages cannot hide a failed dimension", "rubric-gate")
    review = report.get("review")
    if need(isinstance(review, dict), "review", "review must be an object"):
        independence = review.get("independence")
        need(isinstance(independence, str) and independence in {"independent", "self-review", "unavailable"}, "review.independence", "record actual review capability")
        need(nonempty(review.get("reviewer")), "review.reviewer", "record reviewer identity or unavailable capability")
        need(nonempty(review.get("implementation_author")), "review.implementation_author", "record the implementation author")
        need(evidence(review.get("evidence")), "review.evidence", "cite the review packet/result or capability limitation", "evidence")
        required_review = review.get("independence_required", True)
        need(type(required_review) is bool, "review.independence_required", "must be boolean when supplied")
        if independence == "independent":
            labels = {"orchestrator", "implementer", "verifier", "reviewer", "workspace-creator", "workspace-maintainer", "workspace-explorer"}
            need(review.get("reviewer") not in labels if isinstance(review.get("reviewer"), str) else False, "review.reviewer", "record an execution-context identity, not a role label", "independence")
            need(review.get("implementation_author") not in labels if isinstance(review.get("implementation_author"), str) else False, "review.implementation_author", "record an execution-context identity, not a role label", "independence")
            need(review.get("reviewer") != review.get("implementation_author"), "review", "the implementer cannot attest to independent review of its own work", "independence")
        if complete:
            need(independence == "independent", "review", "required independent review was not performed", "independence")

    if mode == "setup":
        setup_coverage_checks(report, setup_plan, scope, roots, artifacts, complete, need)
    elif setup_plan is not None or "setup_coverage" in report:
        fail("setup-coverage", "mode", "setup coverage and --setup-plan apply only to setup reports")

    if mode in PLANNED_MODES:
        if mode_plan is None and not complete:
            warnings.append("Plan coverage unverified: no frozen mode plan was provided.")
        allowed = mode_plan_checks(report, mode_plan, baseline, scope, roots, complete, need)
        verify_preservation(mode, baseline, scope, roots, artifacts, allowed, complete, need, warnings)
    elif mode_plan is not None or "mode_coverage" in report:
        fail("mode-coverage", "mode", "mode coverage and --mode-plan apply only to update and discovery reports")

    if roots:
        filesystem_checks(artifacts, roots, fail)
        for repo, root in roots.items():
            for rel in SHARED_METADATA_PATHS:
                try:
                    target = member(root, rel)
                    if target.is_file():
                        data = read_json(target)
                        machine_paths(data, f"{repo}:{rel}", fail)
                except (InputError, OSError, RuntimeError) as exc:
                    fail("metadata", f"{repo}:{rel}", str(exc))
            if (root / ".workspace/repos.json").is_file():
                try:
                    ignored = git_result(root, "check-ignore", "--no-index", ".workspace/local.json")
                    need(ignored.returncode == 0, f"{repo}:.workspace/local.json", "local overrides must be gitignored", "portability")
                    need(not git_read(root, "ls-files", "--", ".workspace/local.json"), f"{repo}:.workspace/local.json", "local overrides must stay untracked", "portability")
                    for shared in SHARED_METADATA_PATHS:
                        if (root / shared).exists():
                            need(git_result(root, "check-ignore", "--no-index", shared).returncode == 1, f"{repo}:{shared}", "shared metadata must not be ignored", "portability")
                except (InputError, OSError, subprocess.SubprocessError) as exc:
                    fail("portability", repo, str(exc))
    return result(report, errors, warnings, roots, baseline)


def outside_targets(path, scope, roots):
    resolved = Path(path).resolve()
    targets = {root.resolve() for root in roots.values()}
    targets.update(Path(item["path"]).expanduser().resolve() for item in scope.values() if nonempty(item.get("path")))
    if any(resolved == root or root in resolved.parents for root in targets):
        raise InputError("input file must be outside all target repositories")
    return resolved


def indexed_mode_rows(rows, location, need):
    indexed = {}
    if not need(isinstance(rows, list), location, "must be an array", "mode-coverage"):
        return indexed
    for index, row in enumerate(rows):
        loc = f"{location}[{index}]"
        if not need(isinstance(row, dict) and nonempty(row.get("id")), loc, "row must have a nonempty id", "mode-coverage"):
            continue
        key = row["id"]
        if need(key not in indexed, loc, "duplicate plan item id", "mode-coverage"):
            indexed[key] = (row, loc)
    return indexed


def mode_plan_items(mode, plan_path, baseline, scope, roots, need):
    loc = "--mode-plan"
    if plan_path is None:
        return {}
    try:
        path = outside_targets(plan_path, scope, roots)
        if baseline is not None and path == Path(baseline).resolve():
            raise InputError("the mode plan and baseline must be separate files")
        plan = read_json(path)
    except (InputError, OSError, RuntimeError, ValueError) as exc:
        need(False, loc, str(exc), "mode-coverage")
        return {}
    valid = (isinstance(plan, dict) and type(plan.get("schema")) is int
             and plan["schema"] == 1 and plan.get("mode") == mode)
    if not need(valid, loc, "mode plan must have schema 1 and match the report's mode", "mode-coverage"):
        return {}
    expected_repos = {repo: item.get("revision") for repo, item in scope.items()}
    need(plan.get("repos") == expected_repos, loc, "mode plan must pin every reported repo and revision", "mode-coverage")
    return indexed_mode_rows(plan.get("items"), loc + ".items", need)


def mode_plan_checks(report, plan_path, baseline, scope, roots, complete, need):
    mode = report["mode"]
    need(len(set(roots.values())) == len(roots), "--repo-root", "repo ids must identify distinct checkouts", "mode-coverage")
    if complete:
        need(plan_path is not None, "--mode-plan", "complete reports require a frozen mode plan", "mode-coverage")
    if plan_path is None and "mode_coverage" not in report:
        return {}
    rows = indexed_mode_rows(report.get("mode_coverage"), "mode_coverage", need)
    items = mode_plan_items(mode, plan_path, baseline, scope, roots, need)
    covered = set()
    allowed = {}
    for item_id, (item, loc) in items.items():
        proof = item.get("proof")
        need(proof in PROOF_LEVELS, loc + ".proof", "declare required source or runtime proof", "mode-coverage")
        if mode == "update":
            repo = item.get("repo")
            repos = [repo]
            need(nonempty(item.get("subject")), loc + ".subject", "name the impacted item", "mode-coverage")
            need(nonempty(item.get("basis")), loc + ".basis", "cite the change or audit basis", "mode-coverage")
            paths = item.get("paths")
            if need(normalized_paths(paths), loc + ".paths", "list normalized, unique repo-relative paths", "mode-coverage"):
                need(not LOCAL_OVERRIDES.intersection(paths), loc + ".paths", "workspace local overrides are protected", "update-write")
                if isinstance(repo, str) and repo in scope:
                    allowed.setdefault(repo, set()).update(paths)
        else:
            repos = item.get("repos")
            need(nonempty(item.get("question")), loc + ".question", "state the question to investigate", "mode-coverage")
        valid_repos = (isinstance(repos, list) and bool(repos)
                       and all(isinstance(repo, str) and repo in scope for repo in repos)
                       and len(set(repos)) == len(repos))
        if need(valid_repos, loc, "item must identify unique scoped repositories", "mode-coverage"):
            covered.update(repos)
        if item_id not in rows:
            need(False, "mode_coverage", f"missing coverage for planned item: {item_id}", "mode-coverage")
            continue
        row, row_loc = rows[item_id]
        if row.get("status") == "passed":
            need(valid_repos and set(repos) <= roots.keys() and baseline is not None, row_loc,
                 "passed coverage requires the item's checked repos and a baseline", "mode-coverage")
            observed = row.get("proof")
            enough = proof in PROOF_LEVELS and observed in PROOF_LEVELS and (proof == "source" or observed == "runtime")
            need(enough, row_loc + ".proof", "observed proof must meet the planned source or runtime requirement", "mode-coverage")
    if plan_path is not None:
        for repo in sorted(scope.keys() - covered):
            need(False, "--mode-plan", f"no planned item covers repository: {repo}", "mode-coverage")
    for item_id, (row, loc) in rows.items():
        status = row.get("status")
        need(isinstance(status, str) and status in ATTEMPT_STATUSES, loc + ".status", "unknown coverage status", "mode-coverage")
        need(evidence(row.get("evidence")), loc + ".evidence", "cite review evidence or explain the gap", "mode-coverage")
        if "proof" in row:
            need(row["proof"] in PROOF_LEVELS, loc + ".proof", "record source or runtime proof", "mode-coverage")
        if complete:
            need(status == "passed", loc, "every required plan item must pass before completion", "mode-coverage")
        if plan_path is not None or status == "passed":
            need(item_id in items, loc, "coverage item is not in the mode plan", "mode-coverage")
    return allowed


def verify_preservation(mode, baseline, scope, roots, artifacts, allowed, complete, need, warnings):
    loc = "--baseline"
    if baseline is None:
        need(not complete, loc, "complete reports require a pre-run snapshot outside the targets", "snapshot")
        if not complete:
            warnings.append("Preservation unverified: no pre-run snapshot was provided.")
        return
    try:
        before = read_json(outside_targets(baseline, scope, roots))
        valid = (isinstance(before, dict) and type(before.get("schema")) is int
                 and before["schema"] == 1 and isinstance(before.get("repos"), dict))
        if not need(valid, loc, "invalid snapshot shape", "snapshot"):
            return
        if not need(bool(roots) and before["repos"].keys() == roots.keys(), loc,
                    "snapshot must cover exactly the supplied checkouts", "snapshot"):
            return
        after = snapshot(roots)
        for repo, current in after["repos"].items():
            original = before["repos"][repo]
            valid_entry = (isinstance(original, dict) and all(nonempty(original.get(key)) for key in
                           ("root", "revision", "branch", "index_sha256")) and isinstance(original.get("files"), dict)
                           and all(isinstance(entry, dict) for entry in original["files"].values())
                           and isinstance(original.get("status"), str))
            if not need(valid_entry, f"{loc}:{repo}", "pre-run snapshot lacks file or Git index evidence", "snapshot"):
                continue
            if mode == "discover":
                need(original == current, f"{loc}:{repo}", "discovery changed checkout files, modes, or Git state", "discovery-write")
            elif need(all(original[key] == current[key] for key in ("root", "revision", "branch", "index_sha256")),
                      f"{loc}:{repo}", "update changed checkout identity, HEAD, branch, or Git index", "update-write"):
                declared = {item["path"]: item["action"] for item, _ in artifacts
                            if item["repo"] == repo and item["action"] in WRITE_ACTIONS}
                verify_update_delta(repo, original["files"], current["files"], allowed.get(repo, set()), declared, need)
    except (InputError, OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        need(False, loc, str(exc), "snapshot")


def verify_update_delta(repo, before, after, allowed, declared, need):
    changed = {path for path in before.keys() | after.keys() if before.get(path) != after.get(path)}
    directories = {path for path in changed if "directory" in (
        before.get(path, {}).get("kind"), after.get(path, {}).get("kind")
    )}
    files = changed - directories
    ancestors = {parent.as_posix() for path in files & allowed & declared.keys()
                 for parent in PurePosixPath(path).parents}
    for path in sorted(directories):
        new_or_removed = (path in before) != (path in after)
        need(new_or_removed and path in ancestors, f"{repo}:{path}", "unexpected directory change", "update-write")
    for path in sorted(files):
        loc = f"{repo}:{path}"
        need(path in allowed and path not in LOCAL_OVERRIDES, loc, "changed path is outside the mode plan", "update-write")
        action = declared.get(path)
        if path not in before:
            matches = action in {"created", "renamed"}
        elif path not in after:
            matches = action == "retired"
        else:
            matches = action == "updated"
        need(matches, loc, "actual change lacks a matching artifact action", "update-write")
    for path in sorted(declared.keys() - files):
        need(False, f"{repo}:{path}", "declared write does not match an actual file change", "update-write")
    renamed = sum(action == "renamed" and path in files for path, action in declared.items())
    retired = sum(action == "retired" and path in files for path, action in declared.items())
    need(renamed <= retired, repo, "renamed artifacts must account for each old path as retired", "update-write")


def setup_rows(rows, location, scope, need):
    by_key = {}
    if not need(isinstance(rows, list), location, "must be an array", "setup-coverage"):
        return by_key
    for index, row in enumerate(rows):
        loc = f"{location}[{index}]"
        if not need(isinstance(row, dict), loc, "row must be an object", "setup-coverage"):
            continue
        repo, family = row.get("repo"), row.get("kind")
        repo_ok = need(isinstance(repo, str) and repo in scope, loc + ".repo", "repo must be declared in scope", "setup-coverage")
        family_ok = need(isinstance(family, str) and family in SETUP_FAMILY_KINDS, loc + ".kind", "unknown setup document family", "setup-coverage")
        if repo_ok and family_ok:
            key = (repo, family)
            need(key not in by_key, loc, "duplicate repo and document family", "setup-coverage")
            by_key[key] = (row, loc)
    return by_key


def setup_plan_rows(path, scope, roots, complete, need):
    location = "--setup-plan"
    try:
        plan = read_json(outside_targets(path, scope, roots))
    except (InputError, OSError, RuntimeError, ValueError) as exc:
        need(False, location, str(exc), "setup-coverage")
        return {}
    valid_schema = isinstance(plan, dict) and type(plan.get("schema")) is int and plan["schema"] == 1
    if not need(valid_schema, location, "setup plan must be an object with schema 1", "setup-coverage"):
        return {}
    workspace = plan.get("workspace")
    workspace_ok = (workspace is None and len(scope) == 1) or (isinstance(workspace, str) and workspace in scope)
    if not need("workspace" in plan and workspace_ok, location, "workspace must be a scoped repo id or null for single-repo setup", "setup-coverage"):
        return {}
    if complete and workspace is not None:
        need(len(scope) >= 2, location, "complete workspace setup requires at least one scoped child repository", "setup-coverage")
    expected = {(repo, family) for repo in scope for family in
                (SETUP_WORKSPACE_FAMILIES if repo == workspace else SETUP_CHILD_FAMILIES)}
    planned = setup_rows(plan.get("requirements"), location + ".requirements", scope, need)
    for repo, family in sorted(expected - planned.keys()):
        need(False, location, f"required family is missing from plan: {repo}/{family}", "setup-coverage")
    for repo, family in sorted(planned.keys() - expected):
        need(False, location, f"family is not applicable to selected repo role: {repo}/{family}", "setup-coverage")
    return planned


def normalized_paths(value):
    if not isinstance(value, list):
        return False
    for path in value:
        if not relative_path(path):
            return False
        parts = PurePosixPath(path)
        if parts.as_posix() != path or ".git" in parts.parts:
            return False
    return len(set(value)) == len(value)


def setup_coverage_checks(report, plan_path, scope, roots, artifacts, complete, need):
    need(len(set(roots.values())) == len(roots), "--repo-root", "setup repo ids must identify distinct checkouts", "setup-coverage")
    if complete:
        need(plan_path is not None, "--setup-plan", "complete setup requires the independent pre-write coverage plan", "setup-coverage")
    if plan_path is None and "setup_coverage" not in report:
        return
    declared = setup_rows(report.get("setup_coverage"), "setup_coverage", scope, need)
    for row, loc in declared.values():
        status = row.get("status")
        need(isinstance(status, str) and status in ATTEMPT_STATUSES, loc + ".status", "unknown coverage status", "setup-coverage")
        need(evidence(row.get("evidence")), loc + ".evidence", "cite independent review or the unresolved gap", "setup-coverage")
        if complete:
            need(status == "passed", loc, "every required family must pass before setup completion", "setup-coverage")
        if status == "passed":
            need(plan_path is not None, loc, "passed coverage requires its independent setup plan", "setup-coverage")
    if plan_path is None:
        return
    planned = setup_plan_rows(plan_path, scope, roots, complete, need)
    for repo, family in sorted(planned.keys() - declared.keys()):
        need(False, "setup_coverage", f"missing coverage for planned family: {repo}/{family}", "setup-coverage")
    for repo, family in sorted(declared.keys() - planned.keys()):
        need(False, "setup_coverage", f"coverage was not in the plan: {repo}/{family}", "setup-coverage")
    actual = {(item["repo"], item["path"]): item for item, _ in artifacts if item["action"] not in {"proposed", "retired"}}
    for (repo, family), (row, loc) in planned.items():
        paths = row.get("paths")
        if not need(normalized_paths(paths), loc + ".paths", "use a list of unique, normalized repo-relative artifact paths", "setup-coverage"):
            continue
        coverage = declared.get((repo, family))
        if coverage and coverage[0].get("status") == "passed":
            setup_family_artifacts(repo, family, paths, coverage[1], roots, actual, set(scope) - {repo}, need)


def setup_family_artifacts(repo, family, paths, loc, roots, artifacts, other_repos, need):
    required_paths = (SETUP_ENTRY_PATHS[family],) if family in SETUP_ENTRY_PATHS else ()
    if family == "metadata":
        required_paths = SHARED_METADATA_PATHS
    for path in required_paths:
        need(path in paths, loc, f"required file is missing from planned family: {path}", "setup-coverage")
    expected_kind = SETUP_FAMILY_KINDS[family]
    substantive = False
    for path in paths:
        label = f"{loc} ({repo}:{path})"
        artifact = artifacts.get((repo, path))
        if not need(artifact is not None, label, "planned path must be declared as an actual artifact", "setup-coverage"):
            continue
        kind = artifact["kind"]
        if kind == expected_kind and PurePosixPath(path).name.casefold() != "index.md":
            substantive = True
        else:
            indexed = family in SETUP_COLLECTIONS or family in SETUP_ARCHITECTURE_FAMILIES
            need(indexed and kind == "index", label, f"expected a {expected_kind} artifact for {family}", "setup-coverage")
        if repo in roots:
            setup_file_content(roots[repo], path, family, label, other_repos, need)
    need(substantive, loc, "passed family requires a substantive artifact beyond its index", "setup-coverage")


def setup_file_content(root, path, family, loc, other_repos, need):
    try:
        target = member(root, path)
        if not need(target.is_file(), loc, "required artifact is missing or is not a file", "setup-coverage"):
            return
        if family == "metadata" and path in SHARED_METADATA_PATHS:
            data = read_json(target)
            valid = isinstance(data, dict) and type(data.get("schema")) is int and data["schema"] == 1
            need(valid, loc, "shared workspace metadata must be a JSON object with schema 1", "setup-coverage")
            if valid and path == ".workspace/repos.json":
                repos = data.get("repos")
                if need(isinstance(repos, list) and bool(repos), loc, "workspace repo map must list its participating repositories", "setup-coverage"):
                    ids = {row["id"] for row in repos if isinstance(row, dict) and nonempty(row.get("id"))}
                    need(len(ids) == len(repos), loc, "workspace repo map entries must have unique repo ids", "setup-coverage")
                    missing = sorted(other_repos - ids)
                    need(not missing, loc, f"workspace repo map omits selected children: {', '.join(missing)}", "setup-coverage")
            return
        text = target.read_text(encoding="utf-8")
        if family == "claude" and path == "CLAUDE.md":
            imported = (target == member(root, "AGENTS.md") if (root / path).is_symlink() else text.strip() == "@AGENTS.md")
            need(imported, loc, "CLAUDE.md must import the root AGENTS.md", "setup-coverage")
        markdown = PurePosixPath(path).suffix.lower() == ".md"
        if family not in SETUP_ARCHITECTURE_FAMILIES and family != "metadata":
            need(markdown, loc, "documentation family requires Markdown files", "setup-coverage")
        if markdown:
            lines = COMMENT.sub("", text).splitlines()
            body = [line.strip() for line in lines if line.strip() and not MARKDOWN_HEADING.match(line.lstrip())]
            need(bool(body), loc, "required Markdown must contain content beyond headings and comments", "setup-coverage")
            need("TODO(workspace-repo):" not in text and "No project-wide terms are recorded yet." not in body,
                 loc, "required Markdown contains unresolved scaffold placeholders", "setup-coverage")
        else:
            need(bool(text.strip()), loc, "required artifact is blank", "setup-coverage")
    except (InputError, OSError, UnicodeDecodeError, ValueError, RuntimeError) as exc:
        need(False, loc, str(exc), "setup-coverage")


def machine_paths(value, location, fail):
    if isinstance(value, dict):
        for key, item in value.items():
            machine_paths(item, f"{location}.{key}", fail)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            machine_paths(item, f"{location}[{index}]", fail)
    elif isinstance(value, str) and (value.startswith(("/", "~", "file://")) or re.match(r"^[A-Za-z]:[\\/]", value)):
        fail("portability", location, "shared workspace metadata contains a machine-specific path; keep it in ignored local.json")


def filesystem_checks(artifacts, roots, fail):
    content_owners = {}
    for item, loc in artifacts:
        repo = item["repo"]
        if repo not in roots or item["action"] == "proposed":
            continue
        root = roots[repo]
        try:
            path = member(root, item["path"])
            if item["action"] == "retired":
                if path.exists():
                    fail("artifact-state", loc, "retired artifact still exists")
                continue
            if not path.is_file():
                fail("missing-artifact", loc, "declared artifact does not exist as a file")
                continue
            text = path.read_text(encoding="utf-8")
            if item["kind"] in SUBSTANTIVE and text.strip():
                digest = hashlib.sha256(text.strip().encode("utf-8")).hexdigest()
                if digest in content_owners and content_owners[digest] != repo:
                    fail("duplicate-ownership", loc, "identical substantive content is copied across repositories; keep one owner and link to it")
                content_owners[digest] = repo
            stripped = FENCE.sub("", text)
            if item["kind"] == "adr":
                status = re.search(r"(?im)^\s*(?:\*\*)?status(?:\*\*)?\s*:\s*[`*]*(accepted|proposed|rejected|deprecated|superseded)\b", stripped)
                claimed = item.get("decision", {}).get("agreement") if isinstance(item.get("decision"), dict) else None
                claimed = claimed if isinstance(claimed, str) else None
                if status and claimed in {"accepted", "proposed", "rejected", "deprecated", "superseded"} and status.group(1).lower() != claimed:
                    fail("unsupported-decision", loc, "reported agreement contradicts the ADR's explicit status")
            for match in LINK.finditer(stripped) if path.suffix.lower() == ".md" else ():
                href = match.group(1).strip("<>")
                parts = urlsplit(href)
                if parts.scheme or parts.netloc or not parts.path:
                    continue
                target = (path.parent / unquote(parts.path)).resolve()
                try:
                    target.relative_to(root)
                except ValueError:
                    fail("cross-repo-link", loc, f"local link escapes its owning repo: {href}; use a published cross-repo reference")
                    continue
                if not target.exists():
                    fail("broken-link", loc, f"local link target does not exist: {href}")
            references = item.get("references", [])
            for reference in references if isinstance(references, list) else []:
                if not isinstance(reference, dict):
                    continue
                other_repo, rel = reference.get("repo"), reference.get("path")
                if isinstance(other_repo, str) and other_repo in roots and relative_path(rel) and not member(roots[other_repo], rel).is_file():
                    fail("broken-reference", loc, "declared cross-repo reference has no file at its owning repo")
        except (OSError, UnicodeDecodeError, InputError, ValueError, RuntimeError) as exc:
            fail("filesystem", loc, str(exc))


def result(report, errors, warnings, roots, baseline):
    return {"valid": not errors, "outcome": report.get("outcome") if isinstance(report, dict) else None,
            "coverage": "filesystem+snapshot" if roots and baseline else "filesystem" if roots else "report-only",
            "errors": errors, "warnings": warnings,
            "limitations": ["Evidence citations and reviewer identities are attestations requiring independent semantic review.",
                            "Snapshots compare final state against the baseline and cannot prove that no intervening writes occurred.",
                            "Local Markdown path links are checked; remote availability, heading anchors, reference-style links, and runtime behavior require separate checks."]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    capture = commands.add_parser("snapshot", help="emit pre-run hashes and Git state as JSON; redirect outside targets")
    capture.add_argument("--repo-root", action="append", required=True, default=[], metavar="ID=PATH")
    check = commands.add_parser("check", help="validate a report and optionally its source artifacts")
    check.add_argument("report", type=Path)
    check.add_argument("--repo-root", action="append", default=[], metavar="ID=PATH")
    check.add_argument("--baseline", type=Path)
    check.add_argument("--setup-plan", type=Path, help="separate setup coverage plan outside the target checkouts")
    check.add_argument("--mode-plan", type=Path, help="separate update or discovery plan outside the target checkouts")
    check.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        roots = roots_from_args(args.repo_root)
        if args.command == "snapshot":
            payload = snapshot(roots)
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0
        inputs = [path.resolve() for path in (args.report, args.setup_plan, args.mode_plan, args.baseline) if path is not None]
        if len(set(inputs)) != len(inputs):
            raise InputError("the report, baseline, and plans must be separate files")
        payload = validate(read_json(args.report), roots, args.baseline, args.setup_plan, args.mode_plan)
    except (InputError, OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        payload = {"valid": False, "outcome": None, "coverage": "none",
                   "errors": [{"code": "input", "location": "$", "message": str(exc)}], "warnings": [], "limitations": []}
    if args.command == "snapshot" or getattr(args, "json", False):
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"{'PASS' if payload['valid'] else 'FAIL'}: {payload['coverage']}, outcome={payload['outcome']}")
        for issue in payload["errors"]:
            print(f"[{issue['code']}] {issue['location']}: {issue['message']}")
        for warning in payload["warnings"]:
            print(f"warning: {warning}")
    return 0 if payload["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
