"""Adversarial tests for the harness-neutral backend adapter contract.

The backend is an external executable. These tests cover the failure modes a
real adapter will eventually exhibit: non-zero exits, timeouts, malformed JSON,
missing fields, mis-typed usage, invalid UTF-8, missing style files, and
multi-turn session loss. They never call a live model.
"""

from __future__ import annotations

import json
import os
import shlex
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL))

from scripts.agent_backend import AgentBackendError, call_agent, style_details  # noqa: E402
from scripts import run_eval  # noqa: E402


class BackendTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="style-backend-test-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def backend(self, source: str, name: str = "backend.py") -> str:
        path = self.tmp / name
        path.write_text(textwrap.dedent(source), encoding="utf-8")
        return f"{shlex.quote(sys.executable)} {shlex.quote(str(path))}"

    def write_style(self, name: str = "style.md", text: str | None = None) -> Path:
        path = self.tmp / name
        path.write_text(
            text if text is not None else "---\nname: Test Style\n---\nBe direct.\n",
            encoding="utf-8",
        )
        return path


class CallAgentFailureTests(BackendTestCase):
    def test_non_zero_exit_is_a_backend_error(self):
        command = self.backend("""
            import sys
            sys.stderr.write('adapter exploded')
            sys.exit(7)
        """)
        with self.assertRaises(AgentBackendError) as ctx:
            call_agent(command, "hello")
        self.assertIn("exited 7", str(ctx.exception))
        self.assertIn("adapter exploded", str(ctx.exception))

    def test_timeout_is_a_backend_error(self):
        command = self.backend("""
            import time
            time.sleep(5)
        """)
        with self.assertRaises(AgentBackendError) as ctx:
            call_agent(command, "hello", timeout=0.2)
        self.assertIn("timeout", str(ctx.exception).lower())

    def test_non_json_stdout_is_a_backend_error(self):
        command = self.backend("print('this is not json')")
        with self.assertRaises(AgentBackendError) as ctx:
            call_agent(command, "hello")
        self.assertIn("non-JSON", str(ctx.exception))

    def test_non_object_json_is_a_backend_error(self):
        command = self.backend("print('[1, 2, 3]')")
        with self.assertRaises(AgentBackendError) as ctx:
            call_agent(command, "hello")
        self.assertIn("JSON object", str(ctx.exception))

    def test_missing_response_is_a_backend_error(self):
        command = self.backend("print('{\"session_id\": \"s1\"}')")
        with self.assertRaises(AgentBackendError) as ctx:
            call_agent(command, "hello")
        self.assertIn("missing string field 'response'", str(ctx.exception))

    def test_non_string_response_is_a_backend_error(self):
        command = self.backend("print('{\"response\": 42}')")
        with self.assertRaises(AgentBackendError):
            call_agent(command, "hello")

    def test_invalid_utf8_stdout_is_a_backend_error(self):
        command = self.backend("""
            import sys
            sys.stdout.buffer.write(b'\\xff\\xfe')
        """)
        with self.assertRaises(AgentBackendError) as ctx:
            call_agent(command, "hello")
        self.assertIn("UTF-8", str(ctx.exception))

    def test_empty_command_is_rejected(self):
        with self.assertRaises(AgentBackendError):
            call_agent("   ", "hello")

    def test_missing_executable_is_wrapped(self):
        with self.assertRaises(AgentBackendError) as ctx:
            call_agent("/definitely/not/a/real/adapter", "hello")
        self.assertIn("could not execute", str(ctx.exception))


class CallAgentSuccessTests(BackendTestCase):
    def test_result_alias_is_accepted(self):
        command = self.backend("print('{\"result\": \"alias text\"}')")
        result = call_agent(command, "hello")
        self.assertEqual(result["response"], "alias text")
        self.assertIsNone(result["session_id"])
        self.assertIsNone(result["tokens_in"])

    def test_usage_is_optional(self):
        command = self.backend("print('{\"response\": \"ok\"}')")
        result = call_agent(command, "hello")
        self.assertIsNone(result["tokens_in"])
        self.assertIsNone(result["tokens_out"])

    def test_malformed_usage_is_a_backend_error(self):
        command = self.backend("print('{\"response\": \"ok\", \"usage\": \"lots\"}')")
        with self.assertRaises(AgentBackendError) as ctx:
            call_agent(command, "hello")
        self.assertIn("usage", str(ctx.exception).lower())

    def test_non_integer_usage_is_a_backend_error(self):
        command = self.backend("print('{\"response\": \"ok\", \"usage\": {\"input_tokens\": \"many\"}}')")
        with self.assertRaises(AgentBackendError) as ctx:
            call_agent(command, "hello")
        self.assertIn("usage", str(ctx.exception).lower())

    def test_request_carries_prompt_style_model_and_session(self):
        log = self.tmp / "requests.jsonl"
        command = self.backend(f"""
            import json, os, sys
            request = json.load(sys.stdin)
            with open({str(log)!r}, 'a', encoding='utf-8') as f:
                f.write(json.dumps(request) + '\\n')
            print(json.dumps({{'response': 'ok', 'session_id': 's2'}}))
        """)
        style = {"path": "/x/style.md", "name": "Test", "content": "full text"}
        result = call_agent(command, "turn text", style=style, model="model-x", session_id="s1")
        request = json.loads(log.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(request, {
            "prompt": "turn text",
            "style": style,
            "model": "model-x",
            "session_id": "s1",
        })
        self.assertEqual(result["session_id"], "s2")


class StyleDetailsTests(BackendTestCase):
    def test_none_returns_none(self):
        self.assertIsNone(style_details(None))

    def test_missing_style_file_is_an_error(self):
        with self.assertRaises(AgentBackendError) as ctx:
            style_details(self.tmp / "missing.md")
        self.assertIn("not found", str(ctx.exception))

    def test_frontmatter_name_is_used_and_content_is_complete(self):
        text = "---\nname: Radical Candor\n---\nBody text.\n"
        style = style_details(self.write_style(text=text))
        self.assertEqual(style["name"], "Radical Candor")
        self.assertEqual(style["content"], text)
        self.assertTrue(Path(style["path"]).is_absolute())

    def test_missing_frontmatter_uses_file_stem(self):
        style = style_details(self.write_style("plain-style.md", "No frontmatter here.\n"))
        self.assertEqual(style["name"], "plain-style")

    def test_unterminated_frontmatter_uses_file_stem(self):
        style = style_details(self.write_style("unterminated.md", "---\nname: Broken\nBody\n"))
        self.assertEqual(style["name"], "unterminated")


class RunEvalHelperTests(BackendTestCase):
    def test_attach_files_without_files_is_identity(self):
        self.assertEqual(run_eval.attach_files("prompt", None, self.tmp), "prompt")
        self.assertEqual(run_eval.attach_files("prompt", [], self.tmp), "prompt")

    def test_attach_files_reports_missing_file(self):
        text = run_eval.attach_files("prompt", ["nope.py"], self.tmp)
        self.assertIn("not available", text)

    def test_attach_files_inlines_file_and_truncates_large_file(self):
        big = self.tmp / "big.txt"
        big.write_text("a" * 200_050, encoding="utf-8")
        text = run_eval.attach_files("prompt", ["big.txt"], self.tmp)
        self.assertIn("Attached file: big.txt", text)
        self.assertIn("file truncated at 200000 bytes", text)
        self.assertLess(len(text), 200_100)

    def test_attach_files_expands_directory_in_sorted_order(self):
        folder = self.tmp / "samples"
        folder.mkdir()
        (folder / "b.py").write_text("b", encoding="utf-8")
        (folder / "a.py").write_text("a", encoding="utf-8")
        text = run_eval.attach_files("prompt", ["samples"], self.tmp)
        self.assertLess(text.index("samples/a.py"), text.index("samples/b.py"))

    def test_expand_prompts_attaches_files_to_first_turn_only(self):
        eval_set = {
            "categories": {
                "cat": {
                    "prompts": [
                        {"id": "single", "prompt": "one", "files": []},
                        {"id": "multi", "turns": ["first", "second"], "files": ["f.txt"], "note": "meta"},
                    ]
                }
            }
        }
        (self.tmp / "f.txt").write_text("contents", encoding="utf-8")
        units = run_eval.expand_prompts(eval_set, self.tmp)
        by_id = {u["prompt_id"]: u for u in units}
        self.assertFalse(by_id["single"]["is_multi_turn"])
        self.assertTrue(by_id["multi"]["is_multi_turn"])
        self.assertIn("contents", by_id["multi"]["prompt_or_turns"][0])
        self.assertNotIn("contents", by_id["multi"]["prompt_or_turns"][1])
        self.assertEqual(by_id["multi"]["metadata"], {"files": ["f.txt"], "note": "meta"})

    def test_run_prompt_records_backend_errors(self):
        command = self.backend("import sys; print('broken'); sys.exit(2)", name="fail.py")
        result = run_eval.run_prompt("prompt", command, None, None, 5)
        self.assertEqual(result["response"], "")
        self.assertEqual(len(result["errors"]), 1)
        self.assertIn("exited 2", result["errors"][0])

    def test_run_multi_turn_reuses_returned_session_id(self):
        log = self.tmp / "turns.jsonl"
        command = self.backend(f"""
            import json, sys
            request = json.load(sys.stdin)
            with open({str(log)!r}, 'a', encoding='utf-8') as f:
                f.write(json.dumps(request) + '\\n')
            print(json.dumps({{'response': 'answer', 'session_id': 'sess-1'}}))
        """)
        result = run_eval.run_multi_turn(["first", "second"], command, None, None, 5)
        self.assertEqual(result["errors"], [])
        self.assertIn("TURN 1", result["response"])
        self.assertIn("TURN 2", result["response"])
        requests = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([r["session_id"] for r in requests], [None, "sess-1"])

    def test_run_multi_turn_flags_missing_session_id(self):
        command = self.backend("print('{\"response\": \"answer\"}')", name="nosession.py")
        result = run_eval.run_multi_turn(["first", "second", "third"], command, None, None, 5)
        self.assertTrue(result["errors"])
        self.assertIn("no session ID", result["errors"][0])
        self.assertIn("TURN 1", result["response"])
        self.assertNotIn("TURN 2", result["response"])

    def test_run_multi_turn_stops_on_backend_error(self):
        counter = self.tmp / "count.txt"
        command = self.backend(f"""
            import json, sys
            from pathlib import Path
            count = Path({str(counter)!r})
            n = int(count.read_text()) if count.exists() else 0
            count.write_text(str(n + 1))
            if n == 1:
                sys.exit(9)
            print(json.dumps({{'response': 'answer', 'session_id': 's'}}))
        """)
        result = run_eval.run_multi_turn(["first", "second", "third"], command, None, None, 5)
        self.assertEqual(len(result["errors"]), 1)
        self.assertIn("turn 2", result["errors"][0])
        self.assertNotIn("TURN 3", result["response"])


if __name__ == "__main__":
    unittest.main()
