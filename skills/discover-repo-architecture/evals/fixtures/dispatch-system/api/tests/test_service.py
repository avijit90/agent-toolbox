import unittest
from unittest.mock import patch
import service


class InputTests(unittest.TestCase):
    def test_both_entry_points_reject_blank_ids_before_side_effects(self):
        for invalid in ("", "  ", None):
            with self.subTest(invalid=invalid), patch("service.sqlite3.connect") as connect:
                with self.assertRaises(ValueError):
                    service.schedule(invalid, lambda payload: self.fail("published invalid input"))
                with self.assertRaises(ValueError):
                    service.status(invalid, "unused")
                connect.assert_not_called()
