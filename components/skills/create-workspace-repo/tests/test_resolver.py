"""Checkout resolver behavior against temporary Git fixtures (verification item 2).

Covers sibling defaults, overrides for relocated checkouts and worktrees,
paths with spaces, missing checkouts, stale overrides, identity mismatches,
SSH/HTTPS equivalence, forks, repos without a remote, override persistence,
explicit cloning, branch safety, and the exit-code contract.
"""

from __future__ import annotations

import importlib.util
import json
import re
import shlex
import stat
import subprocess
import unittest
from pathlib import Path

from workspace_fixtures import RESOLVER, TempCase, git, make_repo, run_script

spec = importlib.util.spec_from_file_location("setup_workspace", RESOLVER)
resolver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(resolver)


class NormalizeRemoteTests(unittest.TestCase):
    def test_equivalent_transports_share_one_identity(self):
        same = [
            "git@github.com:Kelp-Labs/kelp-api.git",
            "git@github.com:kelp-labs/kelp-api",
            "ssh://git@github.com/kelp-labs/kelp-api.git",
            "ssh://git@github.com:22/kelp-labs/kelp-api",
            "https://github.com/kelp-labs/kelp-api",
            "https://github.com/kelp-labs/kelp-api.git",
            "https://token@github.com/kelp-labs/kelp-api/",
            "http://github.com/kelp-labs/kelp-api.git",
            "git://github.com/kelp-labs/kelp-api.git",
        ]
        identities = {resolver.normalize_remote(url) for url in same}
        self.assertEqual(identities, {"github.com/kelp-labs/kelp-api"})

    def test_azure_devops_ssh_and_https_match(self):
        self.assertEqual(
            resolver.normalize_remote("git@ssh.dev.azure.com:v3/kelp/ops/kelp-api"),
            resolver.normalize_remote("https://kelp@dev.azure.com/kelp/ops/_git/kelp-api"),
        )

    def test_different_repos_and_hosts_differ(self):
        base = resolver.normalize_remote("git@github.com:kelp-labs/kelp-api.git")
        self.assertNotEqual(base, resolver.normalize_remote("git@github.com:kelp-labs/kelp-web.git"))
        self.assertNotEqual(base, resolver.normalize_remote("git@gitlab.com:kelp-labs/kelp-api.git"))
        self.assertNotEqual(base, resolver.normalize_remote("git@github.com:other-org/kelp-api.git"))

    def test_path_case_is_kept_except_on_case_insensitive_forges(self):
        self.assertNotEqual(resolver.normalize_remote("git@git.kelp.example:Team/App.git"),
                            resolver.normalize_remote("git@git.kelp.example:team/app.git"))
        self.assertEqual(resolver.normalize_remote("git@GIT.Kelp.Example:Team/App.git"),
                         resolver.normalize_remote("https://git.kelp.example/Team/App"))
        for host in ("github.com", "gitlab.com", "bitbucket.org"):
            self.assertEqual(resolver.normalize_remote(f"git@{host}:Kelp/App.git"), resolver.normalize_remote(f"https://{host}/kelp/app"))
        self.assertNotEqual(resolver.normalize_remote("/srv/src/App"), resolver.normalize_remote("/srv/src/app"))

    def test_ports_count_within_one_scheme_only(self):
        same = resolver.same_remote
        self.assertFalse(same("https://git.kelp.example:8443/kelp/api", None, "https://git.kelp.example/kelp/api", None))
        self.assertTrue(same("https://git.kelp.example:443/kelp/api", None, "https://git.kelp.example/kelp/api", None))
        self.assertFalse(same("ssh://git@git.kelp.example:2222/kelp/api", None, "ssh://git@git.kelp.example:2200/kelp/api", None))
        self.assertTrue(same("ssh://git@git.kelp.example:2222/kelp/api", None, "https://git.kelp.example/kelp/api", None))
        self.assertTrue(same("http://github.com/kelp-labs/kelp-api", None, "https://github.com/kelp-labs/kelp-api", None))

    def test_ipv6_hosts_and_query_strings(self):
        self.assertEqual(resolver.normalize_remote("git@[fd00::1]:kelp/api.git"), "[fd00::1]/kelp/api")
        self.assertEqual(resolver.normalize_remote("ssh://git@[fd00::1]:2222/kelp/api"), "[fd00::1]/kelp/api")
        self.assertEqual(resolver.normalize_remote("https://git.kelp.example/kelp/api.git?ref=main#readme"), "git.kelp.example/kelp/api")

    def test_local_paths_resolve_from_base(self):
        base = Path("/srv/git")
        self.assertEqual(
            resolver.normalize_remote("../git/kelp.git", Path("/srv/work")),
            resolver.normalize_remote("file:///srv/git/kelp", base),
        )


class ResolverCase(TempCase):
    """A workspace with three sibling repos: one HTTPS-recorded, one SSH, one without a remote."""

    def setUp(self):
        super().setUp()
        self.project = self.tmp / "kelp project"
        self.api = make_repo(self.project / "kelp-api", {"AGENTS.md": "# api\n"}, {"origin": "git@github.com:kelp-labs/kelp-api.git"})
        self.web = make_repo(self.project / "kelp-web", {"AGENTS.md": "# web\n", "CLAUDE.md": "@AGENTS.md\n"},
                             {"origin": "https://github.com/kelp-labs/kelp-web.git"})
        self.tools = make_repo(self.project / "kelp-tools", {"README.md": "# tools\n"})
        self.workspace = make_repo(self.project / "kelp-workspace", {"README.md": "# ws\n"})
        self.manifest = {
            "schema": 1,
            "workspace": "kelp-workspace",
            "repos": [
                {"id": "kelp-api", "purpose": "API", "clone_url": "https://github.com/kelp-labs/kelp-api",
                 "path": "../kelp-api", "instructions": ["AGENTS.md"]},
                {"id": "kelp-web", "purpose": "Web", "clone_url": "git@github.com:kelp-labs/kelp-web.git",
                 "path": "../kelp-web", "instructions": ["AGENTS.md", "CLAUDE.md"]},
                {"id": "kelp-tools", "purpose": "Local tooling without a shared remote",
                 "path": "../kelp-tools", "instructions": []},
            ],
        }
        self.write_manifest()

    def write_manifest(self):
        (self.workspace / ".workspace").mkdir(exist_ok=True)
        (self.workspace / ".workspace/repos.json").write_text(json.dumps(self.manifest, indent=2) + "\n", encoding="utf-8")

    def local(self) -> dict:
        return json.loads((self.workspace / ".workspace/local.json").read_text(encoding="utf-8"))


class DefaultResolutionTests(ResolverCase):
    def test_sibling_defaults_resolve_across_ssh_and_https(self):
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 0, payload)
        repos = self.by_id(payload)
        self.assertEqual({r["status"] for r in repos.values()}, {"resolved"})
        self.assertEqual(repos["kelp-api"]["identity"], "remote origin")
        self.assertEqual(repos["kelp-api"]["source"], "default")
        self.assertEqual(Path(repos["kelp-api"]["path"]), (self.project / "kelp-api"))
        self.assertEqual(repos["kelp-web"]["instructions"], {"present": ["AGENTS.md", "CLAUDE.md"], "missing": []})
        self.assertIn("git root", repos["kelp-tools"]["identity"])
        self.assertEqual(payload["summary"]["resolved"], 3)

    def test_output_is_stable_on_rerun_and_text_mode_works(self):
        first = run_script(RESOLVER, "--workspace", str(self.workspace))
        second = run_script(RESOLVER, "--workspace", str(self.workspace))
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.assertIn("summary: 3 resolved", first.stdout)
        json_a = run_script(RESOLVER, "--workspace", str(self.workspace), "--json").stdout
        json_b = run_script(RESOLVER, "status", "--workspace", str(self.workspace), "--json").stdout
        self.assertEqual(json_a, json_b)

    def test_default_workspace_is_the_scripts_parent(self):
        scripts = self.workspace / "scripts"
        scripts.mkdir()
        copy = scripts / "setup-workspace.py"
        copy.write_bytes(RESOLVER.read_bytes())
        completed = run_script(copy, "--json", cwd=self.tmp)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertEqual(json.loads(completed.stdout)["workspace"], str(self.workspace))

    def test_fix_command_runs_packaged_resolver_for_explicit_workspace_from_elsewhere(self):
        package = self.tmp / "installed skills" / "workspace skill"
        package.mkdir(parents=True)
        packaged_script = package / "setup-workspace.py"
        packaged_script.write_bytes(RESOLVER.read_bytes())
        relocated = self.tmp / "relocated tools"
        self.tools.rename(relocated)
        completed = run_script(packaged_script, "--workspace", str(self.workspace), "--json", cwd=self.tmp)
        self.assertEqual(completed.returncode, 1, completed.stderr)
        fix = self.by_id(json.loads(completed.stdout))["kelp-tools"]["fix"]
        command = shlex.split(re.search(r"`([^`]+)`", fix).group(1))
        self.assertEqual(command[1:4], [str(packaged_script), "--workspace", str(self.workspace)])
        self.assertEqual(command[-1], "PATH")
        command[-1] = str(relocated)
        fixed = subprocess.run(command, cwd=self.tmp, capture_output=True, text=True)
        self.assertEqual(fixed.returncode, 0, fixed.stdout + fixed.stderr)
        self.assertEqual(self.local()["repos"]["kelp-tools"]["path"], str(relocated))
        self.assertFalse((self.workspace / "scripts").exists())

    def test_missing_checkout_exits_1_with_clone_hint(self):
        self.manifest["repos"].append({"id": "kelp-docs", "purpose": "Docs site", "clone_url": "git@github.com:kelp-labs/kelp-docs.git",
                                       "path": "../kelp-docs", "instructions": ["AGENTS.md"]})
        self.write_manifest()
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 1)
        docs = self.by_id(payload)["kelp-docs"]
        self.assertEqual(docs["status"], "missing")
        self.assertIsNone(docs["path"])
        self.assertIn("clone kelp-docs", docs["fix"])
        self.assertFalse((self.project / "kelp-docs").exists(), "status must never clone")

    def test_identity_mismatch_at_default_path_exits_3(self):
        git(self.web, "remote", "set-url", "origin", "git@github.com:someone-else/unrelated.git")
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 3)
        web = self.by_id(payload)["kelp-web"]
        self.assertEqual(web["status"], "identity-mismatch")
        self.assertIsNone(web["path"])
        self.assertIn("someone-else/unrelated", web["detail"])

    def test_checkout_without_remotes_mismatches_a_recorded_clone_url(self):
        git(self.api, "remote", "remove", "origin")
        code, payload = self.resolve(self.workspace, "--repo", "kelp-api")
        self.assertEqual(code, 3)
        self.assertIn("no remotes", self.by_id(payload)["kelp-api"]["detail"])

    def test_fork_with_matching_upstream_is_accepted(self):
        git(self.api, "remote", "set-url", "origin", "git@github.com:a-contributor/kelp-api.git")
        git(self.api, "remote", "add", "upstream", "https://github.com/kelp-labs/kelp-api.git")
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 0, payload)
        self.assertEqual(self.by_id(payload)["kelp-api"]["identity"], "remote upstream (fork)")

    def test_subdirectory_or_plain_directory_is_not_a_checkout(self):
        (self.project / "kelp-tools").rename(self.project / "kelp-tools-moved")
        (self.project / "kelp-tools").mkdir()
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 3)
        self.assertEqual(self.by_id(payload)["kelp-tools"]["status"], "not-a-checkout")
        self.manifest["repos"][2]["path"] = "../kelp-api/sub"
        (self.api / "sub").mkdir()
        self.write_manifest()
        code, payload = self.resolve(self.workspace, "--repo", "kelp-tools")
        self.assertEqual(code, 3)
        self.assertIn("not its root", self.by_id(payload)["kelp-tools"]["detail"])

    def test_root_commit_identity_for_repo_without_remote(self):
        root = git(self.tools, "rev-list", "--max-parents=0", "HEAD")
        self.manifest["repos"][2]["root_commit"] = root[:12]
        self.write_manifest()
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 0, payload)
        impostor = make_repo(self.tmp / "impostor tools", {"README.md": "# other\n"})
        code, payload = self.resolve(self.workspace, "override", "kelp-tools", str(impostor))
        self.assertEqual(code, 3)
        self.assertFalse(payload["action"]["recorded"])
        self.assertFalse((self.workspace / ".workspace/local.json").exists())

    def test_shallow_clone_without_the_root_commit_warns_instead_of_mismatching(self):
        (self.tools / "NOTES.md").write_text("second\n", encoding="utf-8")
        git(self.tools, "add", "-A")
        git(self.tools, "commit", "-q", "-m", "second")
        root = git(self.tools, "rev-list", "--max-parents=0", "HEAD")
        (self.project / "kelp-tools").rename(self.tmp / "kelp-tools-full")
        git(self.tmp, "clone", "-q", "--depth", "1", (self.tmp / "kelp-tools-full").as_uri(), str(self.project / "kelp-tools"))
        self.assertEqual(git(self.project / "kelp-tools", "rev-parse", "--is-shallow-repository"), "true")
        git(self.project / "kelp-tools", "remote", "remove", "origin")
        self.manifest["repos"][2]["root_commit"] = root[:12]
        self.write_manifest()
        code, payload = self.resolve(self.workspace, "--repo", "kelp-tools")
        self.assertEqual(code, 0, payload)
        self.assertIn("not checked (shallow clone)", self.by_id(payload)["kelp-tools"]["identity"])
        self.assertTrue(any("shallow clone" in w for w in payload["warnings"]))

    def test_insteadof_alias_matches_the_recorded_url(self):
        git(self.api, "config", "url.git@github.com:.insteadOf", "kelp-gh:")
        git(self.api, "remote", "set-url", "origin", "kelp-gh:kelp-labs/kelp-api.git")
        code, payload = self.resolve(self.workspace, "--repo", "kelp-api")
        self.assertEqual(code, 0, payload)
        self.assertEqual(self.by_id(payload)["kelp-api"]["identity"], "remote origin")

    def test_case_differing_repo_on_a_self_hosted_forge_is_a_mismatch(self):
        self.manifest["repos"][0]["clone_url"] = "git@git.kelp.example:Kelp/API.git"
        git(self.api, "remote", "set-url", "origin", "git@git.kelp.example:kelp/api.git")
        self.write_manifest()
        code, payload = self.resolve(self.workspace, "--repo", "kelp-api")
        self.assertEqual(code, 3, payload)
        self.assertEqual(self.by_id(payload)["kelp-api"]["status"], "identity-mismatch")

    def test_default_path_may_be_a_linked_worktree(self):
        (self.project / "kelp-web").rename(self.tmp / "kelp-web-main")
        git(self.tmp / "kelp-web-main", "worktree", "add", "-q", "-b", "feature/sign-in", str(self.project / "kelp-web"))
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 0, payload)
        web = self.by_id(payload)["kelp-web"]
        self.assertTrue(web["worktree"])
        self.assertEqual(web["branch"], "feature/sign-in")

    def test_never_changes_branches(self):
        git(self.api, "checkout", "-q", "-b", "wip/half-done")
        (self.api / "scratch.txt").write_text("uncommitted\n", encoding="utf-8")
        before = git(self.api, "status", "--porcelain", "--branch")
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 0)
        self.assertEqual(self.by_id(payload)["kelp-api"]["branch"], "wip/half-done")
        self.assertEqual(git(self.api, "status", "--porcelain", "--branch"), before)

    def test_missing_instruction_file_is_a_warning_not_a_failure(self):
        self.manifest["repos"][0]["instructions"] = ["AGENTS.md", "CONTRIBUTING.md"]
        self.write_manifest()
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 0)
        self.assertEqual(self.by_id(payload)["kelp-api"]["instructions"]["missing"], ["CONTRIBUTING.md"])
        self.assertTrue(any("CONTRIBUTING.md" in w for w in payload["warnings"]))

    def test_path_command_prints_only_the_path(self):
        completed = run_script(RESOLVER, "--workspace", str(self.workspace), "path", "kelp-web")
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stdout.strip(), str(self.project / "kelp-web"))
        (self.project / "kelp-web").rename(self.tmp / "gone")
        completed = run_script(RESOLVER, "--workspace", str(self.workspace), "path", "kelp-web")
        self.assertEqual(completed.returncode, 1)
        self.assertEqual(completed.stdout, "")


class InvalidInputTests(ResolverCase):
    def assert_usage_error(self, fragment: str):
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 2)
        self.assertIn(fragment, payload["error"])

    def test_absolute_manifest_path_is_rejected_as_unportable(self):
        self.manifest["repos"][0]["path"] = str(self.api)
        self.write_manifest()
        self.assert_usage_error("workspace-relative")

    def test_home_relative_manifest_path_is_rejected(self):
        self.manifest["repos"][0]["path"] = "~/src/kelp-api"
        self.write_manifest()
        self.assert_usage_error("workspace-relative")

    def test_duplicate_ids_are_rejected(self):
        self.manifest["repos"].append(dict(self.manifest["repos"][0]))
        self.write_manifest()
        self.assert_usage_error("duplicate repo id")

    def test_malformed_local_file_is_rejected(self):
        (self.workspace / ".workspace/local.json").write_text('{"repos": {"kelp-api": "/x"}}', encoding="utf-8")
        self.assert_usage_error(".workspace/local.json")

    def test_missing_manifest_and_unknown_ids(self):
        (self.workspace / ".workspace/repos.json").unlink()
        self.assert_usage_error("no .workspace/repos.json")
        self.write_manifest()
        code, payload = self.resolve(self.workspace, "--repo", "kelp-nope")
        self.assertEqual(code, 2)
        code, payload = self.resolve(self.workspace, "override", "kelp-nope", str(self.api))
        self.assertEqual(code, 2)


class OverrideTests(ResolverCase):
    def relocate(self, repo: str, new_name: str) -> Path:
        target = self.tmp / "elsewhere" / new_name
        target.parent.mkdir(parents=True, exist_ok=True)
        (self.project / repo).rename(target)
        return target

    def test_relocated_checkout_with_spaces_resolves_through_a_recorded_override(self):
        moved = self.relocate("kelp-api", "my kelp api copy")
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 1)
        code, payload = self.resolve(self.workspace, "override", "kelp-api", str(moved))
        self.assertEqual(code, 0, payload)
        self.assertTrue(payload["action"]["recorded"])
        api = self.by_id(payload)["kelp-api"]
        self.assertEqual((api["status"], api["source"], api["path"]), ("resolved", "override", str(moved)))
        self.assertEqual(self.local()["repos"]["kelp-api"]["path"], str(moved))
        manifest = json.loads((self.workspace / ".workspace/repos.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest, self.manifest, "the committed manifest must not change")
        self.assert_portable(self.workspace)

    def test_worktree_resolves_through_an_override(self):
        worktree = self.tmp / "worktrees" / "kelp web hotfix"
        git(self.web, "worktree", "add", "-q", "-b", "hotfix/login", str(worktree))
        code, payload = self.resolve(self.workspace, "override", "kelp-web", str(worktree))
        self.assertEqual(code, 0, payload)
        web = self.by_id(payload)["kelp-web"]
        self.assertTrue(web["worktree"])
        self.assertEqual(web["branch"], "hotfix/login")
        self.assertEqual(git(self.web, "rev-parse", "--abbrev-ref", "HEAD"), "main", "the main checkout keeps its branch")

    def test_overrides_are_preserved_when_another_is_recorded_or_removed(self):
        moved_api = self.relocate("kelp-api", "api")
        moved_web = self.relocate("kelp-web", "web")
        self.resolve(self.workspace, "override", "kelp-api", str(moved_api))
        local = self.local()
        local["repos"]["kelp-api"]["note"] = "kept on the fast disk"
        local["editor"] = "hand-added key"
        (self.workspace / ".workspace/local.json").write_text(json.dumps(local), encoding="utf-8")
        code, _ = self.resolve(self.workspace, "override", "kelp-web", str(moved_web))
        self.assertEqual(code, 0)
        local = self.local()
        self.assertEqual(local["repos"]["kelp-api"], {"path": str(moved_api), "note": "kept on the fast disk"})
        self.assertEqual(local["editor"], "hand-added key")
        self.assertEqual(local["repos"]["kelp-web"]["path"], str(moved_web))
        code, payload = self.resolve(self.workspace, "unset-override", "kelp-web")
        self.assertTrue(payload["action"]["removed"])
        self.assertEqual(set(self.local()["repos"]), {"kelp-api"})

    def test_override_file_is_untouched_by_status_reruns(self):
        moved = self.relocate("kelp-api", "api")
        self.resolve(self.workspace, "override", "kelp-api", str(moved))
        before = (self.workspace / ".workspace/local.json").read_bytes()
        for _ in range(2):
            self.resolve(self.workspace)
            run_script(RESOLVER, "--workspace", str(self.workspace))
        self.assertEqual((self.workspace / ".workspace/local.json").read_bytes(), before)

    def test_stale_override_is_reported_not_silently_bypassed(self):
        moved = self.relocate("kelp-api", "api")
        self.resolve(self.workspace, "override", "kelp-api", str(moved))
        moved.rename(self.tmp / "deleted-later")
        make_repo(self.project / "kelp-api", {"AGENTS.md": "# fresh\n"}, {"origin": "git@github.com:kelp-labs/kelp-api.git"})
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 3)
        api = self.by_id(payload)["kelp-api"]
        self.assertEqual((api["status"], api["source"], api["path"]), ("stale-override", "override", None))
        self.assertIn("unset-override kelp-api", api["fix"], "the fix names the resolvable default")
        self.assertIn("kelp-api", self.local()["repos"], "a stale override stays until corrected")

    def test_override_pointing_at_a_non_checkout_is_stale(self):
        plain = self.tmp / "plain dir"
        plain.mkdir()
        (self.workspace / ".workspace/local.json").write_text(
            json.dumps({"schema": 1, "repos": {"kelp-api": {"path": str(plain)}}}), encoding="utf-8")
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 3)
        self.assertEqual(self.by_id(payload)["kelp-api"]["status"], "stale-override")

    def test_override_to_wrong_repo_is_refused_and_existing_overrides_survive(self):
        moved = self.relocate("kelp-api", "api")
        self.resolve(self.workspace, "override", "kelp-api", str(moved))
        before = (self.workspace / ".workspace/local.json").read_bytes()
        code, payload = self.resolve(self.workspace, "override", "kelp-web", str(moved))
        self.assertEqual(code, 3)
        self.assertFalse(payload["action"]["recorded"])
        self.assertEqual((self.workspace / ".workspace/local.json").read_bytes(), before)

    def test_hand_written_mismatched_override_is_an_identity_mismatch(self):
        (self.workspace / ".workspace/local.json").write_text(
            json.dumps({"schema": 1, "repos": {"kelp-web": {"path": str(self.api)}}}), encoding="utf-8")
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 3)
        web = self.by_id(payload)["kelp-web"]
        self.assertEqual((web["status"], web["source"]), ("identity-mismatch", "override"))

    def test_repo_without_remote_resolves_through_an_explicit_local_path(self):
        moved = self.relocate("kelp-tools", "tools with spaces")
        code, payload = self.resolve(self.workspace)
        self.assertEqual(self.by_id(payload)["kelp-tools"]["status"], "missing")
        self.assertIn("no clone_url", self.by_id(payload)["kelp-tools"]["fix"])
        code, payload = self.resolve(self.workspace, "override", "kelp-tools", str(moved))
        self.assertEqual(code, 0, payload)
        self.assertEqual(self.by_id(payload)["kelp-tools"]["path"], str(moved))
        code, payload = self.resolve(self.workspace, "override", "kelp-tools", str(moved / "nested"))
        self.assertEqual(code, 3)

    def test_relative_override_in_local_file_resolves_from_workspace_root(self):
        moved = self.relocate("kelp-api", "api")
        rel = Path("..", "..", "elsewhere", "api")
        self.assertEqual((self.workspace / rel).resolve(), moved.resolve())
        (self.workspace / ".workspace/local.json").write_text(
            json.dumps({"schema": 1, "repos": {"kelp-api": {"path": str(rel)}}}), encoding="utf-8")
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 0, payload)

    def test_unset_override_of_an_unknown_repo_still_prints_json(self):
        (self.workspace / ".workspace/local.json").write_text(
            json.dumps({"schema": 1, "repos": {"kelp-ghost": {"path": "/nowhere"}}}), encoding="utf-8")
        code, payload = self.resolve(self.workspace, "unset-override", "kelp-ghost")
        self.assertEqual(code, 0)
        self.assertTrue(payload["action"]["removed"])
        self.assertEqual(self.local()["repos"], {})

    def test_override_writes_through_a_symlinked_local_file_and_keeps_its_mode(self):
        moved = self.relocate("kelp-api", "api")
        real = self.tmp / "dotfiles" / "kelp.local.json"
        real.parent.mkdir()
        real.write_text('{"schema": 1, "repos": {}}\n', encoding="utf-8")
        real.chmod(0o640)
        (self.workspace / ".workspace/local.json").symlink_to(real)
        code, payload = self.resolve(self.workspace, "override", "kelp-api", str(moved))
        self.assertEqual(code, 0, payload)
        self.assertTrue((self.workspace / ".workspace/local.json").is_symlink(), "the symlink is kept")
        self.assertEqual(json.loads(real.read_text(encoding="utf-8"))["repos"]["kelp-api"]["path"], str(moved))
        self.assertEqual(stat.S_IMODE(real.stat().st_mode), 0o640)

    def test_a_new_local_file_is_readable_like_any_other_file(self):
        moved = self.relocate("kelp-api", "api")
        self.resolve(self.workspace, "override", "kelp-api", str(moved))
        self.assertEqual(stat.S_IMODE((self.workspace / ".workspace/local.json").stat().st_mode), 0o644)

    def test_machine_specific_clone_url_in_the_manifest_is_flagged(self):
        self.manifest["repos"][0]["clone_url"] = "/home/someone/src/kelp-api.git"
        self.write_manifest()
        code, payload = self.resolve(self.workspace, "--repo", "kelp-tools")
        self.assertEqual(code, 0)
        self.assertEqual(payload["warnings"], [])
        _, payload = self.resolve(self.workspace)
        self.assertTrue(any("kelp-api: clone_url /home/someone/src/kelp-api.git is a machine-specific local path" in w
                            for w in payload["warnings"]), payload["warnings"])

    def test_override_for_unknown_repo_is_ignored_with_a_warning(self):
        (self.workspace / ".workspace/local.json").write_text(
            json.dumps({"schema": 1, "repos": {"kelp-retired": {"path": "/nowhere"}}}), encoding="utf-8")
        code, payload = self.resolve(self.workspace)
        self.assertEqual(code, 0)
        self.assertTrue(any("kelp-retired" in w for w in payload["warnings"]))


class CloneTests(ResolverCase):
    def setUp(self):
        super().setUp()
        self.bare = self.tmp / "remotes" / "kelp-docs.git"
        seed = make_repo(self.tmp / "seed-docs", {"AGENTS.md": "# docs\n"})
        git(self.tmp, "clone", "-q", "--bare", str(seed), str(self.bare))
        self.manifest["repos"].append({"id": "kelp-docs", "purpose": "Docs", "clone_url": str(self.bare),
                                       "path": "../nested dir/kelp-docs", "instructions": ["AGENTS.md"]})
        self.write_manifest()

    def test_clone_only_on_request_and_only_missing_repos(self):
        code, _ = self.resolve(self.workspace)
        self.assertEqual(code, 1)
        api_head = git(self.api, "rev-parse", "HEAD")
        code, payload = self.resolve(self.workspace, "clone", "--missing")
        self.assertEqual(code, 0, payload)
        docs = self.by_id(payload)["kelp-docs"]
        self.assertEqual(docs["status"], "resolved")
        self.assertTrue((self.project / "nested dir" / "kelp-docs" / "AGENTS.md").is_file())
        self.assertEqual(git(self.api, "rev-parse", "HEAD"), api_head)
        code, payload = self.resolve(self.workspace, "clone", "kelp-docs")
        self.assertEqual(code, 0)
        self.assertIn("already present", payload["action"]["message"])

    def test_clone_refuses_to_replace_a_stale_override(self):
        (self.workspace / ".workspace/local.json").write_text(
            json.dumps({"schema": 1, "repos": {"kelp-docs": {"path": str(self.tmp / "vanished")}}}), encoding="utf-8")
        code, payload = self.resolve(self.workspace, "clone", "kelp-docs")
        self.assertEqual(code, 3)
        self.assertFalse((self.project / "nested dir" / "kelp-docs").exists())

    def test_failed_clone_reports_gits_fatal_line(self):
        (self.project / "remotes" / "kelp-gone.git").mkdir(parents=True)
        self.manifest["repos"][-1]["clone_url"] = (self.project / "remotes" / "kelp-gone.git").as_uri()
        self.write_manifest()
        code, payload = self.resolve(self.workspace, "clone", "kelp-docs")
        self.assertEqual(code, 3)
        message = payload["action"]["message"]
        self.assertIn("kelp-docs: git clone failed: fatal:", message)
        self.assertIn("kelp-gone.git", message)

    def test_clone_requires_a_selection(self):
        code, payload = self.resolve(self.workspace, "clone")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
