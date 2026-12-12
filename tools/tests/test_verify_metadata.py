"""Dependency metadata is parsed independently of Markdown agent bodies."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('catalog_verify_metadata', Path(__file__).resolve().parents[1] / 'verify.py')
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


class MetadataTests(unittest.TestCase):
    def test_agent_frontmatter_and_yaml_manifest_dependency_lists(self):
        metadata = 'name: workspace-creator\ndepends_on:\n  - components/workflows/workspace-lifecycle\n'
        for markdown in (False, True):
            text = '---\n' + metadata + '---\n\n# Body\n\ndepends_on: not-a-dependency\n' if markdown else metadata
            for fallback in (False, True):
                with self.subTest(markdown=markdown, fallback=fallback), tempfile.TemporaryDirectory() as directory:
                    path = Path(directory) / ('agent.md' if markdown else 'plugin.yaml')
                    path.write_text(text)
                    if fallback:
                        with patch.dict(sys.modules, {'yaml': None}):
                            actual = verify.parse_simple_yaml(path)
                    else:
                        actual = verify.parse_simple_yaml(path)
                    self.assertEqual(actual['name'], 'workspace-creator')
                    self.assertEqual(actual['depends_on'], ['components/workflows/workspace-lifecycle'])
