import json
import unittest
import handler


class InputTests(unittest.TestCase):
    def test_blank_ids_are_rejected_without_writing(self):
        for invalid in ("", "  ", None):
            with self.subTest(invalid=invalid):
                self.assertEqual(handler.handle(json.dumps({"type": "dispatch.requested", "job_id": invalid}), "unused"), {"rejected": True})
