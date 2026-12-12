"""Create path of the scaffold tool (verification items 1, 4, and 5).

1. A workspace created from sibling repos maps their actual instruction
   files, resolves independent checkouts, and registers no submodules or
   gitlinks.
4. A second project with a different repo count and tracker produces output
   built only from its own facts.
5. The packaged resolver works against a fresh clone without repo-local code.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from workspace_fixtures import (
    ORCHARD_REPOS, RESOLVER, SCAFFOLD, TIDEWATER_REPOS, TempCase, build_project, generated_text, git,
    make_repo, orchard_facts, run_script, tidewater_facts, tree_bytes,
)


class CreateCase(TempCase):
    def create(self, root: Path, repos: dict, facts: dict, name: str) -> Path:
        build_project(root, repos)
        workspace = root / name
        workspace.mkdir()
        git(workspace, "init", "-q", "-b", "main")
        code, report = self.scaffold("create", workspace, facts=facts)
        self.assertEqual(code, 0, report)
        self.assertTrue(report["applied"])
        return workspace

    def commit(self, workspace: Path) -> None:
        git(workspace, "add", "-A")
        git(workspace, "commit", "-q", "-m", "scaffold workspace")


class CreateFromSiblingsTests(CreateCase):
    def setUp(self):
        super().setUp()
        self.root = self.tmp / "orchard"
        self.workspace = self.create(self.root, ORCHARD_REPOS, orchard_facts(), "orchard-workspace")

    def test_generates_the_contract_layout(self):
        files = set(tree_bytes(self.workspace))
        expected = {
            "AGENTS.md", "CLAUDE.md", "README.md", "GLOSSARY.md", ".gitignore", ".workspace/repos.json",
            ".workspace/scaffold.json",
            "docs/adr/README.md", "docs/conventions/README.md", "docs/conventions/workspace-ownership.md",
            "docs/architecture/README.md", "docs/architecture/c1-context.md", "docs/architecture/c2-containers.md",
            "docs/journeys/README.md", "docs/journeys/book-a-reefer.md",
        }
        self.assertEqual(files, expected)
        self.assertNotIn(".workspace/local.json", files, "the default layout needs no override file")

    def test_repo_map_points_to_each_repos_actual_instruction_files(self):
        agents = (self.workspace / "AGENTS.md").read_text(encoding="utf-8")
        manifest = json.loads((self.workspace / ".workspace/repos.json").read_text(encoding="utf-8"))
        for entry in manifest["repos"]:
            checkout = self.root / entry["id"]
            self.assertTrue(entry["instructions"], entry["id"])
            for name in entry["instructions"]:
                self.assertTrue((checkout / name).is_file(), f"{entry['id']}/{name} must exist in the checkout")
                self.assertIn(f"https://github.com/orchard-freight/{entry['id']}/blob/HEAD/{name}", agents)
        row = next(line for line in agents.splitlines() if line.startswith("| `orchard-infra`"))
        self.assertIn("| `CLAUDE.md` ([published](https://github.com/orchard-freight/orchard-infra/blob/HEAD/CLAUDE.md)) |", row,
                      "instruction files are checkout-relative paths, with the published copy second")
        self.assertNotIn("AGENTS.md", row, "orchard-infra has no AGENTS.md; the map must not invent one")
        self.assertIn("ordinary cross-repo work needs no setup skill or Python script", agents)
        self.assertIn("A stale override never silently falls back", agents)
        self.assertIn("Personalize this machine", agents)
        self.assertIn("can optionally automate", agents)
        self.assertNotIn("SKILL_DIR", agents)
        self.assertIn("git -C PATH rev-parse --show-toplevel", agents)
        self.assertNotIn(str(RESOLVER.parent.parent), agents)
        self.assertIn("### Backend", agents)

    def test_generated_local_override_example_is_valid_and_shared_docs_need_no_tool_path(self):
        agents = (self.workspace / "AGENTS.md").read_text()
        example = json.loads(re.search(r"```json\n(.*?)\n```", agents, re.S).group(1))
        self.assertEqual(example["schema"], 1)
        self.assertEqual(example["repos"]["REPO_ID"]["path"], "../alternate-checkout")
        readme = (self.workspace / "README.md").read_text()
        self.assertIn("Ordinary use needs no installed skill or Python script", readme)
        self.assertIn("run `update-workspace-repo`", readme)
        self.assertNotIn("SKILL_DIR", readme)
        self.assertNotIn("python3", agents + readme)

    def test_entry_points_gitignore_and_manifest(self):
        self.assertEqual((self.workspace / "CLAUDE.md").read_text(encoding="utf-8"), "@AGENTS.md\n")
        gitignore = (self.workspace / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn(".workspace/local.json", gitignore)
        manifest = json.loads((self.workspace / ".workspace/repos.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema"], 1)
        self.assertEqual([r["path"] for r in manifest["repos"]], ["../orchard-api", "../orchard-web", "../orchard-infra"])
        self.assertEqual(manifest["repos"][0]["clone_url"], "https://github.com/orchard-freight/orchard-api")
        self.assertFalse((self.workspace / "scripts").exists())

    def test_independent_checkouts_resolve_and_no_gitlinks_are_registered(self):
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 0, payload)
        self.assertEqual({e["status"] for e in payload["repos"]}, {"resolved"})
        self.assertEqual(self.by_id(payload)["orchard-api"]["identity"], "remote origin", "SSH origin matches HTTPS clone_url")
        (self.workspace / ".workspace/local.json").write_text('{"schema": 1, "repos": {}}\n', encoding="utf-8")
        self.commit(self.workspace)
        index = git(self.workspace, "ls-files", "-s").splitlines()
        self.assertTrue(index)
        self.assertFalse([line for line in index if line.startswith("160000")], "child repos must not be gitlinks")
        self.assertFalse((self.workspace / ".gitmodules").exists())
        self.assertEqual(git(self.workspace, "submodule", "status"), "")
        self.assertNotIn(".workspace/local.json", git(self.workspace, "ls-files"))
        self.assertEqual(git(self.workspace, "check-ignore", ".workspace/local.json"), ".workspace/local.json")
        for repo_id in ORCHARD_REPOS:
            self.assertEqual(git(self.root / repo_id, "status", "--porcelain"), "", f"{repo_id} must be untouched")

    def test_no_placeholders_and_no_todos_when_facts_are_complete(self):
        self.assert_no_placeholders(self.workspace)
        code, report = self.scaffold("plan", self.workspace)
        self.assertEqual(code, 0)
        self.assertEqual(report["todos"], [])
        self.assertEqual(set(self.actions(report).values()), {"unchanged"})

    def test_rerun_is_byte_identical(self):
        before = tree_bytes(self.workspace)
        for _ in range(2):
            code, report = self.scaffold("apply", self.workspace, facts=orchard_facts())
            self.assertEqual(code, 0, report)
        self.assertEqual(tree_bytes(self.workspace), before)

    def test_record_hashes_every_generated_file(self):
        self.assert_portable(self.workspace)
        record = json.loads((self.workspace / ".workspace/scaffold.json").read_text(encoding="utf-8"))
        self.assertEqual(record["template_version"], "3")
        self.assertEqual(set(record["files"]), set(tree_bytes(self.workspace)) - {".workspace/scaffold.json"})
        self.assertEqual(record["facts"], orchard_facts())
        self.assertNotRegex(json.dumps(record), r"20\d\d-\d\d-\d\dT", "no timestamps: reruns stay stable")

    def test_create_refuses_an_existing_workspace(self):
        code, report = self.scaffold("create", self.workspace, facts=orchard_facts())
        self.assertEqual(code, 3)
        other = self.tmp / "has-agents"
        make_repo(other, {"AGENTS.md": "# Hand-written\n"})
        code, report = self.scaffold("create", other, facts=orchard_facts())
        self.assertEqual(code, 3)
        self.assertIn("AGENTS.md", report["existing"])
        self.assertEqual((other / "AGENTS.md").read_text(encoding="utf-8"), "# Hand-written\n")
        self.assertFalse((other / "GLOSSARY.md").exists(), "a refused create writes nothing")

    def test_create_keeps_a_starter_readme_and_license(self):
        other = make_repo(self.tmp / "fresh-hosted-repo", {"README.md": "# Hand-written\n", "LICENSE": "MIT\n"})
        code, report = self.scaffold("create", other, facts=orchard_facts())
        self.assertEqual(code, 0, report)
        self.assertEqual(self.actions(report)["README.md"], "preserve")
        self.assertEqual((other / "README.md").read_text(encoding="utf-8"), "# Hand-written\n")
        self.assertEqual((other / "LICENSE").read_text(encoding="utf-8"), "MIT\n")
        self.assertTrue((other / "AGENTS.md").is_file())
        self.assertIn("README.md lacks portable checkout setup", "\n".join(report["advisories"]))
        record = json.loads((other / ".workspace/scaffold.json").read_text(encoding="utf-8"))
        self.assertNotIn("README.md", record["files"], "the kept README stays user-owned")

    def test_architecture_and_journey_content_comes_from_facts(self):
        c1 = (self.workspace / "docs/architecture/c1-context.md").read_text(encoding="utf-8")
        c2 = (self.workspace / "docs/architecture/c2-containers.md").read_text(encoding="utf-8")
        self.assertIn('p_grower(["Grower"])', c1)
        self.assertIn('s_orchard_freight -->|"Polls truck temperature"| x_reefertrack', c1)
        self.assertNotIn("Booking API", c1.split("```")[1], "containers collapse into the system at C1")
        self.assertIn('subgraph s_orchard_freight["Orchard Freight"]', c2)
        self.assertIn('c_booking_api["Booking API (Go)"]', c2)
        self.assertIn("https://github.com/orchard-freight/orchard-api/blob/HEAD/docs/architecture/c3/", c2)
        arch = (self.workspace / "docs/architecture/README.md").read_text(encoding="utf-8")
        for env_name in ("staging", "production"):
            self.assertIn(f"https://github.com/orchard-freight/orchard-infra/blob/HEAD/docs/architecture/deployment/{env_name}.md", arch)
        self.assertIn("https://github.com/orchard-freight/orchard-infra/blob/HEAD/docs/inventory/README.md", arch)
        journey = (self.workspace / "docs/journeys/book-a-reefer.md").read_text(encoding="utf-8")
        self.assertIn("1. The portal validates the form", journey)
        self.assertIn("https://github.com/orchard-freight/orchard-web/blob/HEAD/docs/features/booking-form.md", journey)
        journeys = (self.workspace / "docs/journeys/README.md").read_text(encoding="utf-8")
        self.assertIn("- `orchard-web`: [`docs/features/`](https://github.com/orchard-freight/orchard-web/blob/HEAD/docs/features/)", journeys)
        self.assertIn("## Repo glossaries", (self.workspace / "GLOSSARY.md").read_text(encoding="utf-8"))
        ownership = (self.workspace / "docs/conventions/workspace-ownership.md").read_text(encoding="utf-8")
        self.assertIn("`docs/architecture/deployment/` in `orchard-infra`", ownership)
        self.assertIn("Check links with `make docs-links`.", ownership)
        self.assertIn("`orchard-xrepo`, `cold-chain`", ownership)


class SecondProjectTests(CreateCase):
    """Item 4: a different project produces only its own names, remotes, owners, environments, links, and diagrams."""

    def setUp(self):
        super().setUp()
        self.orchard = self.create(self.tmp / "orchard", ORCHARD_REPOS, orchard_facts(), "orchard-workspace")
        self.tide = self.create(self.tmp / "tidewater", TIDEWATER_REPOS, tidewater_facts(), "tide-workspace")

    @staticmethod
    def distinctive(facts: dict) -> set[str]:
        values = {facts["project"]["name"]}
        for repo in facts["repos"]:
            values |= {repo["id"], repo["owner"], repo["clone_url"].split(":")[-1].removesuffix(".git")}
        infra = facts["infrastructure"]
        values |= {env["name"] for env in infra["environments"]}
        values.add(facts["tracker"]["name"])
        values |= set(facts["tracker"]["labels"])
        for system in facts["systems"]:
            values.add(system["name"])
            for key in ("actors", "external_systems", "containers"):
                values |= {item["name"] for item in system[key]}
        values |= {journey["title"] for journey in facts["journeys"]}
        return {v for v in values if len(v) > 3}

    def test_no_values_leak_between_projects(self):
        for source, target, facts in ((self.orchard, self.tide, orchard_facts()), (self.tide, self.orchard, tidewater_facts())):
            text = "\n".join(generated_text(target).values()).casefold()
            for value in sorted(self.distinctive(facts)):
                self.assertNotIn(value.casefold(), text, f"{value!r} from {source.name} leaked into {target.name}")
            self.assert_no_placeholders(target)

    def test_second_project_uses_its_own_forge_links_branch_and_layout(self):
        agents = (self.tide / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("https://gitlab.com/tidewater-health/tide-platform/-/blob/trunk/.github/copilot-instructions.md", agents)
        self.assertIn("https://gitlab.com/tidewater-health/tide-platform/-/blob/trunk/docs/agents/README.md", agents)
        self.assertIn("Dr. Okafor's squad", agents)
        self.assertNotIn("### ", agents, "no areas recorded, so the map is one table")
        self.assertEqual(sum(1 for line in agents.splitlines() if line.startswith("| `tide-")), 2)
        self.assertIn("Jira issue links (blocks, relates to)", agents)
        self.assertIn("`tide-multi-repo`", agents)
        arch = (self.tide / "docs/architecture/README.md").read_text(encoding="utf-8")
        self.assertIn("eu-harbor: [`docs/deploy/eu-harbor.md`](https://gitlab.com/tidewater-health/tide-platform/-/blob/trunk/docs/deploy/eu-harbor.md)", arch)
        self.assertIn("docs/stacks/README.md", arch)
        c2 = (self.tide / "docs/architecture/c2-containers.md").read_text(encoding="utf-8")
        self.assertIn('c_records_service["Records Service (Kotlin)"]', c2)
        self.assertIn('c_records_service -->|"Sends discharge summaries"| x_hl7_gateway', c2)
        manifest = json.loads((self.tide / ".workspace/repos.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["workspace"], "tidewater-clinic-workspace")
        self.assertEqual(len(manifest["repos"]), 2)
        code, payload = self.resolve(self.tide)
        self.assertEqual(code, 0, payload)

    def test_journey_without_steps_or_evidence_is_marked_todo(self):
        code, report = self.scaffold("plan", self.tide)
        todos = {(t["path"], t["text"].split()[0]) for t in report["todos"]}
        self.assertEqual(todos, {("docs/journeys/reschedule-visit.md", "summarize"), ("docs/journeys/reschedule-visit.md", "walk"),
                                 ("docs/journeys/reschedule-visit.md", "link")})


class UnknownFactsTests(CreateCase):
    def test_unknown_facts_become_explicit_todos_and_known_absence_is_omitted(self):
        facts = {
            "schema": 1,
            "project": {"name": "Saltmarsh"},
            "repos": [{"id": "saltmarsh-core", "purpose": "Everything", "instructions": [], "path": "repos/saltmarsh-core"}],
        }
        workspace = self.tmp / "saltmarsh-ws"
        workspace.mkdir()
        code, report = self.scaffold("create", workspace, facts=facts)
        self.assertEqual(code, 0, report)
        self.assert_no_placeholders(workspace)
        texts = " ".join(t["text"] for t in report["todos"])
        for needle in ("project.summary", "record the owner", "facts: infrastructure", "facts: tracker", "facts: systems"):
            self.assertIn(needle, texts)
        for item in report["todos"]:
            line = (workspace / item["path"]).read_text(encoding="utf-8").splitlines()[item["line"] - 1]
            self.assertIn("TODO(workspace-repo): " + item["text"], line)
        owner = next(t for t in report["todos"] if t["path"] == "AGENTS.md" and "owner" in t["text"])
        self.assertEqual(owner["text"], "record the owner", "a TODO in a table cell is reported without the rest of the row")
        agents = (workspace / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("none in the repo", agents)
        self.assertIn("`saltmarsh-core`", agents)
        self.assertNotIn("](https://", agents, "no remote is known, so no published links are invented")
        self.assertIn("/repos/saltmarsh-core/", (workspace / ".gitignore").read_text(encoding="utf-8").splitlines())

        facts.update({"infrastructure": None, "tracker": None})
        facts["project"]["summary"] = "Tide-pool sensor network."
        facts["repos"][0]["owner"] = None
        code, report = self.scaffold("apply", workspace, facts=facts)
        self.assertEqual(code, 0, report)
        texts = " ".join(t["text"] for t in report["todos"])
        for gone in ("project.summary", "record the owner", "facts: infrastructure", "facts: tracker"):
            self.assertNotIn(gone, texts)
        agents = (workspace / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotIn("## Cross-repo work", agents, "a project without a tracker gets no tracker section")
        self.assertIn("unassigned", agents)

    def test_nested_checkout_stays_out_of_the_workspace_index(self):
        facts = {
            "schema": 1, "project": {"name": "Saltmarsh", "summary": "Sensors."}, "infrastructure": None, "tracker": None,
            "repos": [{"id": "saltmarsh-core", "purpose": "Everything", "instructions": ["AGENTS.md"], "path": "repos/saltmarsh-core"}],
        }
        workspace = make_repo(self.tmp / "saltmarsh-ws", {})
        code, report = self.scaffold("create", workspace, facts=facts)
        self.assertEqual(code, 0, report)
        make_repo(workspace / "repos" / "saltmarsh-core", {"AGENTS.md": "# core\n"})
        code, payload = self.resolve(workspace)
        self.assertEqual(code, 0, payload)
        self.commit(workspace)
        self.assertFalse([l for l in git(workspace, "ls-files", "-s").splitlines() if l.startswith("160000")])
        self.assertNotIn("repos/", git(workspace, "ls-files"))

    def test_invalid_facts_are_rejected_before_writing(self):
        cases = {
            "unknown container repo": lambda f: f["systems"][0]["containers"][0].update(repo="orchard-ghost"),
            "unknown relationship endpoint": lambda f: f["systems"][0]["relationships"][0].update(to="Nobody"),
            "absolute repo path": lambda f: f["repos"][0].update(path="/home/someone/orchard-api"),
            "layout escaping the workspace": lambda f: f.update(layout={"adr": "../elsewhere"}),
            "missing instructions": lambda f: f["repos"][0].pop("instructions"),
            "unknown infra repo": lambda f: f["infrastructure"].update(repo="orchard-ghost"),
            "absolute local clone url": lambda f: f["repos"][0].update(clone_url="/home/someone/src/orchard-api"),
            "file url clone url": lambda f: f["repos"][0].update(clone_url="file:///srv/git/orchard-api.git"),
            "home clone url": lambda f: f["repos"][0].update(clone_url="~/src/orchard-api"),
            "local workspace clone url": lambda f: f["workspace"].update(clone_url="/srv/git/orchard-workspace.git"),
            "unknown repo key": lambda f: f["repos"][0].update(local_path="/home/someone/orchard-api"),
            "unknown top-level key": lambda f: f.update(checkouts={"orchard-api": "/home/someone"}),
            "leftover skeleton todo": lambda f: f["project"].update(summary="TODO(workspace-repo): one or two sentences"),
        }
        for label, mutate in cases.items():
            with self.subTest(label):
                facts = orchard_facts()
                mutate(facts)
                workspace = self.tmp / re.sub(r"\W+", "-", label)
                workspace.mkdir()
                code, report = self.scaffold("create", workspace, facts=facts)
                self.assertEqual(code, 2, report)
                self.assertIn("invalid facts", report["error"])
                self.assertEqual(list(workspace.iterdir()), [])

    def test_rejections_name_the_fix(self):
        facts = orchard_facts()
        facts["repos"][0]["clone_url"] = "/home/someone/src/orchard-api"
        facts["repos"][1]["checkout"] = "../orchard-web"
        facts["project"]["summary"] = "TODO(workspace-repo): one or two sentences"
        code, report = self.scaffold("create", self.tmp / "never-made", facts=facts)
        self.assertEqual(code, 2, report)
        self.assertIn("project.summary still hold", report["error"])
        facts["project"]["summary"] = "Real summary."
        code, report = self.scaffold("create", self.tmp / "never-made", facts=facts)
        self.assertIn("override orchard-api PATH", report["error"])
        self.assertIn("unknown key(s) checkout", report["error"])
        self.assertFalse((self.tmp / "never-made").exists(), "a rejected create leaves no folder behind")

    def test_fact_text_with_braces_is_not_an_unfilled_slot(self):
        facts = orchard_facts()
        facts["repos"][1]["purpose"] = "Grower web app rendered from {{handlebars}} partials"
        workspace = self.tmp / "braces"
        code, report = self.scaffold("create", workspace, facts=facts)
        self.assertEqual(code, 0, report)
        self.assertIn("{{handlebars}} partials", (workspace / "AGENTS.md").read_text(encoding="utf-8"))

    def test_environment_without_a_doc_is_a_todo_not_an_invented_path(self):
        root = build_project(self.tmp / "orchard", ORCHARD_REPOS)
        facts = orchard_facts()
        del facts["infrastructure"]["environments"][0]["doc"]
        code, report = self.scaffold("create", root / "orchard-workspace", facts=facts)
        self.assertEqual(code, 0, report)
        arch = (root / "orchard-workspace" / "docs/architecture/README.md").read_text(encoding="utf-8")
        self.assertIn("- Staging: TODO(workspace-repo): record the path of this environment's deployment doc", arch)
        self.assertNotIn("deployment/staging.md", arch)
        self.assertIn("docs/architecture/README.md", {t["path"] for t in report["todos"]})

    def test_links_to_docs_missing_from_a_checkout_are_advisories(self):
        root = build_project(self.tmp / "orchard", ORCHARD_REPOS)
        code, report = self.scaffold("create", root / "orchard-workspace", facts=orchard_facts())
        self.assertEqual(code, 0, report)
        self.assertFalse([a for a in report["advisories"] if "is not in the" in a], "every linked doc exists")
        facts = orchard_facts()
        facts["journeys"][0]["features"][0]["doc"] = "docs/features/booking-wizard.md"
        facts["infrastructure"]["environments"][1]["doc"] = "docs/deploy/prod.md"
        code, report = self.scaffold("plan", root / "orchard-workspace", facts=facts)
        advisories = "\n".join(report["advisories"])
        self.assertIn("feature 'Booking form' links `docs/features/booking-wizard.md`, which is not in the `orchard-web` checkout", advisories)
        self.assertIn("environment 'Production' links `docs/deploy/prod.md`, which is not in the `orchard-infra` checkout", advisories)

    def test_several_system_boundaries_get_clearly_named_pairs(self):
        facts = orchard_facts()
        second = json.loads(json.dumps(facts["systems"][0]))
        second.update(id="telemetry", name="Orchard Telemetry", relationships=[])
        facts["systems"][0]["id"] = "booking"
        facts["systems"].append(second)
        workspace = self.tmp / "multi"
        workspace.mkdir()
        code, report = self.scaffold("create", workspace, facts=facts)
        self.assertEqual(code, 0, report)
        names = sorted(p.name for p in (workspace / "docs/architecture").iterdir())
        self.assertEqual(names, ["README.md", "c1-booking-context.md", "c1-telemetry-context.md",
                                 "c2-booking-containers.md", "c2-telemetry-containers.md"])


class FreshCloneTests(CreateCase):
    """The package works with a clean workspace clone and no repo-local scripts."""

    def test_packaged_resolver_works_from_workspace_or_elsewhere(self):
        root = self.tmp / "orchard"
        workspace = self.create(root, ORCHARD_REPOS, orchard_facts(), "orchard-workspace")
        relocated = self.tmp / "my checkouts" / "orchard web"
        relocated.parent.mkdir()
        (root / "orchard-web").rename(relocated)
        code, _ = self.resolve(workspace, "override", "orchard-web", str(relocated))
        self.assertEqual(code, 0)
        self.assert_portable(workspace)
        self.commit(workspace)

        fresh = root / "orchard-workspace-fresh"
        git(root, "clone", "-q", str(workspace), str(fresh))
        self.assertFalse((fresh / ".workspace/local.json").exists())
        self.assertFalse((fresh / "scripts").exists())
        self.assertNotIn("setup-workspace.py", git(fresh, "ls-files"))

        local_run = run_script(RESOLVER, "--json", cwd=fresh)
        packaged_run = run_script(RESOLVER, "--workspace", str(fresh), "--json", cwd=self.tmp)
        self.assertEqual(local_run.stdout, packaged_run.stdout)
        self.assertEqual(local_run.returncode, packaged_run.returncode)
        payload = json.loads(packaged_run.stdout)
        self.assertEqual(self.by_id(payload)["orchard-api"]["status"], "resolved")
        self.assertEqual(self.by_id(payload)["orchard-web"]["status"], "missing")
        self.assertEqual(packaged_run.returncode, 1)

        fixed = run_script(RESOLVER, "--workspace", str(fresh), "override", "orchard-web", str(relocated), cwd=self.tmp)
        self.assertEqual(fixed.returncode, 0, fixed.stdout + fixed.stderr)
        self.assertEqual(git(fresh, "status", "--porcelain"), "")
        plan = run_script(SCAFFOLD, "plan", "--workspace", str(fresh), "--json")
        self.assertEqual(plan.returncode, 0, plan.stdout + plan.stderr)
        self.assertEqual({a["action"] for a in json.loads(plan.stdout)["actions"]}, {"unchanged"})

    def test_isolated_clone_reports_missing_repos_without_adding_scripts(self):
        root = self.tmp / "tidewater"
        workspace = self.create(root, TIDEWATER_REPOS, tidewater_facts(), "tide-workspace")
        self.commit(workspace)
        isolated = self.tmp / "isolated"
        isolated.mkdir()
        fresh = isolated / "tide-workspace"
        git(isolated, "clone", "-q", str(workspace), str(fresh))
        before = tree_bytes(fresh)
        completed = run_script(RESOLVER, "--workspace", str(fresh), "--json", cwd=self.tmp)
        self.assertEqual(completed.returncode, 1, completed.stderr)
        self.assertEqual({e["status"] for e in json.loads(completed.stdout)["repos"]}, {"missing"})
        self.assertEqual(tree_bytes(fresh), before)
        self.assertFalse((fresh / "scripts").exists())

    def test_portable_defaults_local_personalization_and_later_shared_update(self):
        """A contributor uses Git and JSON alone; only shared upkeep calls the skill."""
        source_root = self.tmp / "original machine"
        workspace = self.create(source_root, ORCHARD_REPOS, orchard_facts(), "orchard-workspace")
        self.commit(workspace)

        machine = self.tmp / "another machine"
        machine.mkdir()
        fresh = machine / "workspace"
        git(machine, "clone", "-q", str(workspace), str(fresh))
        manifest = json.loads((fresh / ".workspace/repos.json").read_text())
        for repo in manifest["repos"]:
            checkout = (fresh / repo["path"]).resolve()
            git(machine, "clone", "-q", str(source_root / repo["id"]), str(checkout))
            git(checkout, "remote", "set-url", "origin", repo["clone_url"])

        def validate_from_docs():
            # Follow the generated instructions without importing or running skill tools.
            shared = json.loads((fresh / ".workspace/repos.json").read_text())
            local_file = fresh / ".workspace/local.json"
            overrides = json.loads(local_file.read_text())["repos"] if local_file.exists() else {}
            paths = {}
            for repo in shared["repos"]:
                selected = Path(overrides.get(repo["id"], {}).get("path", repo["path"])).expanduser()
                selected = (fresh / selected).resolve()
                self.assertEqual(Path(git(selected, "rev-parse", "--show-toplevel")).resolve(), selected)
                self.assertEqual(git(selected, "remote", "get-url", "origin"), repo["clone_url"])
                paths[repo["id"]] = selected
            return paths

        default_paths = validate_from_docs()
        self.assertFalse((fresh / ".workspace/local.json").exists())
        shared_before = tree_bytes(fresh)
        personal = self.tmp / "personal checkouts" / "web worktree"
        git(default_paths["orchard-web"], "worktree", "add", "-q", "-b", "personal-work", str(personal))
        local_file = fresh / ".workspace/local.json"
        local_file.write_text(json.dumps({"schema": 1, "repos": {"orchard-web": {"path": str(personal)}}}) + "\n")
        self.assertEqual(validate_from_docs()["orchard-web"], personal)
        self.assertEqual(git(fresh, "check-ignore", ".workspace/local.json"), ".workspace/local.json")
        self.assertEqual(git(fresh, "status", "--porcelain"), "")
        self.assertEqual({p: data for p, data in tree_bytes(fresh).items() if p != ".workspace/local.json"}, shared_before)
        local_before = local_file.read_bytes()

        facts = orchard_facts()
        new_repo = {"id": "orchard-mobile", "purpose": "Driver app", "instructions": ["AGENTS.md"],
                    "clone_url": "https://github.com/orchard-freight/orchard-mobile", "owner": "Driver team", "area": "Frontend"}
        facts["repos"].append(new_repo)
        make_repo(machine / "orchard-mobile", {"AGENTS.md": "# Driver app\n"}, {"origin": new_repo["clone_url"]})
        code, report = self.scaffold("apply", fresh, facts=facts)
        self.assertEqual(code, 0, report)
        self.assertEqual(local_file.read_bytes(), local_before)
        self.assertEqual(validate_from_docs()["orchard-web"], personal)
        self.assertEqual(validate_from_docs()["orchard-mobile"], machine / "orchard-mobile")
        updated = json.loads((fresh / ".workspace/repos.json").read_text())
        self.assertEqual(updated["repos"][:3], manifest["repos"])
        self.assertEqual(updated["repos"][-1]["path"], "../orchard-mobile")
        self.assertFalse((fresh / "scripts").exists())
        self.assert_portable(fresh)
        self.commit(fresh)
        self.assertNotIn(".workspace/local.json", git(fresh, "ls-files"))

        # The next contributor receives only defaults, never this machine's worktree.
        next_clone = machine / "next-workspace"
        git(machine, "clone", "-q", str(fresh), str(next_clone))
        self.assertFalse((next_clone / ".workspace/local.json").exists())
        next_manifest = json.loads((next_clone / ".workspace/repos.json").read_text())
        for repo in next_manifest["repos"]:
            self.assertTrue((next_clone / repo["path"]).resolve().is_dir())
        self.assertNotIn(str(personal), (next_clone / "AGENTS.md").read_text())
