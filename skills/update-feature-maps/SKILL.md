---
name: update-feature-maps
description: Update existing behavior-level Feature maps after code, contract, or product changes, or apply Feature audit findings. Preserve Feature identities and links; use create-feature-maps for initial discovery and audit-feature-maps for report-only review.
---

# Update Feature maps

Read [references/map-contract.md](references/map-contract.md) for map boundaries, evidence, and the fallback format. Work with existing caller conventions and maps; this skill does not require another plugin or skill to be installed.

## 1. Locate the change and affected maps

Read caller instructions, the glossary, existing entries and indexes, implementation-map links, and any audit report. Establish the change range from the requested diff, commit, branch, contract change, or supplied finding. If no range is supplied, use the described change and inspect relevant current sources; report that scope rather than inventing a baseline.

Trace changed entry points and dependencies to affected Features. Include linked Journey documents in the impact report, without editing them implicitly. If there are no existing Feature maps, report that prerequisite and point to creation. New behavior found during an update can get a new entry when it is part of the requested change; preserve unaffected maps.

**Done when:** each proposed edit has a change or finding as its reason, and unavailable repos or baselines are recorded.

## 2. Reconcile expectations with current behavior

Read source, contracts, tests, and available acceptance decisions. Classify findings as documentation drift, verification-tool gap, product regression, or unresolved intent. An intentional change supports a map correction. Behavior differing from an established expectation is not, by itself, evidence that the expectation changed.

For unclear intent, preserve the expected behavior and record the discrepancy for review. For a product regression, report the failure with evidence and leave the expectation intact. Updating a citation, reachability note, or current verification result is appropriate; silently weakening a success condition or removing a failing path is not.

**Done when:** corrections have an evidenced rationale and regressions remain visible.

## 3. Apply and verify targeted corrections

Update behavior, entry points, recipes, preconditions, implementation links, and index entries that the change affects. Retain stable IDs. For a split, merge, rename, or removal, preserve provenance and check inbound references; maintain a redirect or retirement note when callers outside the edit scope cannot be repaired. An unavailable linked repo stays an explicit follow-up.

Re-exercise changed recipes with existing tools in disposable state. Cover affected reachable entry points and relevant error, cancellation, and persistence variants. Old proof describes its old revision; it does not prove the new path. When execution is blocked, retain supported facts, mark the changed path unverified, and record the concrete prerequisite. Do not repair product code or build verification infrastructure under a map-update request.

**Done when:** changed paths have fresh scoped evidence or explicit gaps, and links resolve or have documented migration follow-ups.

## 4. Hand off

Report the modified files, preserved/migrated identities, source range, before/after meaning of each correction, executed checks and artifacts, remaining regressions, and impacted Journeys. Keep mapping completion and runtime verification completion separate.

**Done when:** the user can review the corrections and tell what was updated, exercised, and left unresolved.
