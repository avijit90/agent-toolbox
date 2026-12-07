# principal-engineer-eval checks

## Offline smoke test

```bash
python3 components/plugins/principal-engineer-eval/evals/smoke.py
```

This uses the evaluator's deterministic `tests/fake_agent.py` backend and no live model. It verifies:

- Baseline requests carry `style: null`; treatment requests carry the complete Radical Candor v2 style.
- Every prompt in the bundled eval set completes for both configurations without backend errors.
- Multi-turn requests reuse the session ID returned by the backend.
- Mechanical grading and judge grading complete without errors.
- Baseline/treatment comparison JSON is produced.
- The offline side-by-side HTML report is generated.

This validates the portable evaluation pipeline, not the quality of a real model or the correctness of a native CLI adapter.

`tools/validate.py` also runs adversarial backend-contract tests
(`components/skills/style-evaluator/tests/`): non-zero exits, timeouts,
malformed JSON/UTF-8, missing response fields, invalid usage payloads, lost
multi-turn sessions, body truncation, and deterministic grading/comparison/
report output. `run_eval.py --strict` and `grade.py --strict` fail a run when a
backend or judge error is recorded instead of leaving partial scores looking
successful.

## Live evaluation

A live run additionally requires agent and judge backend commands implementing `components/skills/style-evaluator/references/schemas.md`. Follow `components/skills/style-evaluator/SKILL.md`. Use one run for adapter debugging and at least three runs per prompt for behavioral comparisons. Report live results separately from the offline smoke test.
