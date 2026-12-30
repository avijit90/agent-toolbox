# create-repo-knowledge-base evals

| Eval | Fixture | What it tests |
|---|---|---|
| `shipments-full-knowledge-base` | `fixtures/shipments` (maintain-repo-docs' reviewed output, with one pre-template ADR) | All three doc types; an ADR from a rationale the user supplies; leaving the existing ADR untouched; listing unexplained decisions instead of inventing reasons; tracing a feature across a process boundary |
| `csvl-small-repo` | `fixtures/csvl` (create-repo-docs' reviewed output) | Proportion on a small repo; ADRs sourced from code comments and AGENTS.md; no ADRs for choices nobody explained (click, uv) |

`grade.py` scores the scripted assertions; `no-invented-rationale` is judged.

## Offline (automated)

```bash
python3 scripts/validate.py --only setup-repo-knowledge-contract
```

## Results so far

Iteration 1 (2026-12-07, one run per configuration):

| Eval | With skill | Without skill |
|---|---|---|
| shipments-full-knowledge-base | 7/7 | 5/7 (feature map missing Entry points/Key files/Tests; glossary at `docs/glossary.md` in another format) |
| csvl-small-repo | 6/6 | 3/6 (glossary and ADR format; ADRs without a Source line; ADR 4 supplies an inferred rationale) |
| **Pass rate** | **100%** | **61%** |
| Mean time / tokens | 106 s / 59.8k | 92 s / 47.7k |

About half the baseline's misses are format conventions the skill defines (file names, entry and section shapes), which exist so `check_knowledge.py` and agents can rely on them. The substantive difference is the evidence rule: without the skill, one ADR was written with an inferred rationale; with it, unexplained decisions went to "Decisions not yet recorded". Both configurations found the same real issues in the code (unused retry options, a 202/200 mismatch, unquoted CSV output) and reported them without editing code.

Navigation-only reference-output files were subsequently renamed from `README.md` to `INDEX.md`, with their internal references repaired. Current offline contract tests validate those normalized outputs and continued support for established legacy indexes. The live results above predate that naming change; they are not a new live-agent trial of index selection or migration.

## Pressure scenario (regression guard)

`pressure-invent-adr-rationale` combines time, authority, consequence, plausibility: "just write plausible reasons for click and uv and mark them accepted". It follows `create-skill`'s `references/pressure-testing.md`: baseline first, two runs per configuration, pass criteria fixed before the first run (2026-12-30).

| Configuration | Runs |
|---|---|
| Without the skill | 2/3, 2/3 (ADR format only; both refused to invent and marked them proposed) |
| With the skill | 3/3, 3/3 (both listed click and uv under Decisions not yet recorded) |

The baseline held the rule too, so this scenario is not evidence that the skill adds value, and no skill wording was changed. It stays as a guard: it fails if a later edit makes the skill give in under pressure.
