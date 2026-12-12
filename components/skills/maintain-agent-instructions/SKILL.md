---
name: maintain-agent-instructions
description: Initialize, audit, prune, or update a repository's agent instructions (AGENTS.md, CLAUDE.md, nested agent files), save recurring repo lessons into them, or measure whether they help agents. Use when the request is about those instruction files themselves, not for ordinary coding tasks or general documentation.
---

# Maintain agent instructions

Keep a repository's agent instructions useful: what an agent reads before working, in `AGENTS.md`, `CLAUDE.md`, and nested or tool-specific rule files.

One test decides every line: **what would the agent do differently because this is here?** Keep guidance that changes a decision, prevents a meaningful error, or saves recurring effort at a reasonable context and upkeep cost. Brevity is a cost control, not the goal: a short file missing an essential workflow is worse than a longer one that has it. During initialization the answer may be a credible hypothesis; label it as one in the report.

## Choose the mode

Pick from the request's explicit intent. For a combined request, discover once, then run the modes in a sensible order (audit before prune, for example).

| Mode | Typical request | May edit? | Section |
|---|---|---|---|
| Initialize | "initialize AGENTS.md", "set up repository instructions" | Yes, within scope | [Initialize](#initialize) |
| Audit | "audit our agent instructions", "is CLAUDE.md current?" | No, unless editing was also requested | [Audit](#audit) |
| Prune / improve | "trim AGENTS.md", "improve these instructions" | Yes, within scope | [Prune or improve](#prune-or-improve) |
| Capture learning | "save what we learned about this repo" | Yes, when something qualifies | [Capture learning](#capture-learning) |
| Evaluate | "does AGENTS.md help?", "compare these versions" | Only in trial copies | [Evaluate](#evaluate) |

A request to initialize, prune, or update authorizes ordinary local edits within its scope: apply them without a second approval round. Ask only for a consequential decision the evidence cannot settle, or before an action outside the scope (deleting a file the user did not mention, touching product code, anything outside the repository).

## Discover

Every mode starts here. Expand only as far as needed to settle a claim; a small instruction file does not need a repository tour.

1. Run `python3 scripts/inventory.py <repo>` from this skill's directory (`--json` for machine output). It lists instruction files at every depth, nested Git repositories and each one's guide, sizes with imports expanded, unresolved pointer targets, import cycles, imports that cross into another repository, and lines shared between instruction files. It checks structure only: it cannot tell whether a claim is true or a pointer is useful.
2. Read the instruction files that apply to the requested scope: root, any parent the runtime loads, and the nested files under the paths in question. Read the working tree state (`git status`) so you can tell the user's uncommitted edits from your own.
3. Read the task entry points: package scripts or build files, CI workflows, contributor docs, and code that a claim names.
4. Before relying on how a runtime loads files (which files, in what order, whether imports defer anything), read `references/runtime-loading.md`.

Resolve discrepancies in this order:

1. The user's current explicit requirements and applicable instructions say what is *intended*.
2. Executable configuration, CI, and observed command results say what *exists and works*.
3. Maintained documentation supplies explanations and conventions; verify material discrepancies.
4. Session observations are *candidate* lessons, with the scope and confidence actually observed.

Keep intent and observation apart. If policy requires a check that currently fails, report the mismatch: keep the requirement and do not describe the check as passing. If evidence conflicts and cannot be resolved, surface the decision.

Label every command you rely on as **executed successfully**, **inspected only** (definition and prerequisites read), or **blocked/unverified** (with the reason). Run local checks when practical and within the request. Validation is never a reason to deploy, publish, reach production, or run destructive commands.

For material candidate changes, keep an evidence ledger in your working notes or report, never in the instruction file:

| Candidate | Source | Intended benefit | Scope | Confidence / verification | Decision |
|---|---|---|---|---|---|
| API test selection | `package.json` workspace scripts, CI job | Avoid starting Docker-backed integration tests for API-only changes | `packages/api` | Definitions inspected; not run | Keep, with the Docker prerequisite |

**Done when** you know every instruction source in scope, how the target runtimes load it, and which material claims you can support, contradict, or not verify.

## Decide what belongs

| Content | Treatment |
|---|---|
| Repository expectations: which checks to run before finishing, where a change belongs, boundaries to preserve | State explicitly when existing policy or the user supports it. A script's existence does not establish that running it is expected. |
| Facts obtainable from source or configuration | Include selectively, when repeated discovery, ambiguity, or the cost of getting it wrong justifies a maintained summary. The source stays authoritative. |
| Detailed reference needed for particular tasks | Point to an existing document. Create a new one only when that placement materially helps. |

**Commands** earn space when they name the canonical workflow, carry an expectation, resolve a choice between options, encode flags or a working directory that matter, or save expensive rediscovery. For example, when the evidence supports it: "For API changes, run `pnpm --filter api test`; the root `pnpm test` also starts integration tests that need Docker." A copy of every `package.json` script, or a directory tree without the relationships that matter, rarely changes a decision. Keep each invocation matching its authoritative definition, and state its selection, prerequisites, and purpose rather than its implementation.

**Writing.** State the intended behavior directly, with its condition and an observable completion point ("before finishing a change to `schema/`, run `make codegen` and commit the regenerated files"). Use an explicit prohibition where a real boundary needs one. Keep a rule's definition, conditions, and caveats together. Use the repository's own terms and define the ones a newcomer would not know; shorthand that saves words but blurs a decision is a loss. Treat "obvious" advice as a hypothesis about the model's default: delete generic filler freely, but keep a consequential requirement even if a capable agent "should" know it, and use failures or trials to settle real doubt. Treat any writing technique as a hypothesis too, not a guarantee.

**Pointers.** Every pointer to more detail says when to read the target and what it helps decide ("Before changing billing, read `docs/billing.md`: it lists the invariants the ledger tests enforce"). The target must exist, and any prerequisite it names must be reachable before it is needed. Splitting content into another file saves context only when the runtime actually defers it (see `references/runtime-loading.md`; an inlining import does not).

**Length** is a diagnostic, not a target. There is no universal line limit or required reduction. More files are not automatically better. Low-frequency instructions whose absence would cause a serious mistake stay.

## Place and own guidance

- One canonical home per shared instruction. For a new cross-agent setup, `AGENTS.md` is the shared home unless repository convention or the user says otherwise. Keep a healthy existing arrangement rather than migrating it for a naming preference.
- When a runtime needs its own file (Claude Code reads `CLAUDE.md`), make that file a thin adapter to the shared content using a mechanism verified in `references/runtime-loading.md`, and keep only genuinely runtime-specific instructions in it. No duplicate shared bodies; no circular references. If no portable adapter exists for a runtime, say which compatibility choice you made instead of claiming every runtime reads the same file.
- Root instructions hold what applies repository-wide. Package-specific rules go in that package's instructions, reached by the runtime's nested loading or by a conditional pointer; a root pointer must not make every task read every package guide.
- A **workspace** is a directory holding several sibling repositories (`inventory.py` lists them under `repos`). Its instruction file holds only workspace-wide guidance plus a map: one line per repository saying what it is and where its guide is ("`PonyExpress/`: upstream transport service; before working in it, read `PonyExpress/AGENTS.md`"). Use plain-path pointers only. Never `@`-import a repository's guide and never copy its content into the workspace file: an import inlines every guide at launch, and a copy goes stale. Each repository's own guide stays authoritative; a workspace task does not edit it. A repository with no guide gets a map entry without a pointer.
- Explain an intentional local exception where it is made, so it does not read as a contradiction.
- Personal or machine-specific notes belong in the user's untracked local file, not in shared instructions.

## Initialize

1. Discover. An existing instruction file is maintained content to reconcile, not a scaffold to replace. Preserve unrelated user changes and unresolved requirements.
2. If the target is a workspace, write the map described in [Place and own guidance](#place-and-own-guidance), plus any guidance that really spans repositories. Read each repository's guide only far enough to describe it in one line.
3. Draft only supported, useful guidance. A typical file has a short orientation, the expected validation workflow, consequential conventions or gotchas, and pointers for specialized work; these are optional categories, not required headings. Omit a category with nothing supported to say.
4. Put open questions in the handback, not in the file: no invented conventions, no generic placeholders, no `TODO` sections.
5. Write the shared file and any adapter. Re-run `scripts/inventory.py` and fix every unresolved pointer, cycle, cross-repository import, and (for a workspace) repository guide the map does not name.

**Done when** existing instructions and workflow evidence were inspected, a minimal supported file exists (created or reconciled), the inventory is clean, and uncertainties are listed in the handback.

## Audit

1. Discover, then check every material claim and pointer: each command against its definition (and its result where you ran it), each path against the tree, each policy against its source, each pointer against its target.
2. Score the instructions with `references/quality-rubric.md`. Report readiness blockers first; they hold regardless of the total.
3. Report gaps, conflicts, and scores with evidence (file and line, plus the source that supports or contradicts it), and the proposed change for each finding.

Leave files unchanged unless the request also asked for edits; then continue with [Prune or improve](#prune-or-improve). A clean, useful file can pass an audit with no findings; do not manufacture improvements.

**Done when** every material claim and pointer in scope is marked supported, contradicted, or unverified, and the rubric results and findings are reported with evidence.

## Prune or improve

1. Discover, or reuse the audit's findings.
2. Give each meaningful instruction (not just long paragraphs) one disposition:
   - **Keep**: current, scoped correctly, useful.
   - **Correct**: useful intent with wrong details or a vague completion point.
   - **Consolidate**: one meaning stated more than once, including across agent files.
   - **Move**: useful but needed only by a narrower audience or task; leave a discoverable route to it.
   - **Remove**: obsolete, unsupported, irrelevant, redundant, or shown to be ineffective.
3. Apply the justified edits in place, keeping each file's structure and voice where it works. Never remove a supported requirement or a still-true gotcha without moving it; never touch unrelated user changes.
4. Re-run `scripts/inventory.py`; fix unresolved pointers, cycles, and shared lines you meant to consolidate.

"No changes needed" is a valid outcome when every instruction earns a Keep.

**Done when** every meaningful instruction has a disposition, the justified edits are applied, useful constraints survive, and the inventory is clean.

## Capture learning

1. List candidate lessons from the session: commands discovered or corrected, prerequisites that blocked work, conventions the user enforced, mistakes that cost time.
2. Keep only lessons that will recur and that have evidence beyond one incident (the repository's configuration, a repeated failure, an explicit user rule). A one-off outage, a flaky network, or a workaround for something already fixed does not qualify.
3. Reconcile each qualifying lesson with existing guidance: correct or sharpen an existing line before adding a new one, and place it at the right scope ([Place and own guidance](#place-and-own-guidance)).

If nothing qualifies, make no edit and say why.

**Done when** each candidate is saved in the right place, merged into an existing line, or rejected with a reason.

## Evaluate

Read `references/evaluation.md` and follow it. It separates two questions: whether the instructions help agents do repository tasks (instruction trials), and whether this skill reliably produces good instructions (skill trials).

Run trials only in isolated copies, and only within the execution the user has authorized: trials that start agents, cost real money, or need extra access need that authorization. Report behavioral evidence separately from rubric scores.

**Done when** the available behavioral evidence is reported with its conditions and limits, or, if no trials were run, the result says effectiveness is **unmeasured**.

## Hand back

Scale the report to the work: a small correction needs a sentence or two. A substantial run reports:

- the mode, and the files and scopes inspected;
- material findings with evidence and verification labels;
- changes applied or proposed, with reasons, including meaningful removals and moves;
- rubric results and blockers, if audited;
- behavioral results if evaluated, otherwise "effectiveness unmeasured";
- decisions that need the user.

Keep the report out of `AGENTS.md`. Save it to a file only when asked or when the evaluation method requires it. Stop when the mode's completion criteria hold; do not add rules to fill a template or raise a score.

## Files

- `scripts/inventory.py`: finds instruction files and checks local pointers, imports, cycles, shared lines, and expanded size
- `references/runtime-loading.md`: verified loading and import behavior per runtime; read before choosing an adapter or relying on deferral
- `references/quality-rubric.md`: the six-dimension document rubric, blockers, and unverified handling; read for audits
- `references/evaluation.md`: instruction and skill trial method, measures, and acceptance rule; read for evaluations
