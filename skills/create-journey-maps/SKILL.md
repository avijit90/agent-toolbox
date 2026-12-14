---
name: create-journey-maps
description: Discover and create actor-to-outcome Journey maps using existing Features, ordered steps, handoffs, and completion evidence. Use for new cross-feature or cross-service Journeys; use update-journey-maps for existing entries.
---

# Create Journey maps

Read [references/map-contract.md](references/map-contract.md) before drafting. A Journey begins with an actor's need and ends with an observable outcome; it is not an arbitrary chain of API calls. Read existing Feature map documents as inputs.

New collection navigation uses `INDEX.md`. Keep descriptive entry names inside the collection; no redundant `feature-` or `journey-` prefix is required. Preserve an established index filename until its explicit migration, updating links in the same change.

## 1. Establish the actor, scope, and destination

Read caller instructions, glossary, existing Journey and Feature indexes, domain notes, contracts, and supplied tests. Use the caller's Journey definition, granularity, and output conventions. Without a convention, propose an actor-to-outcome path using at least two distinct Features as this toolkit's default, not a universal definition. Existing Journeys belong to the update workflow.

Use the requested documentation destination; otherwise reuse the existing shared or local Journey collection. If none exists, use `docs/journey-maps/` with an `INDEX.md` index in the selected documentation repo. Repository count does not determine whether something is a Journey.

**Done when:** the actor, trigger, intended outcome, participating repos/services, and documentation destination are known, or the specific missing decisions are named.

## 2. Discover the story and its Feature links

Start with a concrete scenario. Trace supported steps through Feature entries, contracts, tests, and source. Use Domain Storytelling as a conversation method: who acts, what they use or exchange, who receives it, and what happens next. Ask only for facts unavailable from those sources, especially human approvals, offline work, ownership, and external-system handoffs. Retell the scenario for review; isolate important alternatives rather than mixing every possibility into one path.

Label each step's basis: observed, documented, user-confirmed, or inferred. An inference is a review question, not an established business rule. A manual step is valid when its actor and confirmation evidence are known. Keep as-is behavior separate from proposed future behavior.

Link steps to existing Feature identities. If a Feature is missing, record the proposed capability and supporting source as a gap; leave the Journey a draft with a missing prerequisite. Do not silently create Feature maps or fabricate working links. Independent Feature passes cannot prove the handoffs between them.

**Done when:** the ordered scenario has Feature links, explicit handoffs, and visible uncertainty rather than invented continuity.

## 3. Define and exercise completion

Follow the contract: actor, trigger, preconditions, outcome, ordered steps, inter-step data/state, and final observable proof. Reuse Feature recipes by link, adding only Journey-specific ordering, continuity, waits, and checks. Include relevant failure, cancellation, recovery, and permissions behavior when supported.

Exercise the sequence with existing tools against one coherent disposable scenario. Carry the actual identity/state across steps and verify the final outcome. State which manual or unavailable boundaries remain unverified. Mocks and per-Feature test passes only cover the boundaries they actually exercised. Keep draft status for inferred critical steps or missing Feature references, and distinguish a completed map from a verified Journey.

**Done when:** the scenario can be followed end to end, every completion claim has evidence, and blocked handoffs are named.

## 4. Write and hand off

Write the map and update the Journey index, preserving caller formats. Check Feature, contract, test, and evidence links. Keep Feature and implementation documents unchanged unless their edits were independently requested. Report written files, verified sequence and revision/profile, missing Features, inferred steps needing review, manual/unavailable boundaries, and follow-up work.

**Done when:** the Journey is navigable, its actor-to-outcome story is reviewable, and verification limits are explicit.
