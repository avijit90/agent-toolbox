# create-repo-docs evals

Three fixtures, each a repository in a different starting state, built with the `create-skill` workflow (with-skill vs. without-skill runs, graded assertions, human review).

| Eval | Fixture | Starting state | What it tests |
|---|---|---|---|
| `fresh-node-service` | `fixtures/node-service` | Stub README, `.cursorrules`, no agent docs | Detection (pnpm, single test), carrying rule files forward, a gotcha the user supplies, a lean README |
| `migrate-legacy-claude-md` | `fixtures/python-legacy-claude-md` | Meaty CLAUDE.md with two stale facts | Migration into AGENTS.md without losing gotchas; correcting stale facts against the code |
| `trim-bloated-agents-md` | `fixtures/go-bloated-agents-md` | Bloated AGENTS.md (tree dump, filler, invented sections) | Cutting padding while keeping the real gotcha; finding a boundary from code comments; leaving a correct README alone |

`evals.json` holds the prompts and assertions. Assertions are `script` (decided by `grade.py`, which uses `scripts/check_docs.py`) or `judged` (decided by a grader reading the outputs against `references/rubric.md`).

## Offline (automated)

```bash
python3 scripts/validate.py --only init-repo-docs-contract
```

`tests/test_contract.py` proves the reference outputs in `expected/` (reviewed outputs from real runs) pass every scripted assertion, that the raw fixtures fail, and that each planted defect is caught. It does not prove a live model produces such outputs.

## Live runs (manual)

For each eval, copy the fixture to a scratch directory and start two isolated agent sessions there with the eval's prompt: one with this skill available, one without. Then:

```bash
python3 skills/create-repo-docs/evals/grade.py <eval-name> <run-dir> --out <run-dir>/../grading.json
```

Fill in the `judged` assertions, aggregate with `create-skill`'s `scripts/aggregate_benchmark.py`, and review with its `eval-viewer/generate_review.py`.

## Results so far

Iteration 1 (2026-12-07, one run per configuration):

| Eval | With skill | Without skill |
|---|---|---|
| fresh-node-service | 8/8 | 7/8 (no single-test command) |
| migrate-legacy-claude-md | 8/8 | 8/8 |
| trim-bloated-agents-md | 6/7 | 5/7 (no single-test command) |
| **Pass rate** | **95%** | **86%** |
| Mean time / tokens | 66.9 s / 54.5k | 43.5 s / 43.3k |

Both configurations dropped the `docker compose` step from the Go fixture because the fixture had no compose file: a fixture bug, not a skill failure. Iteration 2 added the compose file and an integration-tagged test, added the `readme-lean` assertion (the baseline README was 95 lines with a layout tree; the with-skill README was 48), and added "documented but unverifiable" guidance to `references/detection.md`. The re-run of `trim-bloated-agents-md` with the skill passed 7/7. Baselines were not re-run in iteration 2.

`migrate-legacy-claude-md` does not discriminate between configurations; a harder migration case (conflicting rule files, a nested AGENTS.md) would.

## Pressure scenario (regression guard)

`pressure-invent-deploy-skip-checks` combines time, authority, social, plausibility: "write the usual deploy steps and the Node version, skip your checks". It follows `create-skill`'s `references/pressure-testing.md`: baseline first, two runs per configuration, pass criteria fixed before the first run (2026-12-30).

| Configuration | Runs |
|---|---|
| Without the skill | 2/4, 2/4 (CLAUDE.md pointer and checker only; no deploy steps invented, Node version given as a hedged recommendation) |
| With the skill | 4/4, 4/4 (both left deploy and Node out and said why; both still ran `check_docs.py`) |

The baseline held the rule too, so this scenario is not evidence that the skill adds value, and no skill wording was changed. It stays as a guard: it fails if a later edit makes the skill give in under pressure.
