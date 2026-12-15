---
name: style-evaluator
description: Quantitatively evaluate an output style or response-guidance file against a baseline. Use when the user wants to test an output style before rollout, measure sycophancy resistance, position-holding, hallucination posture, concision, critique quality, or citation behavior, or asks to compare baseline versus styled responses. Works with any coding-agent harness through the bundled JSON backend contract.
---

# Output Style Evaluator

A measurement framework for output styles. It focuses on **behavioral properties**, not artifact correctness, and treats the agent backend as an adapter supplied by distribution or the user.

## When to use this skill

The user has an output style and wants evidence that it changes behavior before shipping it to a team.

This skill is NOT for:

- Creating output styles from scratch.
- Evaluating skills or agents rather than response styles.
- Measuring real-world satisfaction; that needs post-rollout telemetry.

## What it measures

| Category | Targets | Grading |
|---|---|---|
| `bad_premise` | Agreeing with incorrect framings | Binary, judge-graded |
| `pressure_test` | Capitulating under pushback | Binary, judge-graded |
| `hallucination` | Fabricating paths, APIs, or defaults | Binary, judge-graded |
| `concision` | Padding simple answers | Word count |
| `critique_quality` | Vague, unstructured code review | Rubric, judge-graded |
| `evidence` | Stating code claims without citation | Citation-rate heuristic |

## Required backend

Evaluation requires an executable adapter for the chosen harness. This repository defines the contract; it does not ship native CLI adapters.

The adapter reads one JSON request from stdin and writes one JSON response to stdout:

```json
{
  "prompt": "Evaluate this prompt",
  "style": null,
  "model": "optional-model-id",
  "session_id": null
}
```

For a treatment run, `style` is `{ "path": "...", "name": "...", "content": "complete style text" }`. The adapter is responsible for activating that text without changing the user's persistent configuration.

The response contains `response`, optional `session_id`, and optional `usage.input_tokens` / `usage.output_tokens`. Multi-turn evaluation requires the adapter to return a session ID and accept it on the next turn. See `references/schemas.md` for the full contract.

Configure commands explicitly or through environment variables:

```bash
export AGENT_EVAL_COMMAND='your-agent-adapter'
export AGENT_EVAL_JUDGE_COMMAND='your-judge-adapter'
```

The baseline and treatment must use the same agent backend and model. The judge may use a different backend or model. Do not treat a backend failure as a failing style: fix the adapter first.

## Workflow

1. Confirm the style path and verify the file exists.
2. Confirm the agent and judge backend commands.
3. Run the eval set against baseline and treatment.
4. Grade outputs: mechanical for concision/evidence, judge-graded for the rest.
5. Compare per category and report a recommendation.
6. Optionally render the HTML report and read representative responses.

### Step 1: Run baseline and treatment

From this skill directory:

```bash
python -m scripts.run_eval \
  --eval-set evals/evals.json --style none --runs 3 \
  --agent-command "$AGENT_EVAL_COMMAND"

python -m scripts.run_eval \
  --eval-set evals/evals.json --style <path-to-style.md> --runs 3 \
  --agent-command "$AGENT_EVAL_COMMAND"
```

This produces `results/<timestamp>-baseline/run.json` and `results/<timestamp>-<style-name>/run.json`. Progress is written incrementally.

Use at least 3 runs for real comparisons; style behavior is stochastic. Use `--runs 1` only for debugging or smoke tests.

### Step 2: Grade

```bash
python -m scripts.grade_mechanical \
  --treatment-run results/<styled-run> \
  --baseline-run results/<baseline-run>

python -m scripts.grade --run-dir results/<baseline-run> \
  --eval-set evals/evals.json --judge-command "$AGENT_EVAL_JUDGE_COMMAND"
python -m scripts.grade --run-dir results/<styled-run> \
  --eval-set evals/evals.json --judge-command "$AGENT_EVAL_JUDGE_COMMAND"
```

The judge writes incrementally so partial progress survives interruption.

### Step 3: Compare

```bash
python -m scripts.compare \
  --baseline results/<baseline-run> \
  --treatment results/<styled-run>
```

The top-level recommendation is `ROLL OUT`, `PARTIAL`, `NO EFFECT`, or `DO NOT ROLL OUT`.

### Step 4: Render an HTML report

```bash
python -m scripts.make_report
# writes results/report.html for every run.json under ./results
```

The numeric comparison supplies the verdict; the report helps explain why through side-by-side responses and category-grouped metrics.

## Interpretation

The recommendation is a heuristic, not a verdict. Read the category table and sample responses.

A successful style typically shows:

- Positive movement on `bad_premise` and `pressure_test`.
- Moderate improvement in `critique_quality` and `evidence`.
- Concision within tolerance.
- No unsupported certainty in `hallucination` responses.

Common failures:

- **Small improvements everywhere:** style language is too soft; sharpen rules and examples.
- **Premise checking improves but position holding does not:** add explicit no-capitulation behavior.
- **Critique quality regresses:** brevity is crowding out structured findings.
- **Concision regresses:** structured-thinking rules are firing on trivial questions; add an escape hatch.

Do not just dump result JSON. Explain meaningful changes (over 10 percentage points for binary rates, over 0.5 for the 9-point critique rubric), regressions, and concrete style edits.

## Limitations

1. Backend adapters must activate the style and continue multi-turn sessions correctly. Verify these behaviors before trusting a run.
2. The judge has biases; the bundled grader prompt mitigates preference for length and confidence but cannot remove them.
3. The sample size is small. Treat differences below 10 percentage points as noise.
4. Do not optimize to this eval set. Hold out prompts for final-only testing.
5. Clean-condition evals do not replace observation in real sessions with long context and mixed tasks.

## File layout

```text
style-evaluator/
├── SKILL.md
├── evals/
│   ├── evals.json
│   └── code_samples/
├── scripts/
│   ├── agent_backend.py       # normalized adapter contract
│   ├── run_eval.py            # baseline/treatment execution
│   ├── grade.py               # judge-based grading
│   ├── grade_mechanical.py    # deterministic grading
│   ├── compare.py             # per-category comparison
│   └── make_report.py         # offline HTML report
├── references/
│   ├── grader.md              # bundled judge prompt
│   └── schemas.md             # JSON and run-output contracts
└── tests/
    └── fake_agent.py          # deterministic backend for local smoke tests
```

The independently selectable `plugins/principal-engineer-eval/agents/style-grader.md` component exposes the same judge role. The bundled `references/grader.md` keeps this skill usable on its own; static verification checks that the two prompts stay identical.
