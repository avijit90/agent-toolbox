# Validation matrix

This repository separates what can be proven deterministically from what can
only be measured statistically. A capability that is not implemented or not
executable here is reported **unsupported**, never as a passing test.

Run every offline check with one command:

```bash
python3 scripts/validate.py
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
| Claude Code manifest | Does Claude Code accept the marketplace and every plugin's frontmatter? | `claude plugin validate . --strict` in CI | No | No |
| Live harness smoke | Does a real harness load, activate, and block as declared? | Not here | Sometimes | Yes — pinned runner required |
| Repeated-run model eval | Does a style improve measured behavior beyond noise? | Not in PR CI | Yes | Yes — requires configured backend |

Offline suites never invoke a network, a model, a real coding session, or a
production credential. `scripts/validate.py` gives each run a throwaway `HOME`
and `TMPDIR`, disables audit logging, and clears live-backend environment
variables.

## Suite inventory

| Suite id | Class | Covers | Known gap |
|---|---|---|---|
| `catalog-static` | static | `scripts/check_repo.py`: marketplace entries and versions match `apm.yml` and `CHANGELOG.md`, every listed path exists in the right folder, no default component folders at the root, no symlinks in distributable content (nested checkouts ignored, tracked symlinks always caught), skill and agent frontmatter, the exact top-level skill set `npx skills` discovers with bundled upstream `SKILL.md` files hidden, native Codex/OpenCode/Pi manifest versions and paths, no runtime downloads in packaging, pinned installation docs, skill and agent frontmatter, each skill in exactly one plugin, `${CLAUDE_PLUGIN_ROOT}` links resolve, eval file references, mapping lifecycle compositions/case inventories, identical bundled map contracts and workspace-repo bundles, coordinator dependency closure, adapted-skill licenses | Does not execute mapping requests or judge prose quality |
| `distribution-contract` | contract | `tests/test_distribution.py`: `check_repo.py` against mutated copies (a symlink, a nested checkout, a wrong version, an extra or duplicated skill, an exposed upstream skill, an unpinned `npx`, a runtime download) and the documented `npx skills` discovery rules | Does not run the host CLIs or `npx skills`; the pinned installer was exercised by hand (see [installation](./installation.md#evidence)) |
| `codex-distribution-contract` | contract | Codex manifest, marketplace, wrapper synchronization and exact skill catalog; native installation/discovery when Codex is installed | Native tests skip when Codex is absent; no live model or remote-tag install |
| `runtime-packages-contract` | contract | OpenCode plugin API contracts, Pi metadata, and npm archive contents/exclusions; native skill/agent/command discovery with installed OpenCode and Pi | Requires Node and npm; native tests skip when host CLIs are absent; no live model or remote-tag install |
| `create-plugin-host-packaging` | integration | `skills/create-plugin/scripts/host_packaging.py`: scaffolds fixture repos, idempotent sync, drift/conflict/entry-point detection, Codex wrappers for nested skills, the generated OpenCode plugin against a fake host context, and native discovery in Claude Code, Codex, OpenCode and Pi when their CLIs are installed | No live model or install from a remote tag |
| `telegram-spec-invariants` | static | Names, reserved terms, exact-match stop, disambiguation, capability declarations | Runtime launch/resume/kill is **unsupported** |
| `style-evaluator-backend` | contract | Non-zero exits, timeouts, malformed JSON/UTF-8, missing fields, session loss, body truncation | Adapter implementation is **unsupported** |
| `style-evaluator-smoke` | integration | Baseline/treatment delivery, 28 prompts, multi-turn, grading, comparison, HTML report | Deterministic fake backend only |
| `skill-creator-backend` | contract | Create-skill backend request shapes, every adapter failure mode, failures never scored as trigger misses, optimization loop against a fake | Adapter implementation is **unsupported** |
| `init-repo-docs-contract` | contract | Reviewed reference outputs pass every scripted eval assertion; raw fixtures fail; defect matrix for pointer, commands, links, placeholders, length, filler, tree dumps, duplication, stale facts | Judged rubric criteria need a grader; live runs are manual |
| `reevaluate-docs-contract` | contract | Reference audit and drift outputs pass every scripted eval assertion; review-only runs that edit fail; report-contract, slop-scan, and drift-scan tests (drift on a rebuilt git history) | Judged criteria need a grader; live runs are manual |
| `setup-repo-knowledge-contract` | contract | Reference glossary, ADRs, and feature maps pass every scripted eval assertion; defect matrix for glossary order/duplicates/thin entries, ADR numbering/titles/status/index, feature-map sections and paths, AGENTS.md pointers | Truth of definitions and rationale is judged; live runs are manual |
| `maintain-agent-instructions-contract` | contract | Instruction inventory: discovery across runtimes' file names, `@` imports (code ignored, four-hop limit), relative links, cycles, repeated and shared lines, expanded size and the 32 KiB chain limit; eval set covers every fixture and mode; grader passes hand-written good outputs and rejects specific defects and audit-only edits | No reference outputs of real runs yet; live trials are manual and so far unmeasured |
| `workspace-lifecycle-contract` | contract | Report schema and hard gates, rubric score laundering, missing evidence, canonical ownership/path defects, links/index naming, metadata portability, and discovery snapshots including dirty/untracked state | Does not establish semantic truth or independent identity; live coordinator trials are reported separately |
| `architecture-discovery-fixtures` | integration | Discovery eval fixtures have an enforced ID convention, an explained async decision and an unexplained SQLite choice; a real API-to-worker event writes only disposable output, with dirty/untracked source snapshots unchanged | No agent benchmark or deployed behavior verification; [evaluation limits](../skills/discover-repo-architecture/evals/README.md) |
| `init-workspace-repo-contract` | integration | Checkout resolver against temporary Git fixtures (SSH/HTTPS equivalence, path case and ports, `insteadOf` aliases, shallow clones, forks, worktrees, overrides with spaces and symlinked local files, missing/stale/mismatched checkouts, repos without remotes, clone on request); scaffold create from sibling repos with no gitlinks, two invented projects with no leakage, unknown versus absent facts, rejected machine paths and unknown keys, missing linked docs, writes kept inside the workspace, update without overwriting edits, fresh-clone resolution | Discovery, fact gathering, and the Journey walk are agent work; live runs are manual |
| `maintain-workspace-repo-contract` | integration | The update skill's bundled scripts on a workspace created by the init scaffold and on a hand-written one with no record: inventory, plan writes nothing, user files/overrides/checkouts byte-identical, packaged resolver without workspace code, legacy copies preserved/adopted/removable without recreation, stale override surfaced, orphan handling, misspelled settle flags refused, byte-identical reruns, fresh clone | Judging which changes are consequential and the final report are agent work; live runs are manual |
| `runner-self-tests` | unit | Runner pass/fail/skip/timeout/artifact semantics | Does not test the runner against every suite |
| `mutation` | mutation | Injected bugs across static, contract, unit, and integration suites | Mutants are hand-picked, not exhaustive |

## Artifact contracts

The docs skills publish their acceptance criteria as executable checks, and
ship reviewed outputs of real runs that must satisfy them:

- **create-repo-docs**: `scripts/check_docs.py` (CLAUDE.md is only `@AGENTS.md`,
  length, placeholders, links, package/make/just commands, package manager,
  backticked repo paths, filler, tree dumps, README/AGENTS.md duplication) and
  `evals/grade.py` for the eval assertions.
- **maintain-repo-docs**: `scripts/report_contract.py` (exact report sections,
  four gates, eight graded criteria, findings with file/severity/evidence/fix
  in severity order, summary counts that match the tables) and
  `scripts/slop_scan.py`.

All are reusable by a live driver:

```bash
python3 skills/create-repo-docs/scripts/check_docs.py path/to/repo
python3 skills/maintain-repo-docs/scripts/report_contract.py path/to/report.md
```

The two skills each bundle the rubric and `check_docs.py` so either works
alone; `catalog-static` fails if the copies drift apart. None of this proves a
live model produces such outputs; the evals READMEs record live results
separately.

`workspace-kit` contains both groups of three standalone mapping skills.
Each lifecycle skill bundles its map contract; catalog checks keep the copies
per map type identical and verify that manual case inventories cover create,
update, and audit. Their evals READMEs distinguish actual model smoke trials
from these static checks. No offline suite proves map accuracy, runtime
behavior, Journey continuity, or native skill discovery.

`workspace-kit` also includes `create-workspace-repo` and
`update-workspace-repo`. Both bundle the same contract, scaffold, templates,
and resolver; `catalog-static` fails if any copy drifts, and each skill's
suite runs that skill's own copies, so either works installed alone.

## What is deliberately unsupported here

| Capability | Why | Where it belongs |
|---|---|---|
| Native hook blocking | No plugin in this repo ships hooks | A host contract test once a plugin ships hooks |
| Style activation/resume in a real host | Needs a pinned host runner | Pinned-host smoke test |
| Live model style quality | Probabilistic, not deterministic | Repeated-run evaluation with a calibrated judge |
| Live skill-trigger probes and description optimization | Needs an agent backend that registers a skill and detects invocation | Agent backend implementing `create-skill`'s backend contract |
| Remote-session spawn/list/resume/kill | No host integration for any host | Disposable-session integration runner |
| Native install/discovery when host CLIs are absent from CI | Native classes skip explicitly; the offline manifest and API contracts still run | Run the host contract suites with Codex, OpenCode and Pi installed; local runs are recorded in the host guides |
| Remote release-tag installs and `npx skills` integration | Needs a published tag and the reviewed pinned installer; not part of offline CI | Local pinned-installer verification is recorded in `docs/installation.md`; repeat against the release tag |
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

`scripts/mutation_check.py` copies the repository into a throwaway tree, breaks
one behavior, and requires the owning suite to fail. A surviving mutant is a
coverage gap and fails the mutation suite. Current mutants cover:

- a marketplace entry that points at a missing skill, a plugin that omits a
  skill its lifecycle depends on, a version bump that misses the marketplace,
  and an agent copied into the root `agents/` folder;
- deny becoming allow, unknown rules becoming allowed, malformed input
  becoming allow;
- a swallowed backend non-zero exit and a dropped style payload;
- a swallowed create-skill backend exit, a failed trigger probe scored as a
  miss, and an adapted component that loses its upstream license;
- an create-repo-docs checker that accepts a CLAUDE.md with content, or stops
  verifying package.json scripts;
- a report contract that stops checking summary counts, a slop scan that reads
  code blocks, and a shared rubric copy that drifts;
- a knowledge checker that accepts duplicate ADR identities or stops requiring
  AGENTS.md pointers;
- a drift scan that stops treating renamed files as stale;
- an instruction inventory that reads imports inside code blocks or ignores
  import cycles, and an eval grader that lets an audit-only run edit files;
- a workspace resolver that skips the remote identity check, reports a stale
  override as merely missing, accepts a subdirectory of another checkout, or
  case-folds repo paths on a self-hosted forge;
- a workspace scaffold that refreshes a customized generated file instead of
  reporting a conflict, or treats a hand-written file as generated;
- a maintenance plan that stops being a dry run, or starts copying the
  packaged resolver into the workspace again.

## CI

`.github/workflows/ci.yml` runs `python3 scripts/validate.py --require-all` on
Python 3.11/3.12 with Node 20, uploads the validation artifacts, and requires
a clean result. A second job runs `claude plugin validate . --strict`. Live-harness and
live-model stages are intentionally absent; they must run as separate, pinned
jobs and must never be counted as offline passes.

## Coordinator agents

Workspace Kit includes creator, maintainer, and explorer agents with a shared `workspace-lifecycle` skill and thin entry commands. Offline contract checks exercise report gates and scoped filesystem checks; a passing checker does not establish independent review, semantic ownership, or live-agent coordination quality. See the [usage guide](workspace-kit-guide.md) and [lifecycle evaluation notes](../skills/workspace-lifecycle/evals/results.md) for observed trials.
