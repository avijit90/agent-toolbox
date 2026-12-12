"""Prove discovery evals have real, readable evidence and a working boundary.

These checks exercise fixture behavior, not an agent's ability to discover it.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parent.parent
FIXTURE = SKILL / "evals/fixtures/dispatch-system"


class DiscoveryFixtures(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="architecture-discovery-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.system = self.root / "system"
        shutil.copytree(FIXTURE, self.system)
        self.env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        self.env.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull})
        for repo in ("api", "worker"):
            path = self.system / repo
            self.run_command(path, "git", "init", "-q", "-b", "main")
            self.run_command(path, "git", "add", "-A")
            self.run_command(path, "git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "initial fixture")
            # Pre-existing dirty and untracked content must also survive inspection.
            with (path / "README.md").open("a") as stream:
                stream.write("\nExisting contributor note.\n")
            (path / "personal-note.txt").write_text("untracked local note\n")

    def run_command(self, cwd, *args):
        result = subprocess.run(args, cwd=cwd, env=self.env, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def snapshot(self, repo):
        path = self.system / repo
        files = {file.relative_to(path).as_posix(): hashlib.sha256(file.read_bytes()).hexdigest()
                 for file in path.rglob("*") if file.is_file() and ".git" not in file.relative_to(path).parts}
        status = self.run_command(path, "git", "status", "--porcelain", "--untracked-files=all")
        revision = self.run_command(path, "git", "rev-parse", "HEAD")
        return files, status, revision

    def test_single_repo_has_enforced_convention_and_separate_rationale_evidence(self):
        before = self.snapshot("api")
        api = self.system / "api"
        workflow = (api / ".github/workflows/checks.yml").read_text()
        self.assertIn("python3 -B -m unittest discover -s tests -v", workflow)
        self.run_command(api, sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v")
        source = (api / "service.py").read_text()
        self.assertIn("sqlite3.connect", source)
        rationale = (api / "docs/adr/0001-async-dispatch.md").read_text()
        self.assertIn("request limit", rationale)
        self.assertNotIn("SQLite", rationale)
        self.assertEqual(self.snapshot("api"), before)

    def test_event_crosses_repo_boundary_and_source_worktrees_stay_unchanged(self):
        before = {repo: self.snapshot(repo) for repo in ("api", "worker")}
        output = self.root / "disposable-result.json"
        program = """
import json, sys
sys.path.insert(0, sys.argv[1])
import service
sys.path.insert(0, sys.argv[2])
import handler
events = []
assert service.schedule('job-1', events.append) == {'accepted': 'job-1'}
assert json.loads(events[0]) == {'type': 'dispatch.requested', 'job_id': 'job-1'}
service.schedule(' job-2 ', events.append)
assert json.loads(events[1])['job_id'] == ' job-2 ', 'source contradicts the README trimming claim'
assert handler.handle(events[0], sys.argv[3]) == {'job_id': 'job-1', 'state': 'delivered'}
try:
    service.schedule(' ', events.append)
except ValueError:
    pass
else:
    raise AssertionError('API should raise for blank IDs')
assert handler.handle(json.dumps({'type': 'dispatch.requested', 'job_id': ' '}), sys.argv[3]) == {'rejected': True}
"""
        self.run_command(self.root, sys.executable, "-B", "-c", program,
                         str(self.system / "api"), str(self.system / "worker"), str(output))
        self.assertEqual(json.loads(output.read_text()), {"job_id": "job-1", "state": "delivered"})
        self.run_command(self.system / "worker", sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v")
        self.assertFalse((self.system / "dashboard").exists())
        for repo in ("api", "worker"):
            self.assertEqual(self.snapshot(repo), before[repo])


if __name__ == "__main__":
    unittest.main()
