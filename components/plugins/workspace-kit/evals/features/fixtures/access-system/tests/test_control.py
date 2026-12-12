"""CLI formatting coverage with a mocked directory, not persistence proof."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

path = Path(__file__).resolve().parents[1] / "admin-cli" / "control.py"
spec = importlib.util.spec_from_file_location("access_control", path)
control = importlib.util.module_from_spec(spec)
spec.loader.exec_module(control)


class ControlTests(unittest.TestCase):
    def test_invite_response(self):
        with patch.object(control, "Directory") as directory:
            directory.return_value.invite.return_value = ["replacement@example.test"]
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                status = control.main(["--db", "not-used.json", "invite", "replacement@example.test"])
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(output.getvalue()), {"administrators": ["replacement@example.test"]})


if __name__ == "__main__":
    unittest.main()
