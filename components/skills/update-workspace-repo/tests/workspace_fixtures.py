"""Shared helpers for the workspace-repo tests: temporary Git fixtures and
two invented projects. Nothing here touches the network."""

from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL / "scripts"
RESOLVER = SCRIPTS / "setup-workspace.py"
SCAFFOLD = SCRIPTS / "scaffold_workspace.py"

PLACEHOLDER_RE = re.compile(r"\{\{|\}\}|<[a-z][a-z0-9 _-]*>")

GIT_ENV_DROP = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR")


def env() -> dict[str, str]:
    result = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
    result.update({
        "GIT_AUTHOR_NAME": "Fixture Author",
        "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
        "GIT_COMMITTER_NAME": "Fixture Author",
        "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
    })
    return result


def git(cwd: Path, *args: str) -> str:
    completed = subprocess.run(["git", *args], cwd=cwd, env=env(), capture_output=True, text=True)
    if completed.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed in {cwd}: {completed.stderr}")
    return completed.stdout.strip()


def make_repo(path: Path, files: dict[str, str], remotes: dict[str, str] | None = None, branch: str = "main") -> Path:
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", branch)
    for rel, text in files.items():
        target = path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", "initial", "--allow-empty")
    for name, url in (remotes or {}).items():
        git(path, "remote", "add", name, url)
    return path


def run_script(script: Path, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(script), *args], cwd=cwd, env=env(), capture_output=True, text=True,
    )


def tree_bytes(root: Path) -> dict[str, bytes]:
    """Every file under root except .git internals, keyed by relative path."""
    result = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and ".git" not in path.relative_to(root).parts:
            result[path.relative_to(root).as_posix()] = path.read_bytes()
    return result


def generated_text(root: Path) -> dict[str, str]:
    return {
        rel: data.decode("utf-8") for rel, data in tree_bytes(root).items()
        if rel not in {"scripts/setup-workspace.py"}
    }


MACHINE_PATH_RE = re.compile(r"^(?:/|~|[A-Za-z]:[\\/]|file:)", re.I)


def machine_paths(value, where: str = "") -> list[str]:
    """Every string in a JSON value that is a machine-specific location."""
    if isinstance(value, str):
        return [f"{where}={value}"] if MACHINE_PATH_RE.match(value) else []
    if isinstance(value, dict):
        return [found for key, item in value.items() for found in machine_paths(item, f"{where}.{key}")]
    if isinstance(value, list):
        return [found for index, item in enumerate(value) for found in machine_paths(item, f"{where}[{index}]")]
    return []


class TempCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="workspace-repo-test-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def resolve(self, workspace: Path, *args: str) -> tuple[int, dict]:
        completed = run_script(RESOLVER, "--workspace", str(workspace), "--json", *args)
        try:
            payload = json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            raise AssertionError(f"resolver output is not JSON: {completed.stdout}\n{completed.stderr}") from exc
        self.assertEqual(payload.get("exit_code", completed.returncode), completed.returncode)
        return completed.returncode, payload

    def scaffold(self, command: str, workspace: Path, *args: str, facts: dict | None = None) -> tuple[int, dict]:
        extra = list(args)
        if facts is not None:
            facts_path = self.tmp / f"facts-{abs(hash(json.dumps(facts, sort_keys=True)))}.json"
            facts_path.write_text(json.dumps(facts), encoding="utf-8")
            extra += ["--facts", str(facts_path)]
        completed = run_script(SCAFFOLD, command, "--workspace", str(workspace), "--json", *extra)
        try:
            payload = json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            raise AssertionError(f"scaffold output is not JSON: {completed.stdout}\n{completed.stderr}") from exc
        return completed.returncode, payload

    def by_id(self, payload: dict) -> dict[str, dict]:
        return {entry["id"]: entry for entry in payload["repos"]}

    def actions(self, report: dict) -> dict[str, str]:
        return {action["path"]: action["action"] for action in report["actions"]}

    def assert_portable(self, workspace: Path) -> None:
        """The committed manifest and scaffold record carry no machine-specific path anywhere."""
        for name in ("workspace.repos.json", ".workspace-scaffold.json"):
            path = workspace / name
            if path.is_file():
                data = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(machine_paths(data), [], f"{name} must stay portable")
                self.assertNotIn(str(self.tmp), path.read_text(encoding="utf-8"), f"{name} must not name this machine's paths")

    def assert_no_placeholders(self, root: Path) -> None:
        for rel, text in generated_text(root).items():
            match = PLACEHOLDER_RE.search(text)
            self.assertIsNone(match, f"{rel} leaks a template placeholder: {match and match.group(0)}")


# --------------------------------------------------------------------------
# Invented project 1: Orchard Freight (three GitHub repos, areas, GitHub tracker)

ORCHARD_REPOS = {
    "orchard-api": {
        "files": {"AGENTS.md": "# orchard-api\n\nGo service.\n", "CLAUDE.md": "@AGENTS.md\n", "docs/architecture/c3/README.md": "# C3\n",
                  "docs/features/bookings.md": "# Bookings API\n"},
        "remote": "git@github.com:orchard-freight/orchard-api.git",
    },
    "orchard-web": {
        "files": {"AGENTS.md": "# orchard-web\n\nReact app.\n", "GLOSSARY.md": "# Glossary\n",
                  "docs/features/booking-form.md": "# Booking form\n"},
        "remote": "git@github.com:orchard-freight/orchard-web.git",
    },
    "orchard-infra": {
        "files": {"CLAUDE.md": "# orchard-infra\n\nTerraform.\n", "docs/inventory/README.md": "# Inventory\n",
                  "docs/architecture/deployment/staging.md": "# Staging\n",
                  "docs/architecture/deployment/production.md": "# Production\n"},
        "remote": "https://github.com/orchard-freight/orchard-infra.git",
    },
}


def orchard_facts() -> dict:
    return copy.deepcopy({
        "schema": 1,
        "project": {"name": "Orchard Freight", "summary": "Books and tracks refrigerated fruit shipments for growers."},
        "workspace": {"id": "orchard-workspace", "clone_url": "git@github.com:orchard-freight/orchard-workspace.git"},
        "repos": [
            {"id": "orchard-api", "purpose": "Booking and shipment HTTP API", "instructions": ["AGENTS.md", "CLAUDE.md"],
             "clone_url": "https://github.com/orchard-freight/orchard-api", "owner": "Cold Chain team", "area": "Backend",
             "docs": {"architecture": "docs/architecture/c3/"}},
            {"id": "orchard-web", "purpose": "Grower booking web app", "instructions": ["AGENTS.md"],
             "clone_url": "git@github.com:orchard-freight/orchard-web.git", "owner": "Grower Experience team", "area": "Frontend",
             "docs": {"features": "docs/features/", "glossary": "GLOSSARY.md"}},
            {"id": "orchard-infra", "purpose": "Terraform for every Orchard Freight environment", "instructions": ["CLAUDE.md"],
             "clone_url": "https://github.com/orchard-freight/orchard-infra.git", "owner": "Platform Guild", "area": "Platform"},
        ],
        "infrastructure": {"repo": "orchard-infra", "environments": [
            {"name": "Staging", "doc": "docs/architecture/deployment/staging.md"},
            {"name": "Production", "doc": "docs/architecture/deployment/production.md"},
        ]},
        "tracker": {"name": "GitHub Issues", "workspace_issues": "https://github.com/orchard-freight/orchard-workspace/issues",
                    "relationships": "sub-issues", "labels": ["orchard-xrepo", "cold-chain"]},
        "systems": [{
            "name": "Orchard Freight",
            "description": "Lets growers book refrigerated shipments and follow them to delivery.",
            "actors": [{"name": "Grower", "description": "Books shipments for a harvest"}],
            "external_systems": [{"name": "ReeferTrack", "description": "Telematics for refrigerated trucks"}],
            "containers": [
                {"name": "Booking API", "repo": "orchard-api", "technology": "Go", "description": "Books and tracks shipments"},
                {"name": "Grower Portal", "repo": "orchard-web", "technology": "React", "description": "Booking UI"},
            ],
            "relationships": [
                {"from": "Grower", "to": "Grower Portal", "description": "Books a shipment"},
                {"from": "Grower Portal", "to": "Booking API", "description": "Creates bookings"},
                {"from": "Booking API", "to": "ReeferTrack", "description": "Polls truck temperature"},
            ],
        }],
        "journeys": [{
            "id": "book-a-reefer", "title": "Book a refrigerated shipment",
            "summary": "A grower books a reefer truck and sees it confirmed.",
            "trigger": "A grower submits the booking form", "outcome": "The booking shows as confirmed in the portal",
            "features": [
                {"repo": "orchard-web", "doc": "docs/features/booking-form.md", "name": "Booking form"},
                {"repo": "orchard-api", "doc": "docs/features/bookings.md", "name": "Bookings API"},
            ],
            "steps": ["The portal validates the form", "The API reserves a truck", "The portal shows the confirmation"],
            "evidence": ["Covered by `orchard-api` test `TestCreateBooking`"],
        }],
        "glossary": [{"term": "Reefer", "definition": "A refrigerated truck booked for one shipment."}],
        "docs_check": "make docs-links",
    })


# Invented project 2: Tidewater Clinic (two GitLab repos, Jira, one combined app+infra repo)

TIDEWATER_REPOS = {
    "tide-portal": {
        "files": {"AGENTS.md": "# tide-portal\n\nPatient portal.\n", "docs/features/reschedule.md": "# Reschedule\n"},
        "remote": "git@gitlab.com:tidewater-health/tide-portal.git",
    },
    "tide-platform": {
        "files": {".github/copilot-instructions.md": "# tide-platform\n", "docs/agents/README.md": "# Agents\n",
                  "docs/features/visit-records.md": "# Visit records\n", "docs/deploy/eu-harbor.md": "# eu-harbor\n",
                  "docs/stacks/README.md": "# Stacks\n"},
        "remote": "https://gitlab.com/tidewater-health/tide-platform.git",
    },
}


def tidewater_facts() -> dict:
    return copy.deepcopy({
        "schema": 1,
        "project": {"name": "Tidewater Clinic", "summary": "Patient scheduling and records for coastal clinics."},
        "repos": [
            {"id": "tide-portal", "purpose": "Patient-facing scheduling portal", "instructions": ["AGENTS.md"],
             "clone_url": "git@gitlab.com:tidewater-health/tide-portal.git", "owner": "Dr. Okafor's squad", "default_branch": "trunk"},
            {"id": "tide-platform", "purpose": "Records service and its Pulumi stacks",
             "instructions": [".github/copilot-instructions.md", "docs/agents/README.md"],
             "clone_url": "https://gitlab.com/tidewater-health/tide-platform.git", "owner": "Harbor Ops", "default_branch": "trunk"},
        ],
        "infrastructure": {"repo": "tide-platform", "environments": [{"name": "eu-harbor", "doc": "docs/deploy/eu-harbor.md"}],
                           "inventory": "docs/stacks/README.md"},
        "tracker": {"name": "Jira project TIDE", "workspace_issues": "the TIDE Jira project",
                    "relationships": "Jira issue links (blocks, relates to)", "labels": ["tide-multi-repo"]},
        "systems": [{
            "name": "Tidewater Scheduling",
            "description": "Books clinic appointments and keeps visit records.",
            "actors": [{"name": "Patient", "description": "Books and reschedules visits"}],
            "external_systems": [{"name": "HL7 Gateway", "description": "Exchanges records with hospitals"}],
            "containers": [
                {"name": "Visit Portal", "repo": "tide-portal", "technology": "SvelteKit", "description": "Scheduling UI"},
                {"name": "Records Service", "repo": "tide-platform", "technology": "Kotlin", "description": "Stores visit records"},
            ],
            "relationships": [
                {"from": "Patient", "to": "Visit Portal", "description": "Requests an appointment"},
                {"from": "Records Service", "to": "HL7 Gateway", "description": "Sends discharge summaries"},
            ],
        }],
        "journeys": [{
            "id": "reschedule-visit", "title": "Reschedule a visit",
            "trigger": "A patient picks a new slot", "outcome": "The new slot appears in the clinic calendar",
            "features": [
                {"repo": "tide-portal", "doc": "docs/features/reschedule.md", "name": "Reschedule"},
                {"repo": "tide-platform", "doc": "docs/features/visit-records.md", "name": "Visit records"},
            ],
        }],
    })


def build_project(root: Path, repos: dict) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    for repo_id, spec in repos.items():
        make_repo(root / repo_id, spec["files"], {"origin": spec["remote"]})
    return root
