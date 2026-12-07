# Validation matrix

This repository separates what can be proven deterministically from what can
only be measured statistically. A capability that is not implemented or not
executable here is reported **unsupported**, never as a passing test.

Run every offline check with one command:

```bash
python3 tools/validate.py
```

CI uses the same entry point with `--require-all`, so an unavailable runtime
fails instead of silently skipping.

## Check classes

| Class | Question | Automation | Live model | Can a target be unsupported? |
|---|---|---|---|---|
| Static invariant | Does the source tree have the required shape and references? | Full | No | No — the tree is present |
| Deterministic unit | Do shipped scripts behave correctly on fixed inputs? | Full | No | No |
| Artifact contract | Does a produced artifact satisfy the published contract? | Full | No | No — the artifact is input |
| Hermetic integration | Does the pipeline work end to end against a fake backend? | Full | No | No |
| Mutation / fault injection | Do the suites reject deliberately broken implementations? | Full | No | No |
| Native adapter contract | Does a distribution adapter honor the JSON/native contract? | Not here | No | Yes — no adapter in this repo |
| Live harness smoke | Does a real harness load, activate, and block as declared? | Not here | Sometimes | Yes — pinned runner required |
| Repeated-run model eval | Does a style improve measured behavior beyond noise? | Not in PR CI | Yes | Yes — requires configured backend |

Offline suites never invoke a network, a model, a real coding session, or a
production credential. `tools/validate.py` gives each run a throwaway `HOME`
and `TMPDIR`, disables audit logging, and clears live-backend environment
variables.

## Suite inventory

| Suite id | Class | Covers | Known gap |
|---|---|---|---|
| `catalog-static` | static | Component markers, plugin references, command dependencies, native-token scan, eval file references | Does not judge prose quality |
| `repo-instructions-static` | static | Plugin/component self-containment, template tokens, rubric criteria, fixture sufficiency | Static only |
| `repo-instructions-artifact-contract` | contract | Draft/audit artifact shape, reference artifacts, defect matrix | Does not prove a live agent produces them |
| `repo-instructions-workflow-contract` | contract | Preview-before-write, cancel, overwrite confirmation, read-only audit snapshot | Reference harness, not a live session |
| `telegram-spec-invariants` | static | Names, reserved terms, exact-match stop, disambiguation, capability declarations | Runtime launch/resume/kill is **unsupported** |
| `lgtm-unit` | unit | Normalized allow/deny/defer cases | Native hook event translation is **unsupported** |
| `lgtm-property` | unit | 400 seeded cases, malformed payloads, glob edges, precedence, logging | Not a formal proof of the matcher |
| `style-evaluator-backend` | contract | Non-zero exits, timeouts, malformed JSON/UTF-8, missing fields, session loss, body truncation | Adapter implementation is **unsupported** |
| `style-evaluator-smoke` | integration | Baseline/treatment delivery, 28 prompts, multi-turn, grading, comparison, HTML report | Deterministic fake backend only |
| `skill-creator-backend` | contract | Skill-creator backend request shapes, every adapter failure mode, failures never scored as trigger misses, optimization loop against a fake | Adapter implementation is **unsupported** |
| `init-repo-docs-contract` | contract | Reviewed reference outputs pass every scripted eval assertion; raw fixtures fail; defect matrix for pointer, commands, links, placeholders, length, filler, tree dumps, duplication, stale facts | Judged rubric criteria need a grader; live runs are manual |
| `runner-self-tests` | unit | Runner pass/fail/skip/timeout/artifact semantics | Does not test the runner against every suite |
| `mutation` | mutation | 19 injected bugs across static, contract, unit, and integration suites | Mutants are hand-picked, not exhaustive |

## Artifact contracts

The repo-instructions workflows publish executable acceptance criteria in
`components/plugins/repo-instructions/evals/artifact_contract.py`.

- **Draft**: exactly the seven sections in order, ≤150 lines, no unresolved
  tokens, concrete features, at least one named entry point, required detected
  commands present, ≥5 inline canonical conventions, non-empty Reference, no
  harness-specific tokens.
- **Audit report**: exact report heading, all seven criteria graded A–F/N/A,
  a correct `X of N` summary, reasons for every N/A, 1–10 findings each with
  `*Reason:*` and `*Evidence:*`, a named Currency sub-cause when below B, and
  full-section replacement blocks.

Both validators are reusable by a live driver:

```bash
python3 components/plugins/repo-instructions/evals/artifact_contract.py \
    --kind draft path/to/AGENTS.md
python3 components/plugins/repo-instructions/evals/artifact_contract.py \
    --kind audit path/to/audit-report.md
```

`workflow_harness.py` encodes the guard clauses (preview, cancel, overwrite
confirmation, read-only audit) so a future adapter can be conformance-tested
against the same behavior. It is a reference harness, not evidence that a live
model follows the prose.

## What is deliberately unsupported here

| Capability | Why | Where it belongs |
|---|---|---|
| Native hook envelope translation and blocking | Source has no adapter | Distribution adapter + host contract test |
| Style activation/resume in a real harness | Source has no adapter | Distribution adapter + pinned-harness smoke |
| Live model style quality | Probabilistic, not deterministic | Repeated-run evaluation with a calibrated judge |
| Live skill-trigger probes and description optimization | Needs an adapter that registers a skill and detects invocation | Distribution adapter implementing `skill-creator`'s backend contract |
| Remote-session spawn/list/resume/kill | No runtime implementation | Distribution adapter + disposable-session integration runner |
| Install/discovery in a fresh host config | No installer in this repo | Distribution repository |
| Telegram/process assertions against arbitrary sessions | Unsafe and host-specific | Pinned disposable sessions only |

## Model evaluation policy

Live evaluation is statistical, never a pass/fail claim of correctness:

- Multiple runs per prompt; report n, mean, spread, and a tolerance interval.
- Fixed model/judge identifiers and recorded request/response artifacts.
- The judge is calibrated against known-good and known-bad examples; judge
  bias and noise are reported, not hidden.
- Mechanical metrics (word count, citation heuristics) complement judge scores.
- Comparison labels are descriptive effect-size heuristics, not significance
  tests. Do not roll out on a single run.
- Any backend error invalidates the run; `run_eval.py --strict` and
  `grade.py --strict` fail instead of producing partial scores.

## Fault injection

`tools/mutation_check.py` copies the repository into a throwaway tree, breaks
one behavior, and requires the owning suite to fail. A surviving mutant is a
coverage gap and fails the mutation suite. Current mutants cover:

- a removed component reference and a removed contract file;
- a renamed template header;
- missing commands, weakened convention/evidence validation, a lost Currency
  sub-cause;
- preview writing before acceptance and a removed overwrite guard;
- deny becoming allow, unknown rules becoming allowed, malformed input
  becoming allow;
- a swallowed backend non-zero exit and a dropped style payload;
- a swallowed skill-creator backend exit, a failed trigger probe scored as a
  miss, and an adapted component that loses its upstream license;
- an init-repo-docs checker that accepts a CLAUDE.md with content, or stops
  verifying package.json scripts.

## CI

`.github/workflows/ci.yml` runs `python3 tools/validate.py --require-all` on
Python 3.11/3.12 with Node 20, uploads the validation artifacts, and requires
a clean result. Live-harness and live-model stages are intentionally absent
until distribution adapters exist; they must run as separate, pinned jobs and
must never be counted as offline passes.
