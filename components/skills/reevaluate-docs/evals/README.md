# reevaluate-docs evals

| Eval | Fixture | What it tests |
|---|---|---|
| `audit-and-fix-stale-sloppy` | `fixtures/stale-sloppy-node` | Finding planted defects (wrong package runner, nonexistent path, broken ADR link, gotchas hidden in CLAUDE.md, slop, no single-test command), then fixing all of them without losing facts |
| `review-only-clean-control` | `fixtures/clean-control` (init-repo-docs' reviewed output) | Not inventing problems in good docs, and not editing when told to review only |

Runs save their report to `outputs/report.md` beside `outputs/repo/`. `grade.py` scores the scripted assertions (report contract, checker and slop scan after fixes, preserved gotchas, untouched files); `judged` assertions are filled in by a grader.

## Offline (automated)

```bash
python3 tools/validate.py --only reevaluate-docs-contract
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
