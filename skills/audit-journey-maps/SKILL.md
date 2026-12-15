---
name: audit-journey-maps
description: Audit Journey maps for actor-to-outcome continuity, Feature dependencies, process drift, and end-to-end proof. Report findings without editing maps or product code; use update-journey-maps for corrections.
---

# Audit Journey maps

Read [references/map-contract.md](references/map-contract.md). This is a report-only audit. Keep maps, indexes, Feature documents, verification tools, and product code unchanged. Return the report in the response unless a report file was requested. Use disposable runtime state and a separate evidence location.

## 1. Establish coverage

Read caller instructions, glossary, Journey and Feature indexes, selected repos, contracts, and relevant process decisions. Record the scope and available revisions. Check the index against actual files and existing identities. Account for every entry on a full audit; a targeted audit names its exclusions. Apply the caller's Journey convention instead of treating this toolkit's two-Feature default as universal.

**Done when:** the audit universe, definition, available sources, and exclusions are explicit.

## 2. Check stories and dependencies

For each Journey, check actor, trigger, prerequisites, outcome, ordered steps, Feature references, handoff objects/state, alternative paths, and completion evidence. Resolve links and check referenced Feature behavior against available contracts/source; a correct link to a stale Feature map is still a dependency risk.

Review manual/external steps through documented or user-confirmed process evidence. Inferred steps remain questions. Flag sequences that count a missing Feature as present, confuse implementation calls with distinct capabilities, or conflate proposed and current behavior. Candidate missing Journeys need an actor, trigger, outcome, and supporting Features, not every combinatorial permutation of the Feature inventory.

Classify documentation drift, verification-tool gaps, product regressions, and unresolved intent separately. A failed expected outcome remains a finding; do not fix it by changing the story.

**Done when:** each in-scope story and dependency has an evidence-backed result or gap.

## 3. Exercise continuity

Follow existing Feature-driving recipes as one coherent disposable scenario, checking the identity/state carried through each handoff and the final outcome. For a full audit, cover every Journey's main sequence and documented relevant alternative paths. Independent Feature passes, a mocked boundary, or several unrelated test records do not prove an integrated Journey.

Report each sequence and boundary as passed, failed, or unverified, with commands/actions, profile/revisions, artifacts, and concrete missing prerequisites. Manual steps may have confirmed process evidence while remaining unexercised in the runtime pass. Do not invent Feature entries or repair the harness to complete an audit. Retain proof after cleanup and compare final source-tree state with the initial state to establish that the audit made no tracked edits.

**Done when:** planned sequences and handoffs have results or blockers, and the audit's own source-tree changes are absent.

## 4. Report

Report scope/revisions, coverage by Journey and handoff, findings ordered by impact, supporting map/source/runtime locations, suggested next actions, and unresolved process questions. Use `clean` only for complete source/process and runtime coverage with no findings. Use `findings` for confirmed issues and state any incomplete coverage too; otherwise use `incomplete` when coverage could not finish. Name Feature-update prerequisites separately from Journey corrections.

**Done when:** an update task can act on the report, and no reader can mistake partial or mock-only evidence for whole-Journey proof.
