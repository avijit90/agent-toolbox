"""The maintenance flow, run with this package's bundled scripts.

Two starting points:

- a workspace created earlier by the scaffold (the create-workspace-repo copy
  when it is installed beside this skill, else this package's own copy), then
  lived in: a customized entry point, a hand-written decision, a worktree
  override, a repo joining;
- a hand-written workspace with no scaffold record, nonstandard doc paths, a
  hand-formatted manifest, its own resolver script, and a local override.

Each run must report before writing, keep user-owned content, overrides, and
checkouts, refresh only untouched generated files, surface conflicts, and
settle into a byte-identical rerun.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from workspace_fixtures import (
    ORCHARD_REPOS, RESOLVER, SCAFFOLD, SKILL, TempCase, build_project, git, make_repo, orchard_facts, run_script,
    tree_bytes,
)

INIT_SCAFFOLD = SKILL.parent / "create-workspace-repo" / "scripts" / "scaffold_workspace.py"
CREATOR = INIT_SCAFFOLD if INIT_SCAFFOLD.is_file() else SCAFFOLD

WRITES = {"create", "update", "merge", "overwrite", "resolve", "adopt"}


class MaintainCase(TempCase):
    def facts_file(self, facts: dict, name: str) -> Path:
        path = self.tmp / f"{name}.json"
        path.write_text(json.dumps(facts, indent=2), encoding="utf-8")
        return path

    def create_with_init(self, workspace: Path, facts: dict) -> None:
        workspace.mkdir(parents=True, exist_ok=True)
        git(workspace, "init", "-q", "-b", "main")
        completed = run_script(CREATOR, "create", "--workspace", str(workspace), "--facts", str(self.facts_file(facts, "init-facts")), "--json")
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.commit(workspace, "scaffold workspace")

    def commit(self, repo: Path, message: str) -> None:
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "--allow-empty", "-m", message)

    def workspace_resolver(self, workspace: Path, *args: str) -> tuple[int, dict]:
        """Run the workspace's own scaffolded copy, from outside the workspace."""
        completed = run_script(workspace / "scripts" / "setup-workspace.py", "--json", *args, cwd=self.tmp)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["exit_code"], completed.returncode)
        return completed.returncode, payload

    def statuses(self, report: dict) -> dict[str, str]:
        return {entry["path"]: entry["status"] for entry in report["files"]}

    def writes(self, report: dict) -> dict[str, str]:
        return {path: action for path, action in self.actions(report).items() if action in WRITES}

    def assert_settled(self, workspace: Path) -> None:
        """Rerun plan proposes nothing; a second apply changes no bytes."""
        code, report = self.scaffold("plan", workspace)
        self.assertIn(code, (0, 1), report)
        self.assertEqual(self.writes(report), {}, "a rerun plan must propose no writes")
        before = tree_bytes(workspace)
        status = git(workspace, "status", "--porcelain")
        self.scaffold("apply", workspace)
        self.assertEqual(tree_bytes(workspace), before, "a second apply must be byte-identical")
        self.assertEqual(git(workspace, "status", "--porcelain"), status)


# --------------------------------------------------------------------------
# A scaffolded workspace that people have been using


TEAM_NOTES = "\n## Team notes\n\nDeploys freeze on Fridays during harvest season.\n"
HAND_ADR = "# 1. Share one booking id across repos\n\nAccepted.\n"


class ScaffoldedWorkspaceTests(MaintainCase):
    def setUp(self):
        super().setUp()
        self.root = self.tmp / "orchard"
        build_project(self.root, ORCHARD_REPOS)
        make_repo(self.root / "orchard-mobile", {"AGENTS.md": "# orchard-mobile\n\nDriver app.\n"},
                  {"origin": "git@github.com:orchard-freight/orchard-mobile.git"})
        self.workspace = self.root / "orchard-workspace"
        self.create_with_init(self.workspace, orchard_facts())

        agents = self.workspace / "AGENTS.md"
        self.custom = agents.read_text(encoding="utf-8") + TEAM_NOTES
        agents.write_text(self.custom, encoding="utf-8")
        (self.workspace / "docs/adr/0001-share-one-booking-id.md").write_text(HAND_ADR, encoding="utf-8")
        self.commit(self.workspace, "team edits")

        self.worktree = self.tmp / "worktrees" / "orchard web checkout"
        git(self.root / "orchard-web", "worktree", "add", "-q", "-b", "feature/harvest", str(self.worktree))
        code, payload = self.resolve(self.workspace, "override", "orchard-web", str(self.worktree))
        self.assertEqual(code, 0, payload)

        self.local = (self.workspace / "workspace.local.json").read_bytes()
        self.children = {name: tree_bytes(self.root / name) for name in (*ORCHARD_REPOS, "orchard-mobile")}
        self.branches = {name: git(self.root / name, "rev-parse", "--abbrev-ref", "HEAD") for name in self.children}
        self.before = tree_bytes(self.workspace)

    def grown_facts(self) -> dict:
        facts = orchard_facts()
        facts["repos"].append({"id": "orchard-mobile", "purpose": "Driver mobile app", "instructions": ["AGENTS.md"],
                               "clone_url": "git@github.com:orchard-freight/orchard-mobile.git", "owner": "Driver team",
                               "area": "Frontend"})
        return facts

    def assert_user_content_kept(self) -> None:
        after = tree_bytes(self.workspace)
        self.assertEqual(after["docs/adr/0001-share-one-booking-id.md"], HAND_ADR.encode())
        self.assertEqual(after["workspace.local.json"], self.local, "the machine-local overrides are never rewritten")
        for name, files in self.children.items():
            self.assertEqual(tree_bytes(self.root / name), files, f"{name} checkout must not be written")
            self.assertEqual(git(self.root / name, "rev-parse", "--abbrev-ref", "HEAD"), self.branches[name])

    def test_inventory_classifies_files_and_returns_the_recorded_facts(self):
        code, report = self.scaffold("inventory", self.workspace)
        self.assertEqual(code, 0)
        self.assertTrue(report["scaffolded"])
        statuses = self.statuses(report)
        self.assertEqual(statuses["AGENTS.md"], "customized")
        self.assertEqual(statuses["README.md"], "generated")
        self.assertEqual(statuses["scripts/setup-workspace.py"], "generated")
        self.assertTrue(report["gitignore_ignores_local"])
        self.assertTrue(report["local_overrides_present"])
        self.assertEqual(report["facts_skeleton_source"], "record")
        self.assertEqual(report["facts_skeleton"], orchard_facts())
        self.assertEqual(tree_bytes(self.workspace), self.before)

    def test_plan_reports_every_change_and_writes_nothing(self):
        code, report = self.scaffold("plan", self.workspace, "--diff", facts=self.grown_facts())
        self.assertEqual(code, 1, "the customized entry point conflicts with the new repo map")
        self.assertFalse(report["applied"])
        self.assertEqual(tree_bytes(self.workspace), self.before, "plan is a dry run")
        actions = {a["path"]: a for a in report["actions"]}
        self.assertEqual(actions["AGENTS.md"]["action"], "conflict")
        self.assertIn("+| `orchard-mobile`", actions["AGENTS.md"]["diff"])
        self.assertIn("-## Team notes", actions["AGENTS.md"]["diff"])
        self.assertEqual(actions["README.md"]["action"], "update")
        self.assertEqual(actions["workspace.repos.json"]["action"], "merge")
        self.assertEqual(actions["docs/adr/README.md"]["action"], "update", "the index picks up the hand-written ADR")
        self.assertIn("+- [1. Share one booking id across repos](0001-share-one-booking-id.md)", actions["docs/adr/README.md"]["diff"])
        self.assertEqual(actions["scripts/setup-workspace.py"]["action"], "unchanged")
        self.assertEqual(report["conflicts"], ["AGENTS.md"])

    def test_apply_keeps_user_content_overrides_and_checkouts(self):
        code, report = self.scaffold("apply", self.workspace, facts=self.grown_facts())
        self.assertEqual(code, 1, report)
        self.assertEqual(report["conflicts"], ["AGENTS.md"])
        self.assertEqual((self.workspace / "AGENTS.md").read_text(encoding="utf-8"), self.custom)
        self.assert_user_content_kept()
        manifest = json.loads((self.workspace / "workspace.repos.json").read_text(encoding="utf-8"))
        before = json.loads(self.before["workspace.repos.json"])
        self.assertEqual(manifest["repos"][:3], before["repos"], "existing entries keep their content")
        self.assertEqual(manifest["repos"][3]["id"], "orchard-mobile")
        self.assertIn("orchard-mobile", (self.workspace / "README.md").read_text(encoding="utf-8"))

        code, payload = self.workspace_resolver(self.workspace)
        self.assertEqual(code, 0, payload)
        web = self.by_id(payload)["orchard-web"]
        self.assertEqual((web["source"], web["worktree"], web["branch"]), ("override", True, "feature/harvest"))
        self.assertEqual(self.by_id(payload)["orchard-mobile"]["source"], "default")

    def test_rerun_with_an_open_conflict_is_stable(self):
        self.scaffold("apply", self.workspace, facts=self.grown_facts())
        code, report = self.scaffold("plan", self.workspace)
        self.assertEqual(code, 1)
        self.assertEqual(report["conflicts"], ["AGENTS.md"], "the conflict stays visible until it is settled")
        self.assert_settled(self.workspace)
        self.assert_user_content_kept()

    def test_settling_the_conflict_by_hand_then_rerunning_is_byte_identical(self):
        self.scaffold("apply", self.workspace, facts=self.grown_facts())
        merged = self.custom.replace(TEAM_NOTES, "\n- `orchard-mobile`: driver app. Read its `AGENTS.md`.\n" + TEAM_NOTES)
        (self.workspace / "AGENTS.md").write_text(merged, encoding="utf-8")
        code, report = self.scaffold("apply", self.workspace, "--resolve", "AGENTS.md", facts=self.grown_facts())
        self.assertEqual(code, 0, report)
        self.assertEqual(self.actions(report)["AGENTS.md"], "resolve")
        self.commit(self.workspace, "maintain workspace")
        code, report = self.scaffold("plan", self.workspace)
        self.assertEqual(code, 0, report)
        self.assertEqual(self.actions(report)["AGENTS.md"], "customized")
        self.assert_settled(self.workspace)
        self.assertEqual(git(self.workspace, "status", "--porcelain"), "")
        self.assertEqual((self.workspace / "AGENTS.md").read_text(encoding="utf-8"), merged)
        self.assert_user_content_kept()

    def test_a_misspelled_settle_flag_is_refused_before_writing(self):
        for flag in ("--resolve", "--overwrite", "--adopt"):
            code, report = self.scaffold("apply", self.workspace, flag, "AGNETS.md", facts=self.grown_facts())
            self.assertEqual(code, 2, report)
            self.assertIn("AGNETS.md", report["error"])
        self.assertEqual(tree_bytes(self.workspace), self.before)

    def test_orphaned_file_is_kept_until_removed_then_leaves_the_record(self):
        facts = orchard_facts()
        facts["journeys"] = []
        journey = "docs/journeys/book-a-reefer.md"
        code, report = self.scaffold("apply", self.workspace, facts=facts)
        self.assertEqual(self.actions(report)[journey], "orphaned")
        self.assertTrue((self.workspace / journey).exists())
        self.assert_settled(self.workspace)

        (self.workspace / journey).unlink()
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 0, report)
        self.assertEqual(self.actions(report)[journey], "deleted")
        record = json.loads((self.workspace / ".workspace-scaffold.json").read_text(encoding="utf-8"))
        self.assertNotIn(journey, record["files"])
        code, report = self.scaffold("plan", self.workspace)
        self.assertNotIn(journey, self.actions(report), "a removed orphan is no longer reported")
        self.assert_settled(self.workspace)

    def test_an_orphaned_file_can_be_adopted(self):
        facts = orchard_facts()
        facts["journeys"] = []
        journey = "docs/journeys/book-a-reefer.md"
        code, report = self.scaffold("apply", self.workspace, "--adopt", journey, facts=facts)
        self.assertEqual(code, 0, report)
        self.assertEqual(self.actions(report)[journey], "adopt")
        code, report = self.scaffold("plan", self.workspace)
        self.assertNotIn(journey, self.actions(report))
        self.assertIn("(book-a-reefer.md)", (self.workspace / "docs/journeys/README.md").read_text(encoding="utf-8"))
        self.assert_settled(self.workspace)

    def test_stale_override_is_surfaced_not_bypassed(self):
        git(self.root / "orchard-web", "worktree", "remove", "--force", str(self.worktree))
        code, report = self.scaffold("apply", self.workspace)
        self.assertIn(code, (0, 1), report)
        self.assertEqual((self.workspace / "workspace.local.json").read_bytes(), self.local)
        code, payload = self.workspace_resolver(self.workspace)
        self.assertEqual(code, 3)
        web = self.by_id(payload)["orchard-web"]
        self.assertEqual(web["status"], "stale-override")
        self.assertIsNone(web["path"], "the default checkout is not used silently")
        self.assertIn("unset-override orchard-web", web["fix"])
        code, payload = self.workspace_resolver(self.workspace, "unset-override", "orchard-web")
        self.assertEqual(code, 0, payload)
        self.assertEqual(self.by_id(payload)["orchard-web"]["source"], "default")

    def test_maintained_workspace_resolves_from_a_fresh_clone(self):
        code, report = self.scaffold("apply", self.workspace, "--overwrite", "AGENTS.md", facts=self.grown_facts())
        self.assertEqual(code, 0, report)
        self.commit(self.workspace, "maintain workspace")
        clone = self.root / "orchard-workspace-clone"
        git(self.root, "clone", "-q", str(self.workspace), str(clone))
        self.assertFalse((clone / "workspace.local.json").exists(), "the local file stays out of the commit")
        self.assertNotIn("160000", git(clone, "ls-files", "-s"))
        self.assertEqual((clone / "scripts/setup-workspace.py").read_bytes(), RESOLVER.read_bytes())
        code, payload = self.workspace_resolver(clone)
        self.assertEqual(code, 0, payload)
        self.assertEqual({e["status"] for e in payload["repos"]}, {"resolved"})
        self.assertEqual(len(payload["repos"]), 4)
        code, report = self.scaffold("plan", clone)
        self.assertEqual(code, 0, report)
        self.assertEqual(self.writes(report), {}, "the recorded facts reproduce the clone byte for byte")


class ResolverCopyTests(MaintainCase):
    """The scaffolded resolver copy follows this package's version."""

    def setUp(self):
        super().setUp()
        self.root = self.tmp / "orchard"
        build_project(self.root, ORCHARD_REPOS)
        self.workspace = self.root / "orchard-workspace"
        self.create_with_init(self.workspace, orchard_facts())
        self.copy = self.workspace / "scripts/setup-workspace.py"
        self.old = b"#!/usr/bin/env python3\nprint('resolver from an older package')\n"

    def pretend_generated(self, content: bytes) -> None:
        """Make the record say `content` is what an older package generated."""
        path = self.workspace / ".workspace-scaffold.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        record["files"]["scripts/setup-workspace.py"]["sha256"] = hashlib.sha256(content).hexdigest()
        path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

    def test_untouched_older_copy_is_refreshed_from_this_package(self):
        self.copy.write_bytes(self.old)
        self.pretend_generated(self.old)
        code, report = self.scaffold("plan", self.workspace, "--diff")
        self.assertEqual(self.actions(report)["scripts/setup-workspace.py"], "update")
        self.assertEqual(self.copy.read_bytes(), self.old, "plan writes nothing")
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 0, report)
        self.assertEqual(self.copy.read_bytes(), RESOLVER.read_bytes())
        code, payload = self.workspace_resolver(self.workspace)
        self.assertEqual(code, 0, payload)
        self.assert_settled(self.workspace)

    def test_customized_copy_is_a_conflict_and_is_replaced_only_on_request(self):
        self.pretend_generated(self.old)
        customized = RESOLVER.read_bytes() + b"# local patch: log every resolution\n"
        self.copy.write_bytes(customized)
        code, report = self.scaffold("plan", self.workspace, "--diff")
        self.assertEqual(code, 1)
        conflict = next(a for a in report["actions"] if a["path"] == "scripts/setup-workspace.py")
        self.assertEqual(conflict["action"], "conflict")
        self.assertIn("-# local patch: log every resolution", conflict["diff"])
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 1)
        self.assertEqual(report["conflicts"], ["scripts/setup-workspace.py"])
        self.assertEqual(self.copy.read_bytes(), customized, "a customized copy is never replaced silently")

        code, report = self.scaffold("apply", self.workspace, "--overwrite", "scripts/setup-workspace.py")
        self.assertEqual(code, 0, report)
        self.assertEqual(self.copy.read_bytes(), RESOLVER.read_bytes())
        self.assert_settled(self.workspace)

    def test_newer_untouched_copy_is_never_downgraded(self):
        newer = RESOLVER.read_bytes().replace(b"\nRESOLVER_VERSION = 1\n", b"\nRESOLVER_VERSION = 99\n", 1)
        self.assertNotEqual(newer, RESOLVER.read_bytes())
        self.copy.write_bytes(newer)
        self.pretend_generated(newer)
        before = tree_bytes(self.workspace)
        code, report = self.scaffold("plan", self.workspace)
        self.assertEqual(code, 0, report)
        action = next(a for a in report["actions"] if a["path"] == "scripts/setup-workspace.py")
        self.assertEqual(action["action"], "newer")
        self.assertIn("version 99 is newer than this package's 1", action["reason"])
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 0, report)
        self.assertEqual(self.copy.read_bytes(), newer, "an older package never downgrades the copy")
        self.assertEqual(tree_bytes(self.workspace), before)
        code, report = self.scaffold("apply", self.workspace, "--overwrite", "scripts/setup-workspace.py")
        self.assertEqual(code, 0, report)
        self.assertEqual(self.copy.read_bytes(), RESOLVER.read_bytes(), "--overwrite is the explicit downgrade")

    def test_adopted_copy_stops_being_managed(self):
        self.pretend_generated(self.old)
        customized = RESOLVER.read_bytes() + b"# local patch\n"
        self.copy.write_bytes(customized)
        code, report = self.scaffold("apply", self.workspace, "--adopt", "scripts/setup-workspace.py")
        self.assertEqual(code, 0, report)
        code, report = self.scaffold("plan", self.workspace)
        self.assertEqual(code, 0, report)
        self.assertEqual(self.actions(report)["scripts/setup-workspace.py"], "preserve")
        code, report = self.scaffold("inventory", self.workspace)
        self.assertEqual(self.statuses(report)["scripts/setup-workspace.py"], "adopted")
        self.assertEqual(self.copy.read_bytes(), customized)


# --------------------------------------------------------------------------
# A hand-written workspace the scaffold has never seen

HAND_AGENTS = """# Lantern Transit

Start here for work across the Lantern repos.

- `lantern-api`: timetable API. Read its `AGENTS.md`.
- `lantern-app`: rider app. Read its `CLAUDE.md`.
- Ask the Night Shift team before renaming a stop id.
"""
HAND_RESOLVER = b"#!/usr/bin/env python3\n# Hand-rolled: prints the sibling paths.\nprint('../lantern-api ../lantern-app')\n"
HAND_FILES = {
    "AGENTS.md": HAND_AGENTS,
    "README.md": "# Lantern workspace\n\nHand-written onboarding.\n",
    "docs/glossary.md": "# Glossary\n\n- **Headway**: minutes between two buses on one route.\n",
    "docs/decisions/0001-gtfs-feeds.md": "# 1. Publish GTFS feeds nightly\n\nAccepted.\n",
    "docs/design/overview.md": "# Design overview\n\nWhiteboard photo transcribed.\n",
    ".gitignore": "*.log\n",
    "workspace.repos.json": json.dumps({
        "schema": 1, "workspace": "lantern",
        "repos": [{"id": "lantern-api", "purpose": "Timetable API",
                   "clone_url": "git@gitlab.com:lantern-transit/lantern-api.git",
                   "path": "../lantern-api", "instructions": ["AGENTS.md"], "notes": "kept by hand"}],
    }, indent=4) + "\n",
}


class HandWrittenWorkspaceTests(MaintainCase):
    def setUp(self):
        super().setUp()
        self.root = self.tmp / "lantern"
        self.relocated = self.tmp / "src" / "lantern api (main checkout)"
        make_repo(self.relocated, {"AGENTS.md": "# lantern-api\n"}, {"origin": "https://gitlab.com/lantern-transit/lantern-api"})
        make_repo(self.root / "lantern-app", {"CLAUDE.md": "# lantern-app\n"}, {"origin": "git@gitlab.com:lantern-transit/lantern-app.git"})
        self.workspace = make_repo(self.root / "lantern-workspace", HAND_FILES)
        (self.workspace / "scripts").mkdir()
        (self.workspace / "scripts/setup-workspace.py").write_bytes(HAND_RESOLVER)
        self.commit(self.workspace, "hand-rolled resolver")
        (self.workspace / "workspace.local.json").write_text(
            json.dumps({"schema": 1, "repos": {"lantern-api": {"path": str(self.relocated)}}}, indent=2) + "\n", encoding="utf-8")
        self.before = tree_bytes(self.workspace)

    def facts_from_inventory(self) -> dict:
        code, report = self.scaffold("inventory", self.workspace)
        self.assertEqual(code, 0)
        facts = json.loads(json.dumps(report["facts_skeleton"]))
        facts["project"] = {"name": "Lantern Transit", "summary": "Timetables and live arrivals for a city bus network."}
        if facts["repos"]:
            facts["repos"][0].update({"owner": "Night Shift team", "area": "Backend"})
        facts["repos"].append({"id": "lantern-app", "purpose": "Rider app", "instructions": ["CLAUDE.md"],
                               "clone_url": "git@gitlab.com:lantern-transit/lantern-app.git", "owner": "Rider team", "area": "Frontend"})
        facts.update({"infrastructure": None, "tracker": None})
        return facts

    def test_package_resolver_reads_the_hand_written_map_without_writing(self):
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 0, payload)
        api = self.by_id(payload)["lantern-api"]
        self.assertEqual((api["source"], api["path"]), ("override", str(self.relocated)))
        self.assertEqual(tree_bytes(self.workspace), self.before)

    def test_inventory_classifies_the_layout_and_offers_a_skeleton(self):
        code, report = self.scaffold("inventory", self.workspace)
        self.assertEqual(code, 0)
        self.assertFalse(report["scaffolded"])
        statuses = self.statuses(report)
        for path in ("AGENTS.md", "README.md", "docs/glossary.md", "workspace.repos.json", "scripts/setup-workspace.py"):
            self.assertEqual(statuses[path], "user-owned", path)
        self.assertEqual(statuses["CLAUDE.md"], "missing")
        self.assertEqual({k: v["path"] for k, v in report["layout"].items() if v["from"] == "detected"},
                         {"glossary": "docs/glossary.md", "adr": "docs/decisions", "architecture": "docs/design"})
        self.assertEqual(report["layout"]["conventions"]["from"], "default (absent)")
        self.assertEqual(set(report["facts_skeleton"]["layout"]), {"glossary", "adr", "architecture"})
        self.assertFalse(report["gitignore_ignores_local"])
        self.assertEqual(report["facts_skeleton_source"], "manifest")
        self.assertEqual([r["id"] for r in report["facts_skeleton"]["repos"]], ["lantern-api"])
        self.assertEqual(report["facts_skeleton"]["workspace"], {"id": "lantern"}, "the manifest's workspace id is kept")
        self.assertEqual(tree_bytes(self.workspace), self.before)

    def test_plan_fills_only_the_gaps_and_keeps_every_hand_written_file(self):
        code, report = self.scaffold("plan", self.workspace, facts=self.facts_from_inventory())
        self.assertEqual(code, 0, report)
        self.assertEqual(tree_bytes(self.workspace), self.before)
        actions = self.actions(report)
        for path in ("AGENTS.md", "README.md", "docs/glossary.md", "scripts/setup-workspace.py"):
            self.assertEqual(actions[path], "preserve", path)
        self.assertEqual(actions["workspace.repos.json"], "merge")
        self.assertEqual(actions[".gitignore"], "merge")
        for path in ("CLAUDE.md", "docs/decisions/README.md", "docs/design/README.md", "docs/design/c1-context.md",
                     "docs/conventions/workspace-ownership.md", "docs/journeys/README.md"):
            self.assertEqual(actions[path], "create", path)
        self.assertFalse(any(path.startswith(("docs/adr/", "docs/architecture/")) for path in actions))
        self.assertIn("AGENTS.md does not mention scripts/setup-workspace.py", "\n".join(report["advisories"]))

    def test_apply_adopts_the_workspace_without_clobbering_it(self):
        code, report = self.scaffold("apply", self.workspace, facts=self.facts_from_inventory())
        self.assertEqual(code, 0, report)
        after = tree_bytes(self.workspace)
        for path in ("AGENTS.md", "README.md", "docs/glossary.md", "docs/decisions/0001-gtfs-feeds.md",
                     "docs/design/overview.md", "scripts/setup-workspace.py", "workspace.local.json"):
            self.assertEqual(after[path], self.before[path], f"{path} must be kept byte for byte")
        manifest_text = after["workspace.repos.json"].decode()
        self.assertTrue(manifest_text.startswith('{\n  "schema": 1'), "a merged manifest is rewritten as canonical JSON")
        manifest = json.loads(manifest_text)
        self.assertEqual(manifest["repos"][0], json.loads(self.before["workspace.repos.json"])["repos"][0])
        self.assertEqual([r["id"] for r in manifest["repos"]], ["lantern-api", "lantern-app"])
        self.assertIn("[1. Publish GTFS feeds nightly](0001-gtfs-feeds.md)", after["docs/decisions/README.md"].decode())
        self.assertEqual(git(self.workspace, "check-ignore", "workspace.local.json"), "workspace.local.json")

        code, report = self.scaffold("inventory", self.workspace)
        self.assertTrue(report["scaffolded"])
        statuses = self.statuses(report)
        self.assertEqual(statuses["AGENTS.md"], "user-owned")
        self.assertEqual(statuses["scripts/setup-workspace.py"], "user-owned")
        self.assertEqual(statuses["CLAUDE.md"], "generated")
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 0, payload)
        self.assertEqual(self.by_id(payload)["lantern-api"]["source"], "override")

    def test_rerun_after_adoption_is_byte_identical(self):
        facts = self.facts_from_inventory()
        self.scaffold("apply", self.workspace, facts=facts)
        first = tree_bytes(self.workspace)
        code, report = self.scaffold("apply", self.workspace, facts=facts)
        self.assertEqual(code, 0, report)
        self.assertEqual(tree_bytes(self.workspace), first)
        self.assertEqual(set(self.actions(report).values()), {"unchanged", "preserve"})
        self.assert_settled(self.workspace)

    def test_switching_to_the_package_resolver_is_explicit(self):
        self.scaffold("apply", self.workspace, facts=self.facts_from_inventory())
        code, report = self.scaffold("plan", self.workspace, "--overwrite", "scripts/setup-workspace.py")
        self.assertEqual(self.actions(report)["scripts/setup-workspace.py"], "overwrite")
        self.assertEqual((self.workspace / "scripts/setup-workspace.py").read_bytes(), HAND_RESOLVER)
        code, report = self.scaffold("apply", self.workspace, "--overwrite", "scripts/setup-workspace.py")
        self.assertEqual(code, 0, report)
        self.assertEqual((self.workspace / "scripts/setup-workspace.py").read_bytes(), RESOLVER.read_bytes())
        code, payload = self.workspace_resolver(self.workspace)
        self.assertEqual(code, 0, payload)
        self.assertEqual(self.by_id(payload)["lantern-api"]["path"], str(self.relocated))
        code, report = self.scaffold("plan", self.workspace)
        self.assertEqual(self.actions(report)["scripts/setup-workspace.py"], "unchanged", "the copy is now managed")
        self.assert_settled(self.workspace)

    def test_workspace_without_a_manifest_gets_one_from_the_facts(self):
        (self.workspace / "workspace.repos.json").unlink()
        shutil.rmtree(self.workspace / "scripts")
        facts = self.facts_from_inventory()
        self.assertEqual(facts["repos"][0]["id"], "lantern-app", "the skeleton has no repos without a manifest")
        facts["repos"].insert(0, {"id": "lantern-api", "purpose": "Timetable API", "instructions": ["AGENTS.md"],
                                  "clone_url": "git@gitlab.com:lantern-transit/lantern-api.git"})
        code, report = self.scaffold("apply", self.workspace, facts=facts)
        self.assertEqual(code, 0, report)
        self.assertEqual(self.actions(report)["workspace.repos.json"], "create")
        self.assertEqual(self.actions(report)["scripts/setup-workspace.py"], "create")
        code, payload = self.workspace_resolver(self.workspace)
        self.assertEqual(code, 0, payload)
        self.assertEqual(self.by_id(payload)["lantern-api"]["source"], "override")
        self.assertEqual(self.by_id(payload)["lantern-app"]["source"], "default")
        self.assert_settled(self.workspace)
