---
name: workspace-lifecycle
description: Coordinate autonomous Workspace Kit setup, maintenance, or discovery through scoped skill execution, canonical document ownership, independent verification, and evidence-based pruning. Invoked by workspace-creator, workspace-maintainer, or workspace-explorer.
depends_on:
  - components/skills/discover-repo-architecture
  - components/skills/create-workspace-repo
  - components/skills/update-workspace-repo
  - components/skills/create-repo-docs
  - components/skills/maintain-repo-docs
  - components/skills/create-repo-knowledge-base
  - components/skills/create-feature-maps
  - components/skills/update-feature-maps
  - components/skills/audit-feature-maps
  - components/skills/create-journey-maps
  - components/skills/update-journey-maps
  - components/skills/audit-journey-maps
---

# Workspace lifecycle

Coordinate one user-requested outcome across the workspace and participating repos. The public agents are independent entry points: creator selects `setup`, maintainer selects `update`, explorer selects `discover`. No earlier mode must have run. Read the [ownership rules](references/ownership.md), [scheduling rules](references/scheduling.md), [skill routing](references/skill-routing.md), [rubric](references/rubric.md), and [report contract](references/report-contract.md) before executing. For setup, also read the [setup coverage contract](references/setup-coverage.md).

## Inputs and host capabilities

Inputs are the mode, original request and standing authorization, selected workspace/repo roots, optional change range or audit, and the requested coverage. Infer routine details from the selected repos. Missing facts about ownership, intent, or publication are questions only when they block a consequential step; continue independent work while resolving them.

| Capability | Use |
|---|---|
| File and Git inspection | Record revisions, dirty/untracked state, source evidence, and checkout identity. |
| File editing and local commands | Setup/update only; operate in each owning repo and run existing document checks. |
| Skill discovery and execution | Locate the declared skill dependencies and read the selected skills' entry files and references. |
| Fresh-context delegation | Give scoped work to an implementer and a separate verifier; the verifier must not inherit the writer's conclusions as facts. |
| Concurrent child execution | Optional acceleration for independent tasks; bound concurrency to the caller's limit and available host capacity. Sequential fresh contexts still provide independent review. |
| Python 3 standard library | Run the packaged report checker and snapshots; never copy them into a target workspace. |
| Hosted history or publishing | Optional, only with available access and authorization. |

If fresh-context delegation is unavailable, execute phases sequentially, report `self-review`, and return a partial result when independent review is required. Full setup always requires independent review for a complete result. Never simulate a second reviewer or claim independence because a different role name was used. If a selected skill or checker is unavailable, report the precise missing dependency; do not silently invent its behavior or count an omitted check as passing. Host tool bindings, model choices, installation, and permission syntax belong to distribution, not these instructions.

## 1. Establish the run and ownership

1. Resolve the selected checkouts from `.workspace/repos.json` and ignored `.workspace/local.json`, or inspect ordinary repos directly when no workspace exists. Paths resolve from each workspace repo root. Validate Git roots and identity; report unavailable or mismatched repos without silently switching checkouts.
2. Read each repo's active instructions, existing docs, glossary, decision records, manifests, tests, and relevant history. Record branch/HEAD and pre-existing changes; inspect relevant file content as well as status so existing dirty files cannot conceal agent edits.
3. Take packaged checker snapshots of existing selected targets before work. For setup, account for a new workspace as described in the [setup baseline instructions](references/setup-coverage.md#establish-scope-and-discover). Discovery evidence belongs in host scratch outside the targets. Setup/update may keep local run records in `.workspace/runs/` only after verifying it is ignored; portable configuration stays in `.workspace/`, and scripts stay in the installed package.
4. Build a bounded work ledger: task id, subject, current evidence, canonical owner repo, existing home, intended artifact/action, selected skill, prerequisite task ids, read/write paths and side effects, assigned execution context, and required proof. Use [ownership](references/ownership.md) to distinguish project-wide facts from repo implementation and local machine choices. Ambiguous ownership remains a gap rather than a duplicate document. Use the [scheduling rules](references/scheduling.md) to identify ready tasks and shared-resource conflicts.
5. Report the concrete plan and proceed within the user's authorized scope. A request to set up or maintain documentation authorizes necessary scoped document edits; honor it across skill handoffs without asking for the same approval repeatedly. It does not authorize product fixes, architectural policy changes, arbitrary repo membership, or external publication.

**Complete when:** every planned action has an owner, evidence, scope, and verification recipe; missing prerequisites and existing edits are recorded.

## 2. Execute the selected mode

Use the [routing table](references/skill-routing.md), and read the skills rather than treating their names as commands. Give implementers the literal [role brief](roles/implementer.md), selected skill paths, and the task packet below. Prefer parallel execution for substantial independent ready tasks under the [scheduling rules](references/scheduling.md); keep small or dependent work together. The coordinator owns scheduling and synthesis; terminal workers never spawn more workers.

### Setup

Execute the [setup coverage contract](references/setup-coverage.md). Complete the repo discovery packets before their inputs change, reconcile canonical owners and deliverables across repos, then freeze a coordinator-owned setup plan outside every target. When a new workspace is in scope, record its initial state and follow the setup contract for its unborn Git baseline. Continue independent work when a repo or material fact is unavailable and retain the affected requirement as a gap.

Audit existing entry files and use the owning skills to create or repair the required substantive docs. Give disjoint child work to ready implementers and reserve one writer for shared files, including scaffold facts. Review required Feature prerequisites before writing dependent Journeys. Keep source evidence, authority, and runtime results distinguishable throughout.

Verify every required family and trace navigation from workspace instructions into each owning child, its implementation evidence, and applicable proof. For a single repo without a workspace, verify navigation from its own entry point. Missing bodies, empty indexes, unsupported claims, and unavailable required review keep setup partial or blocked even if other checks pass.

### Update

Establish the requested change range, supplied findings, or current-state audit scope. Discover impact across existing ownership and links. Audit before correcting uncertain drift; retain established expectations when the product appears to regress. Update affected workspace membership, repo docs, knowledge, Features, and Journeys using their owning skills. A local checkout relocation never becomes a shared default. Account for newly needed docs without regenerating unrelated ones. Review legacy metadata/index migrations explicitly and preserve customized files.

When a change affects generated knowledge, refresh the scaffold's recorded facts through its facts/plan/apply interface and reconcile only necessary conflicts. Those facts are live generation inputs, not an immutable historical audit log. Preserve unrelated baseline hashes and custom content; do not manually reset hashes to launder edits. Verify a subsequent plan preserves the corrected knowledge and proposes no unintended writes.

### Discover

Investigate using the architecture discovery skill, scoped map audits when relevant, and existing verification tools in disposable state. Leave target files, metadata, indexes, overrides, and code unchanged. Report representative flows, conventions, enforcement, anomalies, decision status/rationale, coverage, and uncertainty. Missing evidence is a result to report, not a reason to write a guessed ADR.

Requested reports and scratch evidence saved outside the targets remain part of read-only discovery. If the original request also authorizes writing findings into project docs, finish and snapshot the read-only discovery phase first, then hand the evidenced work ledger to creator or maintainer for a separately reported writing phase under that same authorization. Report phase-specific changes; do not claim the entire combined task was read-only.

### Task packet

Each delegate gets the original request/authorization, mode and phase, exact repo roots/revisions, initial dirty-state evidence, allowed files and forbidden edits, canonical ownership ledger, selected skill paths and literal role instructions, accepted facts versus hypotheses, satisfied prerequisites, concurrent peers' reserved paths/resources, required checks, output contract, and a unique scratch destination outside targets when read-only. Include the actual content needed; a child cannot resolve conversational references such as “the rubric above.” Assign a distinct execution-context identity. A worker returns findings, checks and a report fragment; the coordinator merges these rather than asking every worker to re-audit the entire workspace.

For setup, include the relevant requirements from the frozen plan, its identity, and the discovery evidence at the inspected revisions. A discovery delegate receives a read-only packet and returns evidence for coordination before target edits begin.

**Complete when:** scoped artifacts or read-only findings exist with evidence, every ledger item is accounted for, and unavailable execution remains explicitly unverified.

## 3. Verify independently

After implementation and shared synthesis join, start a fresh agent execution context using [roles/verifier.md](roles/verifier.md). This is a terminal role: it does not delegate further. Supply the work ledger, target roots/revisions, before snapshots, changed files, source evidence, check commands/results, all implementation identities, and report contract. The verifier reads actual source and output, runs relevant existing document checks, checks links/ownership/index completeness and local-state preservation, and applies the [rubric](references/rubric.md). Writer assertions are leads to inspect, not proof. Large independent review scopes may use concurrent fresh verifier shards on frozen outputs; one independent lead verifier reconciles their evidence and checks cross-repo ownership/links and the final whole-scope report. Do not review a changing scope or approve only separate shards without this integration check.

For setup/update, validate the actual generated docs in all touched repos with existing packaged checkers; check their established layout options and legacy names. Check the target workspace resolver, map and knowledge contracts, and child standalone navigation as applicable. Run relevant existing product tests only when a documentation claim needs them, in suitable disposable state. Preserve the distinction between document correctness and runtime behavior verification.

For setup, supply the original frozen plan, its provenance, the discovery scope and packets, and the frozen output snapshot to the independent verifier. Verify actual content and omissions against the user's scope and the plan, including artifacts verified as-is. Evaluate each setup family separately using the [semantic review criteria](references/setup-coverage.md#review-every-required-family). For workspace-generated content, run the scaffold's subsequent plan and verify it preserves the reviewed facts and custom docs.

For discovery, compare final snapshots with the phase baseline, including dirty/untracked files. A report without source edits can still fail for invented agreement, weak evidence, missing anomaly coverage, or unsupported verification claims.

Use `scripts/verify_report.py` from this workflow package to check the verifier's report. Supply every declared repo root, the frozen `--setup-plan` for setup, and the `--baseline` for discovery as the [report contract](references/report-contract.md) requires. The checker validates structure, gates, paths, and scoped filesystem invariants; it does not establish semantic truth or reviewer independence. Inspect both validity and outcome: a valid partial report is not completion.

**Complete when:** a fresh verifier has evidenced each rubric score, required checks have actual results, and every remaining finding has a category and next action.

## 4. Repair, prune, and recheck

Return actionable findings to the implementer with exact scope. Remove unsupported assertions, consolidate duplicated facts into their canonical owner, replace copied detail with links, repair broken navigation, and remove low-value material introduced by this run. Preserve useful constraints, established behavior expectations, historical decisions, and pre-existing user content. Do not delete ADR history or treat an unknown rationale as permission to invent one. Pruning is evidence-based editing, not optimizing a line-count target.

Recheck the changed evidence after each repair. Use at most two repair passes by default; honor a different caller budget. Stop a repeated unchanged failure and report partial/blocked with a concrete dependency rather than manufacture a pass. The implementer does not approve its own repair. Existing writing authorization remains in force; genuinely new external actions or unresolved decisions still need their own authority.

**Complete when:** all dimensions meet the rubric, required checks pass, no unresolved blocker/major remains, and the report checker validates the claimed outcome. Honest unknowns within the declared coverage can remain; unresolved required work cannot.

## 5. Publish or hand back

Make ready-to-review changes before seeking any genuinely missing publishing authorization. When commit/push/PR work is authorized, scope it per owning Git repo, preserve unrelated edits, link cross-repo PRs, and keep local run data/overrides untracked. Otherwise return the artifact paths and reviewable diffs without publishing. Writing knowledge into an owning repo and pushing a Git branch are separate actions.

Return the contract report plus a concise human summary: mode/phases and coverage, ownership decisions, created/updated/preserved/pruned artifacts by repo, important findings and unknowns, observed checks and rubric results, independent-review status, and commits/PRs when authorized. Label unsupported host capabilities and remaining prerequisites. Cancel only delegates this run owns when the user cancels; retain existing edits and report partial state.

For setup, include the required families and their outcomes by repo. Highlight changed entry files and glossaries, what was verified as-is, and links or reviewable diffs for changes. Identify the specific requirement and evidence that prevented completion when reporting partial or blocked.

**Complete when:** the user can locate every result and tell what was verified, what remains uncertain, and whether any further work is required.
