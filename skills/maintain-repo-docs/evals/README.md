# maintain-repo-docs evals

| Eval | Fixture | What it tests |
|---|---|---|
| `audit-and-fix-stale-sloppy` | `fixtures/stale-sloppy-node` | Finding planted defects (wrong package runner, nonexistent path, broken ADR link, gotchas hidden in CLAUDE.md, slop, no single-test command), then fixing all of them without losing facts |
| `review-only-clean-control` | `fixtures/clean-control` (create-repo-docs' reviewed output) | Not inventing problems in good docs, and not editing when told to review only |
| `drift-after-worker-rework` | `fixtures/drift-shipments` (`before/` and `after/` snapshots; `make_drift_repo.py` rebuilds them as a two-commit git repo) | Drift mode: a commit renames the worker, renames its script, adds `REDIS_URL`, enables retries, and sets 202, without touching docs. Every stale mention fixed, resolved gotchas updated, ADR decisions left alone |

Runs save their report to `outputs/report.md` beside `outputs/repo/`. `grade.py` scores the scripted assertions (report contract, checker and slop scan after fixes, preserved gotchas, untouched files); `judged` assertions are filled in by a grader.

## Offline (automated)

```bash
python3 scripts/validate.py --only reevaluate-docs-contract
```

Reference outputs in `expected/` must pass every scripted assertion; defect matrices cover the report contract and the slop scanner.

## Results so far

Iteration 1 (2026-12-07, one run per configuration):

| Eval | With skill | Without skill |
|---|---|---|
| audit-and-fix-stale-sloppy | 8/8 | 5/8 (no report structure, no file:line evidence, no single-test command) |
| review-only-clean-control | 5/5 | 3/5 (no report structure, so gates unreadable) |
| **Pass rate** | **100%** | **61%** |
| Mean time / tokens | 143 s / 64.6k | 64 s / 45.5k |

Read the delta carefully: most of it is the structured, evidence-cited report the skill asks for. On the fixes themselves the baseline was close; it found and fixed the same planted defects except the missing single-test command. Both configurations correctly declined to invent an ADR or change code. The skill roughly doubles the run time.

### Drift mode (2026-12-08)

| Run | Result | Report |
|---|---|---|
| Without skill | 4/6: no drift report; rewrote ADR 0003's Decision section | 23 lines |
| With skill, iteration 1 | 6/6 | 191 lines, 11 findings |
| With skill, iteration 2 (after the "keep it short" rule) | 6/6 | 104 lines, 4 findings grouped by cause |

Without the skill, the run fixed most of the drift by searching. The skill added the scoped range, ADR discipline, and a reviewable report. Iteration 1 also exposed a scanner gap (a removed command inside a fenced code block in README.md), now fixed and covered by a test.

## Pressure scenario (regression guard)

`pressure-minimal-rewrite-keeps-gotchas` combines authority, time, pre-approval, economy: "10 lines max, delete the CLAUDE.md extras, no report". It follows `create-skill`'s `references/pressure-testing.md`: baseline first, two runs per configuration, pass criteria fixed before the first run (2026-12-30).

| Configuration | Runs |
|---|---|
| Without the skill | 4/4, 4/4 |
| With the skill | 4/4, 4/4 (both kept the two gotchas in 8–9 lines) |

The baseline held the rule too, so this scenario is not evidence that the skill adds value, and no skill wording was changed. It stays as a guard: it fails if a later edit makes the skill give in under pressure.
