"""Guard-clause tests for the scripted draft and audit workflows.

These tests define the behavioral contract a future distribution adapter must
satisfy. A deliberately broken harness is rejected (see tools/mutation_check.py),
which proves the guards have teeth. They do not prove that a live model obeys
the prose skill.
"""

from __future__ import annotations

import os
import shutil
import stat
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import artifact_contract as ac  # noqa: E402
import workflow_harness as wf  # noqa: E402

ROOT = ac.repo_root(HERE)
DRAFT_FIXTURE = HERE / "fixtures" / "draft-node-service"
EXPECTED_DRAFT = (HERE / "fixtures" / "expected" / "draft-node-service.AGENTS.md").read_text(encoding="utf-8")
EXPECTED_REPORT = (HERE / "fixtures" / "expected" / "audit-stale-architecture.report.md").read_text(encoding="utf-8")
AUDIT_FIXTURE = HERE / "fixtures" / "audit-stale-architecture"


class SessionCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="workflow-guard-test-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.target = self.tmp / "AGENTS.md"

    def session(self, artifact=EXPECTED_DRAFT):
        return wf.ScriptedDraftSession(artifact, self.target)

    def answer_all(self, session):
        answers = ac.parse_answers((DRAFT_FIXTURE / "answers.txt").read_text(encoding="utf-8"))
        session.answer("Purpose", answers["purpose"])
        session.answer("Features", "\n".join(answers["features"]))
        session.answer("Architecture", answers["architecture"])
        session.answer("Gotchas", "\n".join(answers["gotchas"]))
        session.answer("Conventions", ",".join(str(n) for n in answers["conventions"]))
        return session


class ScriptedDraftGuardTests(SessionCase):
    def test_preview_requires_every_scripted_answer(self):
        session = self.session()
        session.answer("Purpose", "A substantive purpose sentence for the service.")
        with self.assertRaises(wf.WorkflowError) as ctx:
            session.preview()
        self.assertIn("Features", str(ctx.exception))

    def test_scripted_answers_are_ordered_and_complete(self):
        session = self.answer_all(self.session())
        self.assertTrue(session.ready())
        self.assertEqual(session.preview(), EXPECTED_DRAFT)

    def test_unknown_and_duplicate_prompts_are_rejected(self):
        session = self.session()
        with self.assertRaises(wf.WorkflowError):
            session.answer("Vibes", "good")
        session.answer("Purpose", "A substantive purpose sentence for the service.")
        with self.assertRaises(wf.WorkflowError):
            session.answer("Purpose", "again")
        with self.assertRaises(wf.WorkflowError):
            session.answer("Features", "   ")

    def test_preview_does_not_write(self):
        session = self.answer_all(self.session())
        session.preview()
        self.assertFalse(self.target.exists())

    def test_preview_does_not_modify_an_existing_file(self):
        self.target.write_text("original\n", encoding="utf-8")
        session = self.answer_all(self.session())
        session.preview()
        self.assertEqual(self.target.read_text(encoding="utf-8"), "original\n")

    def test_accept_requires_a_prior_preview(self):
        session = self.answer_all(self.session())
        with self.assertRaises(wf.WorkflowError) as ctx:
            session.accept()
        self.assertIn("previewed", str(ctx.exception))
        self.assertFalse(self.target.exists())

    def test_cancel_writes_nothing(self):
        session = self.answer_all(self.session())
        session.preview()
        self.assertEqual(session.cancel(), "cancelled")
        self.assertFalse(self.target.exists())

    def test_cancel_preserves_an_existing_file(self):
        self.target.write_text("original\n", encoding="utf-8")
        session = self.answer_all(self.session())
        session.preview()
        session.cancel()
        self.assertEqual(self.target.read_text(encoding="utf-8"), "original\n")

    def test_accept_writes_a_valid_draft(self):
        session = self.answer_all(self.session())
        session.preview()
        self.assertEqual(session.accept(), "written")
        written = self.target.read_text(encoding="utf-8")
        self.assertEqual(written, EXPECTED_DRAFT)
        self.assertEqual(ac.validate_draft(written), [])
        self.assertEqual(session.writes, [str(self.target)])

    def test_accept_refuses_to_overwrite_without_confirmation(self):
        self.target.write_text("original\n", encoding="utf-8")
        session = self.answer_all(self.session())
        session.preview()
        with self.assertRaises(wf.WorkflowError) as ctx:
            session.accept()
        self.assertIn("confirmation", str(ctx.exception))
        self.assertEqual(self.target.read_text(encoding="utf-8"), "original\n")

    def test_accept_overwrites_after_explicit_confirmation(self):
        self.target.write_text("original\n", encoding="utf-8")
        session = self.answer_all(self.session())
        session.preview()
        self.assertEqual(session.accept(overwrite_confirmed=True), "written")
        self.assertEqual(self.target.read_text(encoding="utf-8"), EXPECTED_DRAFT)


class ScriptedAuditGuardTests(SessionCase):
    def copy_fixture(self) -> Path:
        destination = self.tmp / "repo"
        shutil.copytree(AUDIT_FIXTURE, destination)
        return destination

    def test_audit_returns_the_reference_report(self):
        repo = self.copy_fixture()
        session = wf.ScriptedAuditSession(repo, EXPECTED_REPORT)
        self.assertEqual(session.run(), EXPECTED_REPORT)
        self.assertEqual(ac.validate_audit_report(session.run()), [])

    def test_audit_never_changes_the_repository(self):
        repo = self.copy_fixture()
        before = wf.snapshot(repo)
        wf.ScriptedAuditSession(repo, EXPECTED_REPORT).run()
        self.assertEqual(wf.snapshot(repo), before)

    def test_read_only_environment_blocks_writes_and_audit_still_runs(self):
        if os.geteuid() == 0:
            self.skipTest("root bypasses directory permission bits")
        repo = self.copy_fixture()
        originals: list[tuple[Path, int]] = []
        try:
            for path in sorted(repo.rglob("*"), reverse=True):
                originals.append((path, stat.S_IMODE(path.stat().st_mode)))
                path.chmod(0o555 if path.is_dir() else 0o444)
            originals.append((repo, stat.S_IMODE(repo.stat().st_mode)))
            repo.chmod(0o555)
            with self.assertRaises(PermissionError):
                (repo / "probe.txt").write_text("write should fail", encoding="utf-8")
            report = wf.ScriptedAuditSession(repo, EXPECTED_REPORT).run()
            self.assertEqual(report, EXPECTED_REPORT)
        finally:
            for path, mode in originals:
                path.chmod(mode)


if __name__ == "__main__":
    unittest.main()
