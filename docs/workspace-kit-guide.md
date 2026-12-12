# Using Workspace Kit

Workspace Kit helps contributors find the owner of behavior, understand its implementation and recorded reasons, and verify changes. You can invoke one coordinator directly; it discovers the repos, selects the required skills, arranges implementation and independent review, and returns an evidence-backed result.

## Three standalone entry points

| Agent / command | Use case | Result |
|---|---|---|
| `workspace-creator` | Setup | Full documentation coverage for the selected repos, portable configuration, and independently verified content |
| `workspace-maintainer` | Update | Impact verdicts and independently checked documentation changes or verified no-ops |
| `workspace-explorer` | Discover | Read-only answers with requested proof, confirmed findings, and explicit gaps |

Each agent is a role-noun component with a thin command entry point. Each depends on the shared [workspace lifecycle](../components/workflows/workspace-lifecycle/workflow.md) and the selected skills. Standalone means there is no prerequisite mode invocation; installation still needs the declared dependency closure and supported host capabilities. This repository authors portable components; native registration and permission bindings remain distribution responsibilities.

Example requests:

- “Use workspace-creator to set up this workspace and its three child repos. Fill missing documentation, keep each fact in its owning repo, and show me what changed.”
- “Use workspace-maintainer to audit and update the docs affected by this change range, then remove duplication introduced by the update.”
- “Use workspace-explorer to explain the delivery flow, surface anomalies, and distinguish accepted decisions from proposals.”

## How an invocation proceeds

1. **Scope and ownership:** read existing instructions and metadata, validate checkouts, record revisions and dirty state, discover relevant facts, and build an ownership ledger. Use a single repo directly when no shared workspace is needed.
2. **Scoped implementation:** select the documentation/mapping skills that serve the request. Write in the owning repo; surface cross-repo links in the workspace. Discovery remains read-only. Parallel workers receive disjoint ownership and explicit task packets.
3. **Independent verification:** a fresh internal verifier checks source evidence, generated docs, links, ownership, decision status, applicable document checks, and runtime proof where required. The writer's confidence is not verification.
4. **Repair and prune:** fix actionable findings, consolidate duplicate facts, replace copied detail with links, and remove unsupported or low-value material introduced by the run. Preserve user content, historical decision status, and established behavior expectations.
5. **Report and publish when authorized:** return coverage, artifacts/findings, observed checks, rubric evidence, review independence, and remaining prerequisites. Commits and PRs are scoped separately for each owning Git repo when included in the user's authorization.

The [rubric](../components/workflows/workspace-lifecycle/references/rubric.md) measures evidence, ownership, navigation, verification, portability, and maintainability. Scores cannot average away required failures or missing independent review. The packaged [report checker](../components/workflows/workspace-lifecycle/references/report-contract.md) checks structure and scoped filesystem invariants; it does not prove semantic truth or that a reviewer really was independent. A valid partial report is not completion.

The coordinator prefers parallel workers for substantial independent repo/domain work, with at most three concurrent children by default, bounded by host capacity and the caller's limit. It tracks prerequisites and read/write resources, gives shared indexes/maps/scaffold state one writer, and integrates results before independent verification. Features precede dependent Journeys; whole-scope snapshots wait for writers. Small work stays together to avoid delegation overhead. Large reviews can use read-only shards on stable outputs plus an independent integration review. See the [scheduling rules](../components/workflows/workspace-lifecycle/references/scheduling.md). Parallelism is supported behavior; elapsed-time savings require measurement on comparable runs.

A host without fresh-context delegation can run phases sequentially and disclose self-review; it cannot claim required independent verification passed. Missing repos, history, runtimes, or selected skills remain explicit limitations. Autonomous work continues within established scope and authorization instead of repeatedly asking for the same approval.

## What a complete setup delivers

| Target | Required coverage |
|---|---|
| Each child repo, or a single repo used on its own | Onboarding `README.md`, `AGENTS.md`, `CLAUDE.md` importing `AGENTS.md`, a domain glossary, ADRs, conventions, C3 component and selected C4 code diagrams, and Feature maps |
| Shared workspace repo | Onboarding and agent entry files, project glossary, shared ADRs and conventions, C1 context and C2 container diagrams, cross-repo Journeys, and portable workspace metadata |

Creator inspects each repo before writing and fixes the expected artifacts and their owners in a setup plan outside the target repos. A fresh verifier checks that plan against the request, then checks the actual docs against source, history, and applicable tests. The report checker validates planned paths and coverage, so a missing planned file or family cannot disappear from a completion claim. The final summary marks which files were created, updated, or verified as-is and identifies any evidence still needed. See the [setup procedure](../components/workflows/workspace-lifecycle/references/setup-coverage.md) and [report contract](../components/workflows/workspace-lifecycle/references/report-contract.md).

The workspace scaffold renders its entry files, shared glossary, and C1/C2 diagrams from discovered facts. Child entry docs go through `create-repo-docs`, and the knowledge-base skill covers local glossaries, ADRs, conventions, and C3/C4 diagrams. Feature maps supply the evidence and handoffs needed by the Journey maps. An empty index or scaffold placeholder cannot satisfy required content. When evidence is unavailable, Creator completes the independent work it can and reports the unmet requirement instead of asserting facts or completion.

## What a complete update or investigation delivers

- **Maintainer** records the change range or audit basis and separately snapshots the current worktree and staged changes. It fixes the impact plan before writing, follows changed facts into dependent docs and generated content, and reconciles every actual file change with the plan and report. Unchanged items get evidence for a verified no-op. [Update coverage](../components/workflows/workspace-lifecycle/references/update-coverage.md)
- **Explorer** fixes the questions, selected repos, and proof required for each answer. It works read-only, runs any writing checks in disposable copies, and compares the final filesystem and logical Git index with the pre-run snapshot. An unanswered required question remains open in the report. [Discovery coverage](../components/workflows/workspace-lifecycle/references/discovery-coverage.md)

Both keep the frozen plan and pre-run snapshot outside the targets and require a fresh verifier for `complete`. A verified product problem or anomaly can remain open with an owner action when it leaves every required task item and proof intact. [Mode plan and completion contract](../components/workflows/workspace-lifecycle/references/report-contract.md#mode-coverage-plans)

## What belongs where

Project-wide terms, decisions binding several repos, shared conventions, C1/C2 views, and cross-repo Journeys belong in the workspace or selected shared documentation repo. Repo-specific decisions, conventions, commands, implementation traces, and local interfaces belong in the owning child. The IaC owner keeps deployment diagrams and stack inventory. Link to each fact's canonical home; do not copy its substance across repos.

A repeated word with different domain meanings is not automatically one shared term. Use local `GLOSSARY.md` definitions and a `GLOSSARY-MAP.md` only when navigation across distinct vocabularies is needed. Record implementation, rationale, and agreement separately: code alone does not establish why a choice was made or who accepted it. Anomalies remain findings until their intent is resolved.

Use `INDEX.md` for collection navigation. Keep a real repo onboarding `README.md`, definitions in `GLOSSARY.md`, descriptive Feature/Journey document names within their own collections, and stable ADR identities. New workspaces use internal INDEX files; old customized README or lowercase indexes remain canonical until a deliberate, link-repaired migration. The packaged scaffold's `migrate-indexes` previews ownership-safe moves before `--apply`.

## Shared defaults and each machine

Configuration and internal metadata live in `.workspace/` with shared `repos.json` and `scaffold.json` and ignored `local.json`. Checkout paths resolve from the Git repo root. Executable helpers remain in the installed package, and update and discovery use external scratch for run evidence.

A maintainer creates and commits portable defaults and shared docs once. Contributors use those files with Git, keeping personal worktrees and paths only in ignored local overrides. Ordinary future agents follow the self-contained committed instructions; they need neither an installed setup skill nor Python to use the workspace. Coordinator invocations add automation and verification when requested. Periodic maintenance preserves local overrides and participating checkout state.

## Skills remain directly usable

| Need | Skills |
|---|---|
| Orientation and anomaly evidence | `discover-repo-architecture` |
| Shared starting point or repo-group growth | `create-workspace-repo`, `update-workspace-repo` |
| Repo entry instructions and general doc maintenance | `create-repo-docs`, `maintain-repo-docs` |
| Create or maintain a domain glossary, document evidenced decisions and conventions, or diagram and trace an implementation | `create-repo-knowledge-base` |
| Supported capabilities and proof | Feature create/update/audit skills |
| Actor-to-outcome continuity across existing Features | Journey create/update/audit skills |

The coordinators compose these procedures. Creator applies the setup coverage requirements; Explorer and Maintainer select work for the requested discovery or change. A discovery-and-document request can complete both phases under the same writing authorization, with read-only and writing outcomes reported separately.

The catalog's unrelated `remote-session-dispatch` workflow manages interactive sessions. This repository's [CI](../.github/workflows/ci.yml) validates the toolbox; installing the kit does not schedule consumer maintenance.

## End goal

A future contributor can find the right checkout, locate a behavior's owner, follow its implementation and handoffs, distinguish recorded decisions from hypotheses, and run the relevant proof. Useful knowledge has one home; local choices stay local; maintenance improves correctness and navigation without accumulating duplicated instructions.
