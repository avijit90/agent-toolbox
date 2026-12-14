---
name: maintain-repo-docs
description: Audit and deslop a repo's docs (AGENTS.md, CLAUDE.md, README, docs/) against the code, or check what a merge or PR made stale. Reports with evidence first, then applies approved fixes; also captures session learnings. Use for doc audits, cleanup, AI-sounding filler, or docs drift after a change.
---

# Maintain repo docs

Audit a repository's docs against the code and against `references/rubric.md`, report what is wrong with evidence, then make the smallest changes that fix it. **Report before editing, and edit only what the user approves.**

For functional Feature or Journey maps, including their indexes and sections in combined documents, record findings in the report. Apply map changes through the corresponding update procedure when the requested scope includes those edits. Treat upstream findings as follow-ups, including in drift mode.

This skill has three modes. Pick by the request:

- **Audit** (default): "check / review / deslop / refresh our docs". Run every phase.
- **Drift since a change**: "update the docs after this PR", "did this merge break the docs", "what did we just make stale". Skip to `## Drift since a change` below.
- **Capture learnings**: "update the docs with what we learned", at the end of a working session. Skip to `## Capture learnings` below.

## Phase 1: Discover

List every doc in scope and its role:

- root `AGENTS.md`, `CLAUDE.md`, `README.md`; nested `AGENTS.md`/`CLAUDE.md` in packages;
- other agents' rule files (`.cursorrules`, `.cursor/rules/`, `.github/copilot-instructions.md`, `.windsurfrules`, `.clinerules`, `GEMINI.md`);
- `docs/`: glossary, ADRs, feature maps, and any file AGENTS.md points to.

Note the expected shape: `AGENTS.md` holds agent guidance, `CLAUDE.md` is only `@AGENTS.md`, `README.md` is for people, deeper material lives in `docs/` behind pointers. Deviations are findings, not errors in your understanding.

**Done when** you have the list, with each file's line count.

## Phase 2: Run the deterministic checks

From this skill's directory:

```bash
python3 scripts/check_docs.py <repo>          # pointer, length, placeholders, links, commands, filler, tree dumps, duplication
python3 scripts/slop_scan.py <repo> --json    # AI-sounding prose in every Markdown file in scope
```

Keep the output: script findings are evidence you can cite verbatim. `slop_scan.py` reports candidates; read each one in context and drop false positives before reporting.

## Phase 3: Check against the code

Script checks prove shape. Currency needs reading. For each doc, verify:

- **Commands**: every command resolves to a script, target, or binary, uses the repo's package manager, and the single-test form works for the test runner in use.
- **Paths and names**: every file, module, and directory mentioned exists and still does what the doc says.
- **Architecture**: entry points, flow, and boundaries match the code (look for boundary comments like "only this package may…").
- **Gotchas**: each one still applies; look in the code for gotchas the doc is missing.
- **docs/**: ADRs referenced by a doc exist, superseded ADRs say so, glossary terms are still used in the code, and implementation maps point at files that exist. For functional maps, report broken links and apparent drift with the available evidence.

Record each discrepancy with the doc's claim and the code's evidence (file and line).

**Done when** every factual claim in AGENTS.md has been checked, and every claim elsewhere that an agent would act on.

## Phase 4: Report

Write the report in the exact format in `references/report-format.md`: summary counts, the four gates, all eight rubric grades with evidence, numbered findings (file:line, severity, evidence, fix), then proposed changes as diffs. Read `references/slop-patterns.md` for how to classify and rewrite filler.

Present the report **before changing anything**. A report-only request ends with findings and proposed changes. When a follow-on write is requested but its scope is unsettled, ask which changes to apply. When the request already authorizes the update, including a Maintainer impact item with explicit write scope, proceed with those fixes after reporting the plan. Run `python3 scripts/report_contract.py <report.md>` first if you saved the report to a file and fix any shape errors it reports.

## Phase 5: Apply approved changes

Follow `references/update-guidelines.md`:

- Make targeted edits; keep each file's structure and voice.
- Fix stale facts from the code's evidence; never from memory.
- Delete filler outright rather than rewording it. Rewrite slop only when the sentence carries a fact.
- Move reference-like material out of AGENTS.md into `docs/` and leave a one-line pointer with a condition.
- If `CLAUDE.md` holds more than the pointer, move what is still true into AGENTS.md and reduce CLAUDE.md to `@AGENTS.md`.

Re-run `scripts/check_docs.py` and `scripts/slop_scan.py` after editing. **Done when** both are clean for the approved scope and you have listed what changed, by finding number, plus anything skipped.

## Drift since a change

A full audit re-checks everything; after a change, only what the change touched can have gone stale. Scope the work to the diff.

1. **Pick the range.** For a branch or PR, from its merge-base with the default branch to its head; right after a merge on the default branch, the merge itself. Then run:
   ```bash
   python3 scripts/drift_scan.py <repo> [--base <ref>] [--head <ref>] --json
   ```
   With no `--base` it chooses one of those ranges itself. Say which range you used.
2. **Identify straightforward fixes.** `stale-path` and `removed-command` findings are docs naming a file or command the range removed. The suggestion names the replacement when the scan can tell (a rename, a newly added script); otherwise read the diff to find it.
3. **Judge the review ones.** For each `changed-reference`, read `git diff <base>..<head> -- <file>` next to the doc's claim and decide: still true, or stale. Group by doc. Expect behavior changes to hide here: a gotcha the change fixed, a default it changed, a "not yet" that is now done.
4. **Check decisions.** ADRs are history. In an existing ADR you may update a renamed path or command name, and nothing else. If the change contradicts an ADR's decision, propose a new ADR that supersedes it, and set the old one's status to `superseded by NNNN`. If it makes a consequence outdated (a "not yet" that is now done), append a dated `Update:` line rather than rewriting. If it resolves an item under "Decisions not yet recorded", update or remove that item.
5. **Consider the additions.** For `undocumented-command` and `undocumented-env`, add a line to AGENTS.md only if it passes the line test (would an agent get it wrong without it?).
6. **Report and apply.** Use the drift report in `references/report-format.md`, then apply the authorized fixes, as in Phases 4 and 5. Re-run `drift_scan.py` with the same `--base`: it reads docs from the working tree, so fixed mentions drop out.

**Done when** each drift finding in the approved scope is fixed or accounted for, upstream map findings are listed for follow-up, and `scripts/check_docs.py` reports no errors in the approved scope.

## Capture learnings

At the end of a session, reflect on what context was missing that would have helped:

- commands that were discovered or corrected;
- gotchas that cost time;
- conventions the user enforced;
- boundaries or patterns that weren't obvious from the code.

For each, decide where it belongs: AGENTS.md (team-shared, every task), a doc in `docs/` (only some tasks, add a pointer), or the user's untracked personal file (machine- or person-specific). Draft one line per concept, show the additions as diffs with a one-line reason each, and apply only what the user approves. Skip one-off fixes that won't recur.

## Reference files

- `references/rubric.md`: gates and graded criteria (shared with `create-repo-docs`; keep identical)
- `references/report-format.md`: the exact report shape `scripts/report_contract.py` checks
- `references/slop-patterns.md`: what AI-sounding filler looks like in docs, and what to do with each kind
- `references/update-guidelines.md`: what to add, what not to add, and how to propose changes
- `scripts/check_docs.py`: deterministic doc checks (shared with `create-repo-docs`; keep identical)
- `scripts/slop_scan.py`: phrase-level slop candidates with file and line
- `scripts/drift_scan.py`: maps a commit range's changes to the doc lines they may have made stale
- `scripts/report_contract.py`: validates a saved report's shape (audit or drift)
