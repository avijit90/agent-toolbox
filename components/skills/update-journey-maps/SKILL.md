---
name: update-journey-maps
description: Update existing Journey maps after Feature, contract, handoff, or domain-process changes, or apply Journey audit findings. Preserve Journey identities and outcome expectations; use audit-journey-maps for report-only review.
---

# Update Journey maps

Read [references/map-contract.md](references/map-contract.md). Consume existing Feature documents independently of their authoring plugin; this workflow updates Journey maps, not Feature maps or product code.

## 1. Determine impact

Read caller instructions, glossary, Journey and Feature indexes, the requested change or audit, and affected contracts/tests. Establish the source range or supplied domain decision; if only current sources are available, state that limitation. Find Journeys referencing the changed Features and follow the handoffs to adjacent steps. If no Journey maps exist, report that prerequisite and point to creation.

Preserve each Journey's identity, actor, trigger, and outcome unless the requested change actually alters them. A renamed endpoint is not automatically a new Journey. If Feature links have moved or disappeared, inspect the migration history; unresolved references are prerequisites, not permission to invent replacements.

**Done when:** affected Journeys and continuity risks are identified with a source or domain decision for each proposed edit.

## 2. Reconcile the scenario

Classify discrepancies as documentation drift, verification-tool gap, product regression, or unresolved intent. Revisit who acts, what state/data they pass, and who receives it. For manual or external changes, use documented or user-confirmed process evidence; label inferred transitions for review. Distinguish current operation from a proposed process redesign.

Keep established outcomes intact when the product no longer satisfies them. A UI-only test pass does not clear a broken backend handoff. Report regression evidence instead of dropping that step or weakening completion. When a Feature map is stale or missing, record the required Feature update separately.

**Done when:** the reason for each correction is supported and uncertain or broken handoffs remain visible.

## 3. Update and re-exercise

Apply targeted changes to steps, Feature links, prerequisites, contracts, proof recipes, and index entries. Keep detailed Feature-driving instructions in the Feature maps; Journey entries own their ordering and continuity. Preserve IDs and repair inbound links within the authorized documentation scope; leave migration notes or explicit follow-ups for unavailable consumers.

Re-run the affected coherent sequence with existing tools in disposable state. Verify the handoff carrying actual data/identity and the final outcome, not just isolated Feature successes. Cover relevant alternative/error/recovery paths. Old evidence retains its original revision and scope; mark unexecuted changed paths unverified. Keep inferred critical steps or missing Feature prerequisites in draft status.

**Done when:** edited sequences have fresh scoped proof or concrete blockers, and the maps and index remain navigable.

## 4. Hand off

Report changed files and meaning, preserved/migrated identities, Feature prerequisites, source/process decisions, exercised sequences and artifacts, remaining regressions, and human review questions. Separate map-update completion from runtime verification completion.

**Done when:** the user can see what changed in the story, why it changed, and which actor-to-outcome paths remain unproven.
