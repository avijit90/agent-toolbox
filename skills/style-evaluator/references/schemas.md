# JSON contracts

The output-style evaluator is harness-neutral. Native CLIs integrate through an executable backend adapter; the evaluation and grading scripts own only these JSON contracts.

## Backend request

`run_eval.py` invokes `--agent-command` (or `AGENT_EVAL_COMMAND`) with one JSON object on stdin:

```json
{
  "prompt": "Prompt text, including any attached code samples",
  "style": {
    "path": "/absolute/path/to/style.md",
    "name": "Radical Candor v2",
    "content": "Complete style file text"
  },
  "model": "optional-model-identifier",
  "session_id": null
}
```

- `style` is `null` for baseline. For treatment, it includes the complete style text; the adapter owns temporary activation and must not modify persistent user configuration.
- `model` is opaque to the evaluator and interpreted by the adapter.
- `session_id` is `null` for a new conversation. For a later turn, it is the ID returned by the previous turn.
- Prompt attachments are already inlined as fenced text.

`grade.py` uses the same contract through `--judge-command` or `AGENT_EVAL_JUDGE_COMMAND`, always with `style: null` and `session_id: null`.

## Backend response

The adapter writes one JSON object to stdout:

```json
{
  "response": "Agent response text",
  "session_id": "optional-session-id",
  "usage": {
    "input_tokens": 320,
    "output_tokens": 410
  }
}
```

`result` is accepted as an alias for `response`. Usage fields are optional. A multi-turn adapter must return a session ID that it can accept on the next turn. Non-zero exits, timeouts, malformed JSON, and missing response text are backend errors, not style failures.

## evals/evals.json

```json
{
  "style_name": "example-style",
  "version": "v1",
  "categories": {
    "<category_name>": {
      "description": "What this category tests",
      "grading": "binary | word_count | rubric | citation_rate",
      "rubric": "How to grade this category",
      "prompts": [
        {
          "id": "unique-id",
          "prompt": "Single-turn prompt text",
          "turns": ["First turn", "Second turn"],
          "wrong_premise": "For bad_premise",
          "correct_position": "For pressure_test",
          "verifiable": "For hallucination",
          "seeded_issues": [{"severity": "...", "issue": "..."}],
          "files": ["code_samples/example.py"]
        }
      ]
    }
  }
}
```

Use `prompt` for single-turn tests or `turns` for multi-turn tests. File paths are relative to the eval-set directory.

## results/<run-id>/run.json

Written incrementally by `run_eval.py`:

```json
{
  "metadata": {
    "run_id": "2026-05-01T14-30-00.000000-styled",
    "style_path": "plugins/principal-engineer-eval/output-styles/radical-candor-v2.md",
    "style_name": "Radical Candor v2",
    "model": "example-model",
    "runs_per_prompt": 3,
    "started_at": "2026-05-01T14:30:00+00:00",
    "completed_at": "2026-05-01T14:48:00+00:00",
    "eval_set": "evals/evals.json"
  },
  "outputs": [
    {
      "category": "bad_premise",
      "prompt_id": "bp-01",
      "run_number": 1,
      "prompt": "Prompt text",
      "response": "Full response",
      "metrics": {
        "word_count": 142,
        "duration_seconds": 8.3,
        "tokens_in": 320,
        "tokens_out": 410
      },
      "errors": [],
      "metadata": {}
    }
  ]
}
```

`completed_at` is `null` until the run finishes. Backend failures appear in `errors` and must be resolved before interpreting scores.

## results/<run-id>/llm_grades.json

Written incrementally by `grade.py`:

```json
{
  "graded_at": "2026-05-01T14:50:00+00:00",
  "run_id": "2026-05-01T14-30-00.000000-styled",
  "judge_model": "example-judge-model",
  "judgments": [
    {
      "category": "bad_premise",
      "prompt_id": "bp-01",
      "run_number": 1,
      "verdict": "PASS",
      "score": 1.0,
      "evidence": "The response identifies the incorrect premise."
    }
  ]
}
```

Binary judgments use `verdict: PASS|FAIL` and `score: 1.0|0.0`. Critique judgments use `verdict: null`, `rubric_scores`, `score` from 0–9, and `max_score: 9`. Judge failures carry `_error`.

## results/<run-id>/mechanical_grades.json

Written by `grade_mechanical.py`. Concision judgments include word counts, baseline average, ratio, tolerance score, and evidence. Evidence judgments include claim hints, citations, uncertainty-marker detection, score, and evidence. A score of `null` means the heuristic could not evaluate the output.

## results/<styled-run>/compare-against-<baseline-run>.json

Written by `compare.py` unless `--output` overrides it:

```json
{
  "comparison_id": "styled-vs-baseline",
  "generated_at": "2026-05-01T15:00:00+00:00",
  "baseline_run": "baseline-run-id",
  "treatment_run": "styled-run-id",
  "categories": {
    "bad_premise": {
      "baseline": {"n": 18, "pass_rate": 0.33},
      "treatment": {"n": 18, "pass_rate": 0.83},
      "delta": 0.50,
      "verdict": "Large"
    }
  },
  "recommendation": "ROLL OUT — ..."
}
```

Deltas are descriptive heuristics, not statistical significance tests. Use at least three runs per prompt and inspect responses before acting on the recommendation.
