"""Update path of the scaffold tool (verification item 3).

An existing workspace with hand-written instructions, a nonstandard layout,
and a machine-local override keeps its content; only the intended gaps are
filled; reruns are byte-identical. Generated files that were customized are
reported as conflicts and never overwritten without an explicit request.
"""

from __future__ import annotations

import hashlib
import json
import os
import unittest
from pathlib import Path

from workspace_fixtures import (
    ORCHARD_REPOS, RESOLVER, TempCase, build_project, git, make_repo, orchard_facts, tree_bytes,
)

HAND_AGENTS = """# Kestrel Robotics

Start here for work across the Kestrel repos.

- `kestrel-firmware`: flight controller firmware. Read its `AGENTS.md`.
- Ask in #kestrel-dev before changing the telemetry wire format.
"""
HAND_README = "# Kestrel workspace\n\nHand-written onboarding that predates the scaffold.\n"
HAND_GLOSSARY = "# Glossary\n\n- **Sortie**: one powered flight, takeoff to landing.\n"


def kestrel_facts(override_dir_name: str = "firmware checkout") -> dict:
    return {
        "schema": 1,
        "project": {"name": "Kestrel Robotics", "summary": "Autonomous survey drones and their ground station."},
        "repos": [
            {"id": "kestrel-firmware", "purpose": "Flight controller firmware", "instructions": ["AGENTS.md"],
             "clone_url": "git@github.com:kestrel-robotics/kestrel-firmware.git", "path": "../kestrel-firmware", "owner": "Avionics"},
            {"id": "kestrel-ground", "purpose": "Ground station app", "instructions": ["CLAUDE.md"],
             "clone_url": "https://github.com/kestrel-robotics/kestrel-ground.git", "owner": "Ground team"},
        ],
        "infrastructure": None,
        "tracker": {"name": "GitHub Issues"},
        "glossary": [{"term": "Sortie", "definition": "One powered flight."},
                     {"term": "Waypoint", "definition": "A position a mission flies through."}],
        "systems": [{
            "name": "Kestrel Survey", "description": "Plans and flies survey missions.",
            "actors": [{"name": "Pilot", "description": "Plans missions"}], "external_systems": [],
            "containers": [
                {"name": "Firmware", "repo": "kestrel-firmware", "technology": "C", "description": "Flies the drone"},
                {"name": "Ground Station", "repo": "kestrel-ground", "technology": "Qt", "description": "Mission planning"},
            ],
            "relationships": [{"from": "Ground Station", "to": "Firmware", "description": "Uploads missions"}],
        }],
    }


class ExistingWorkspaceTests(TempCase):
    def setUp(self):
        super().setUp()
        self.root = self.tmp / "kestrel"
        moved = self.tmp / "my drives" / "firmware checkout"
        make_repo(moved, {"AGENTS.md": "# firmware\n"}, {"origin": "https://github.com/kestrel-robotics/kestrel-firmware"})
        make_repo(self.root / "kestrel-ground", {"CLAUDE.md": "# ground\n"}, {"origin": "git@github.com:kestrel-robotics/kestrel-ground.git"})
        self.moved = moved
        self.workspace = make_repo(self.root / "kestrel-workspace", {
            "AGENTS.md": HAND_AGENTS,
            "README.md": HAND_README,
            "docs/glossary.md": HAND_GLOSSARY,
            "docs/decisions/0001-use-mqtt.md": "# 1. Use MQTT for telemetry\n\nAccepted.\n",
            "docs/decisions/0002-pin-toolchain.md": "# 2. Pin the ARM toolchain\n\nAccepted.\n",
            "docs/design/overview.md": "# Design overview\n\nHand-drawn.\n",
            ".gitignore": "node_modules/\n*.log\n",
            "workspace.repos.json": json.dumps({
                "schema": 1, "workspace": "kestrel",
                "repos": [{"id": "kestrel-firmware", "purpose": "Firmware (hand-written entry)",
                           "clone_url": "git@github.com:kestrel-robotics/kestrel-firmware.git",
                           "path": "../kestrel-firmware", "instructions": ["AGENTS.md"], "notes": "kept by hand"}],
            }, indent=4) + "\n",
        })
        (self.workspace / "workspace.local.json").write_text(
            json.dumps({"schema": 1, "repos": {"kestrel-firmware": {"path": str(moved)}}}, indent=2) + "\n", encoding="utf-8")
        self.before = tree_bytes(self.workspace)

    def test_plan_reports_gaps_and_writes_nothing(self):
        code, report = self.scaffold("plan", self.workspace, facts=kestrel_facts())
        self.assertEqual(code, 0, report)
        self.assertEqual(tree_bytes(self.workspace), self.before, "plan is a dry run")
        actions = self.actions(report)
        for path in ("AGENTS.md", "README.md", "docs/glossary.md"):
            self.assertEqual(actions[path], "preserve", path)
        self.assertEqual(actions[".gitignore"], "merge")
        self.assertEqual(actions["workspace.repos.json"], "merge")
        for path in ("CLAUDE.md", "scripts/setup-workspace.py", "docs/decisions/README.md", "docs/design/README.md",
                     "docs/design/c1-context.md", "docs/design/c2-containers.md", "docs/conventions/workspace-ownership.md",
                     "docs/journeys/README.md"):
            self.assertEqual(actions[path], "create", path)
        layout = {key: value["path"] for key, value in report["layout"].items()}
        self.assertEqual(layout, {"glossary": "docs/glossary.md", "adr": "docs/decisions", "conventions": "docs/conventions",
                                  "architecture": "docs/design", "journeys": "docs/journeys"})
        self.assertEqual(report["layout"]["adr"]["from"], "detected")
        advisories = "\n".join(report["advisories"])
        self.assertIn("does not mention scripts/setup-workspace.py", advisories)
        self.assertIn("'kestrel-ground'", advisories)
        self.assertIn("differs from the facts in purpose", advisories)
        self.assertIn("docs/glossary.md does not define 'Waypoint' from the facts", advisories)
        self.assertNotIn("'Sortie' from the facts", advisories, "a term the hand-written glossary has is not flagged")

    def test_apply_fills_only_the_gaps_and_preserves_content_and_overrides(self):
        code, report = self.scaffold("apply", self.workspace, facts=kestrel_facts())
        self.assertEqual(code, 0, report)
        after = tree_bytes(self.workspace)
        for path in ("AGENTS.md", "README.md", "docs/glossary.md", "workspace.local.json",
                     "docs/decisions/0001-use-mqtt.md", "docs/decisions/0002-pin-toolchain.md", "docs/design/overview.md"):
            self.assertEqual(after[path], self.before[path], f"{path} must be preserved byte for byte")
        self.assertFalse((self.workspace / "docs/adr").exists(), "the existing decisions folder is reused")
        self.assertFalse((self.workspace / "docs/architecture").exists(), "the existing design folder is reused")
        self.assertFalse((self.workspace / "GLOSSARY.md").exists())

        gitignore = after[".gitignore"].decode()
        self.assertTrue(gitignore.startswith("node_modules/\n*.log\n"))
        self.assertIn("\nworkspace.local.json\n", gitignore)
        manifest = json.loads(after["workspace.repos.json"])
        self.assertEqual(manifest["repos"][0], json.loads(self.before["workspace.repos.json"])["repos"][0])
        self.assertEqual([r["id"] for r in manifest["repos"]], ["kestrel-firmware", "kestrel-ground"])
        self.assertEqual(manifest["repos"][1]["path"], "../kestrel-ground")

        index = after["docs/decisions/README.md"].decode()
        self.assertIn("- [1. Use MQTT for telemetry](0001-use-mqtt.md)", index)
        self.assertIn("- [2. Pin the ARM toolchain](0002-pin-toolchain.md)", index)
        self.assertIn("- [Design overview](overview.md)", after["docs/design/README.md"].decode(), "existing design docs are linked in place")
        self.assertEqual(after["CLAUDE.md"], b"@AGENTS.md\n")
        self.assertEqual(after["scripts/setup-workspace.py"], RESOLVER.read_bytes())

        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 0, payload)
        repos = self.by_id(payload)
        self.assertEqual((repos["kestrel-firmware"]["source"], repos["kestrel-firmware"]["path"]), ("override", str(self.moved)))
        self.assertEqual(repos["kestrel-ground"]["source"], "default")
        self.assertEqual(git(self.workspace, "check-ignore", "workspace.local.json"), "workspace.local.json")

    def test_reapplying_is_byte_identical(self):
        self.scaffold("apply", self.workspace, facts=kestrel_facts())
        first = tree_bytes(self.workspace)
        code, report = self.scaffold("apply", self.workspace, facts=kestrel_facts())
        self.assertEqual(code, 0, report)
        self.assertEqual(tree_bytes(self.workspace), first)
        self.assertEqual(set(self.actions(report).values()), {"unchanged", "preserve"})
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 0, report)
        self.assertEqual(tree_bytes(self.workspace), first, "the recorded facts reproduce the same result")

    def test_inventory_classifies_the_unscaffolded_layout(self):
        code, report = self.scaffold("inventory", self.workspace)
        self.assertEqual(code, 0)
        self.assertFalse(report["scaffolded"])
        statuses = {entry["path"]: entry["status"] for entry in report["files"]}
        self.assertEqual(statuses["AGENTS.md"], "user-owned")
        self.assertEqual(statuses["CLAUDE.md"], "missing")
        self.assertEqual(statuses["docs/decisions/README.md"], "missing")
        self.assertFalse(report["gitignore_ignores_local"])
        self.assertTrue(report["local_overrides_present"])
        skeleton = report["facts_skeleton"]
        self.assertEqual([r["id"] for r in skeleton["repos"]], ["kestrel-firmware"])
        self.assertEqual(skeleton["layout"]["adr"], "docs/decisions")
        self.assertTrue(skeleton["project"]["name"].startswith("TODO(workspace-repo):"))
        self.assertEqual(skeleton["workspace"], {"id": "kestrel"}, "the manifest's workspace id carries over")
        self.assertEqual(tree_bytes(self.workspace), self.before)
        code, report = self.scaffold("plan", self.workspace, facts=skeleton)
        self.assertEqual(code, 2, "a skeleton TODO left in the facts is refused")
        self.assertIn("facts.project.name, facts.project.summary still hold", report["error"])

        self.scaffold("apply", self.workspace, facts=kestrel_facts())
        (self.workspace / "docs/design/README.md").write_text("# Design\n\nRewritten by hand.\n", encoding="utf-8")
        code, report = self.scaffold("inventory", self.workspace)
        statuses = {entry["path"]: entry["status"] for entry in report["files"]}
        self.assertEqual(statuses["CLAUDE.md"], "generated")
        self.assertEqual(statuses["docs/design/README.md"], "customized")
        self.assertEqual(statuses["AGENTS.md"], "user-owned")
        self.assertEqual(report["facts_skeleton_source"], "record")


class GeneratedFileOwnershipTests(TempCase):
    """Three-way decisions on files the scaffold generated earlier."""

    def setUp(self):
        super().setUp()
        self.root = self.tmp / "orchard"
        build_project(self.root, ORCHARD_REPOS)
        self.workspace = self.root / "orchard-workspace"
        self.workspace.mkdir()
        code, report = self.scaffold("create", self.workspace, facts=orchard_facts())
        self.assertEqual(code, 0, report)
        self.custom = (self.workspace / "AGENTS.md").read_text(encoding="utf-8") + "\n## Team notes\n\nDeploys freeze on Fridays.\n"
        (self.workspace / "AGENTS.md").write_text(self.custom, encoding="utf-8")
        (self.workspace / "workspace.local.json").write_text('{"schema": 1, "repos": {}}\n', encoding="utf-8")

    def grown_facts(self) -> dict:
        facts = orchard_facts()
        facts["repos"].append({"id": "orchard-mobile", "purpose": "Driver app", "instructions": ["AGENTS.md"],
                               "clone_url": "git@github.com:orchard-freight/orchard-mobile.git", "owner": "Driver team"})
        return facts

    def record(self) -> dict:
        return json.loads((self.workspace / ".workspace-scaffold.json").read_text(encoding="utf-8"))

    def test_customized_file_without_new_output_is_kept_quietly(self):
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 0, report)
        self.assertEqual(self.actions(report)["AGENTS.md"], "customized")
        self.assertEqual(report["conflicts"], [])
        self.assertEqual((self.workspace / "AGENTS.md").read_text(encoding="utf-8"), self.custom)

    def test_customized_file_with_new_output_is_a_conflict_and_is_not_overwritten(self):
        recorded_hash = self.record()["files"]["AGENTS.md"]["sha256"]
        local_before = (self.workspace / "workspace.local.json").read_bytes()
        code, report = self.scaffold("plan", self.workspace, "--diff", facts=self.grown_facts())
        self.assertEqual(code, 1)
        conflict = next(a for a in report["actions"] if a["path"] == "AGENTS.md")
        self.assertEqual(conflict["action"], "conflict")
        self.assertIn("+| `orchard-mobile`", conflict["diff"])
        self.assertIn("-## Team notes", conflict["diff"])

        code, report = self.scaffold("apply", self.workspace, facts=self.grown_facts())
        self.assertEqual(code, 1, report)
        self.assertEqual(report["conflicts"], ["AGENTS.md"])
        self.assertEqual((self.workspace / "AGENTS.md").read_text(encoding="utf-8"), self.custom)
        actions = self.actions(report)
        self.assertEqual(actions["README.md"], "update", "untouched generated files are refreshed")
        self.assertEqual(actions["workspace.repos.json"], "merge")
        self.assertIn("orchard-mobile", (self.workspace / "README.md").read_text(encoding="utf-8"))
        self.assertEqual(self.record()["files"]["AGENTS.md"]["sha256"], recorded_hash, "the base stays until resolved")
        self.assertEqual((self.workspace / "workspace.local.json").read_bytes(), local_before)

        settled = tree_bytes(self.workspace)
        code, report = self.scaffold("apply", self.workspace, facts=self.grown_facts())
        self.assertEqual(code, 1)
        self.assertEqual(tree_bytes(self.workspace), settled, "a rerun with an open conflict is stable")

    def test_resolve_keeps_the_hand_merge_and_advances_the_base(self):
        self.scaffold("apply", self.workspace, facts=self.grown_facts())
        merged = self.custom.replace("## Where to look", "Also: `orchard-mobile`.\n\n## Where to look")
        (self.workspace / "AGENTS.md").write_text(merged, encoding="utf-8")
        code, report = self.scaffold("apply", self.workspace, "--resolve", "AGENTS.md", facts=self.grown_facts())
        self.assertEqual(code, 0, report)
        self.assertEqual(self.actions(report)["AGENTS.md"], "resolve")
        self.assertEqual((self.workspace / "AGENTS.md").read_text(encoding="utf-8"), merged)
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 0)
        self.assertEqual(self.actions(report)["AGENTS.md"], "customized")

    def test_overwrite_replaces_only_on_request(self):
        code, report = self.scaffold("apply", self.workspace, "--overwrite", "AGENTS.md", facts=self.grown_facts())
        self.assertEqual(code, 0, report)
        text = (self.workspace / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotIn("Team notes", text)
        self.assertIn("`orchard-mobile`", text)
        code, report = self.scaffold("plan", self.workspace)
        self.assertEqual(self.actions(report)["AGENTS.md"], "unchanged")

    def test_adopt_stops_managing_a_file(self):
        code, report = self.scaffold("apply", self.workspace, "--adopt", "AGENTS.md", facts=self.grown_facts())
        self.assertEqual(code, 0, report)
        self.assertEqual((self.workspace / "AGENTS.md").read_text(encoding="utf-8"), self.custom)
        self.assertIn("AGENTS.md", self.record()["adopted"])
        self.assertNotIn("AGENTS.md", self.record()["files"])
        facts = self.grown_facts()
        facts["repos"][0]["owner"] = "Renamed team"
        code, report = self.scaffold("apply", self.workspace, facts=facts)
        self.assertEqual(code, 0)
        self.assertEqual(self.actions(report)["AGENTS.md"], "preserve")

    def test_untouched_resolver_copy_is_refreshed_and_a_customized_copy_conflicts(self):
        copy = self.workspace / "scripts/setup-workspace.py"
        old = b"#!/usr/bin/env python3\nprint('older resolver')\n"
        copy.write_bytes(old)
        record = self.record()
        record["files"]["scripts/setup-workspace.py"]["sha256"] = hashlib.sha256(old).hexdigest()
        (self.workspace / ".workspace-scaffold.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(self.actions(report)["scripts/setup-workspace.py"], "update")
        self.assertEqual(copy.read_bytes(), RESOLVER.read_bytes())

        record = self.record()
        record["files"]["scripts/setup-workspace.py"]["sha256"] = hashlib.sha256(old).hexdigest()
        (self.workspace / ".workspace-scaffold.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        customized = RESOLVER.read_bytes() + b"# local patch: extra logging\n"
        copy.write_bytes(customized)
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 1)
        self.assertEqual(report["conflicts"], ["scripts/setup-workspace.py"])
        self.assertEqual(copy.read_bytes(), customized)

    def test_deleted_generated_file_stays_deleted_unless_requested(self):
        (self.workspace / "GLOSSARY.md").unlink()
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 0)
        self.assertEqual(self.actions(report)["GLOSSARY.md"], "deleted")
        self.assertFalse((self.workspace / "GLOSSARY.md").exists())
        code, report = self.scaffold("apply", self.workspace, "--include-deleted")
        self.assertEqual(self.actions(report)["GLOSSARY.md"], "create")
        self.assertTrue((self.workspace / "GLOSSARY.md").exists())

    def test_file_no_longer_produced_is_reported_orphaned_and_kept(self):
        facts = orchard_facts()
        facts["journeys"] = []
        code, report = self.scaffold("apply", self.workspace, facts=facts)
        self.assertEqual(code, 0, report)
        self.assertEqual(self.actions(report)["docs/journeys/book-a-reefer.md"], "orphaned")
        self.assertTrue((self.workspace / "docs/journeys/book-a-reefer.md").exists())
        index = (self.workspace / "docs/journeys/README.md").read_text(encoding="utf-8")
        self.assertIn("(book-a-reefer.md)", index, "the index still lists the kept file")

    def test_hand_added_docs_join_the_generated_indexes(self):
        (self.workspace / "docs/adr/0001-share-one-booking-id.md").write_text("# 1. Share one booking id\n", encoding="utf-8")
        (self.workspace / "docs/conventions/commit-style.md").write_text("# Commit style\n", encoding="utf-8")
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 0)
        self.assertEqual(self.actions(report)["docs/adr/README.md"], "update")
        self.assertIn("[1. Share one booking id](0001-share-one-booking-id.md)", (self.workspace / "docs/adr/README.md").read_text(encoding="utf-8"))
        self.assertIn("[Commit style](commit-style.md)", (self.workspace / "docs/conventions/README.md").read_text(encoding="utf-8"))

    def test_recorded_layout_outside_the_workspace_is_rejected(self):
        record = self.record()
        record["layout"]["adr"] = "../escaped"
        (self.workspace / ".workspace-scaffold.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        for command in ("plan", "apply", "inventory"):
            code, report = self.scaffold(command, self.workspace)
            self.assertEqual(code, 2, report)
            self.assertIn("layout must map", report["error"])
        self.assertFalse((self.root / "escaped").exists())

    def test_symlinked_folder_pointing_outside_is_a_conflict(self):
        outside = self.tmp / "outside"
        outside.mkdir()
        adr = self.workspace / "docs/adr"
        (adr / "README.md").unlink()
        adr.rmdir()
        adr.symlink_to(outside, target_is_directory=True)
        code, report = self.scaffold("apply", self.workspace, "--include-deleted")
        self.assertEqual(code, 1, report)
        action = next(a for a in report["actions"] if a["path"] == "docs/adr/README.md")
        self.assertEqual(action["action"], "conflict")
        self.assertIn("outside the workspace", action["reason"])
        self.assertEqual(list(outside.iterdir()), [], "nothing is written through the symlink")

    def test_a_file_where_a_folder_belongs_is_a_conflict_not_a_crash(self):
        workspace = make_repo(self.tmp / "file-in-the-way", {"docs": "notes kept in a plain file\n"})
        code, report = self.scaffold("plan", workspace, facts=orchard_facts())
        self.assertEqual(code, 1, report)
        actions = {a["path"]: a for a in report["actions"]}
        self.assertEqual(actions["docs/adr/README.md"]["action"], "conflict")
        self.assertIn("docs is a file where a folder is needed", actions["docs/adr/README.md"]["reason"])
        code, report = self.scaffold("apply", workspace, facts=orchard_facts())
        self.assertEqual(code, 1, report)
        self.assertEqual((workspace / "docs").read_text(encoding="utf-8"), "notes kept in a plain file\n")
        self.assertTrue((workspace / "AGENTS.md").is_file(), "the other files are still written")

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root ignores file permissions")
    def test_a_failed_write_exits_2_and_records_only_what_was_written(self):
        (self.workspace / "docs/adr/0001-share-one-booking-id.md").write_text("# 1. Share one booking id\n", encoding="utf-8")
        index = self.workspace / "docs/adr/README.md"
        before = self.record()["files"]["docs/adr/README.md"]
        index.chmod(0o444)
        self.addCleanup(index.chmod, 0o644)
        code, report = self.scaffold("apply", self.workspace, facts=self.grown_facts())
        self.assertEqual(code, 2, report)
        self.assertIn("docs/adr/README.md", report["error"])
        self.assertEqual(self.actions(report)["docs/adr/README.md"], "failed")
        self.assertEqual(self.actions(report)["README.md"], "update")
        self.assertIn("orchard-mobile", (self.workspace / "README.md").read_text(encoding="utf-8"))
        record = self.record()
        self.assertEqual(record["files"]["docs/adr/README.md"], before, "the failed file keeps its old base")
        self.assertEqual(record["files"]["README.md"]["sha256"], hashlib.sha256((self.workspace / "README.md").read_bytes()).hexdigest())
        index.chmod(0o644)
        code, report = self.scaffold("apply", self.workspace)
        self.assertEqual(code, 1, report)
        self.assertEqual(self.actions(report)["docs/adr/README.md"], "update", "a rerun picks the failed write up again")

    def test_bad_record_or_missing_facts_is_a_usage_error(self):
        empty = self.tmp / "empty"
        empty.mkdir()
        code, report = self.scaffold("plan", empty)
        self.assertEqual(code, 2)
        self.assertIn("no facts", report["error"])
        (self.workspace / ".workspace-scaffold.json").write_text("{not json", encoding="utf-8")
        code, report = self.scaffold("plan", self.workspace)
        self.assertEqual(code, 2)
