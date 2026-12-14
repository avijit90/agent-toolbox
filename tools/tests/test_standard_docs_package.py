"""Exercise each shipped plugin after extraction, independent of a toolbox checkout."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist/standard-docs"


class StandardDocsPackageTests(unittest.TestCase):
    def test_distributions(self):
        subprocess.run([sys.executable, str(ROOT / "tools/package_standard_docs.py"), "--check"], check=True)
        for host in ("portable", "claude", "codex"):
            with self.subTest(host=host), TemporaryDirectory() as scratch:
                name = f"standard-docs-{host}"
                base = Path(scratch) / name
                with ZipFile(DIST / f"{name}.zip") as package:
                    package.extractall(scratch)
                plugin = base
                if host != "portable":
                    catalog_path = ".agents/plugins/marketplace.json" if host == "codex" else ".claude-plugin/marketplace.json"
                    catalog = json.loads((base / catalog_path).read_text())
                    source = catalog["plugins"][0]["source"]
                    plugin = base / (source["path"] if host == "codex" else source)
                    self.assertEqual(catalog["name"], "standard-docs-offline")
                    manifest = plugin / f".{host}-plugin/plugin.json"
                    self.assertEqual(json.loads(manifest.read_text())["name"], "standard-docs")
                skill = plugin / "skills/standard-docs/SKILL.md"
                self.assertTrue(skill.is_file())
                self.assertIn("name: standard-docs\n", skill.read_text())
                self.assertFalse((plugin / "workflows").exists(), "no workflow component type")
                self.assertEqual(sorted(p.name for p in (plugin / "skills").iterdir()), ["standard-docs"])
                workflow = skill  # prepare.py and check_pages.py ship beside the single entry skill
                # Catch a future HTTP-based downloader even on CI hosts with internet access.
                guard = Path(scratch) / "sitecustomize.py"
                guard.write_text("import sys\ndef offline(event, args):\n"
                                 "    if event.startswith('socket.'):\n"
                                 "        raise RuntimeError('Offline package opened a socket')\n"
                                 "sys.addaudithook(offline)\n")
                env = dict(os.environ, PATH="", PYTHONPATH=scratch, PYTHONDONTWRITEBYTECODE="1")
                command = [sys.executable, str(workflow.with_name("prepare.py"))]
                result = subprocess.run(command, cwd=scratch, env=env, check=True, text=True, capture_output=True)
                entries = [Path(line) for line in result.stdout.splitlines()]
                self.assertEqual(len(entries), 10)
                self.assertTrue(all(p.is_file() for p in entries))
                if host == "codex":
                    self.assertEqual(list(plugin.rglob("SKILL.md")), [skill])
                else:
                    self.assertTrue(all(p.is_relative_to(plugin.resolve()) for p in entries))
                checker = workflow.with_name("check_pages.py")
                readme = Path(scratch) / "README.md"
                readme.write_text("# Sample\n## Quick start\n## Find an answer\n## Working locally\n")
                subprocess.run([sys.executable, str(checker), "readme=README.md"], cwd=scratch,
                               env=env, check=True, capture_output=True)
                if host == "codex":
                    archive_path = workflow.with_name("upstream.zip")
                    with ZipFile(archive_path) as archive:
                        contents = {name: archive.read(name) for name in archive.namelist()}
                    contents[next(iter(contents))] = b"corrupt"
                    with ZipFile(archive_path, "w") as archive:
                        for name, content in contents.items():
                            archive.writestr(name, content)
                else:
                    entries[0].write_text("corrupt entry")
                failure = subprocess.run(command, cwd=scratch, env=env, text=True, capture_output=True)
                self.assertNotEqual(failure.returncode, 0)
                self.assertIn("checksum mismatch", failure.stderr)


if __name__ == "__main__":
    unittest.main()
