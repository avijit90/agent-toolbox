---
name: create-feature-maps
description: Discover supported capabilities and create behavior-level Feature maps with entry points, verification recipes, and implementation links. Use for an initial Feature inventory or new Feature entries; use update-feature-maps for existing entries.
---

# Create Feature maps

Discover what a person or another system can do, then write maps that another agent can exercise without rediscovering the implementation. Read [references/map-contract.md](references/map-contract.md) before drafting; it defines boundaries, evidence, and the fallback output shape.

New collection navigation uses `INDEX.md`. Keep descriptive entry names inside the collection; no redundant `feature-` or `journey-` prefix is required. Preserve an established index filename until its explicit migration, updating links in the same change.

## 1. Establish the scope and destination

Read the caller's agent instructions, glossary, existing maps, indexes, and documentation conventions. Identify the selected system, repositories, public interfaces, and requested capabilities. Reuse existing Feature identities and locations; an existing entry belongs to the update workflow. If a material boundary or output destination cannot be inferred, ask about that boundary while inspecting the available sources.

Use the caller's layout. Without one, put functional maps in `docs/feature-maps/`, with `INDEX.md` as the index. Existing `docs/features/` implementation maps retain their own purpose and receive links, not replacement content. A system-spanning map can live in the caller's shared documentation repo; a repo-local invocation only claims discovery within the repositories available to it.

**Done when:** the discovery scope, documentation destination, existing entries, and unavailable sources are explicit.

## 2. Discover candidates through supported interfaces

Inspect routes and API contracts, UI navigation, CLI help, registered MCP tools, library interfaces, event consumers, and their tests as relevant. Read enough implementation to support each proposed capability and distinguish public behavior from helpers. A screen, handler, and database write may support one Feature across several repos.

Build a concise candidate list with purpose, consumer, entry points, and source or test citations. Merge equivalent capabilities with several entry points; split when the caller treats a contract or outcome independently. Surface ambiguous splits for review. Do not turn every endpoint, button, or module into a Feature.

For a named request, detail that scope. For an unbounded request, inventory candidates first and select a manageable initial set with the caller; record the rest as candidates. Explicit authorization to map the full scope means cover it, not an arbitrary sample. Never label a partial inventory exhaustive.

**Done when:** every selected Feature has a source-backed boundary and candidate coverage is reported.

## 3. Draft behavior and proof

Follow the map contract: behavior, supported entry points, concrete driving instructions, observable outcomes, and gotchas. Link separately to source symbols, contracts, tests, and existing implementation maps. Include relevant success, cancellation, permission/error, empty, and persistence behavior; mark unsupported variants rather than inventing them.

Exercise selected behavior with existing repo tools in a disposable environment where available. Verify the resulting state as well as the response or screen, and retain evidence outside cleanup state. Separate source-supported descriptions, test results, and live proof. If runtime prerequisites or the harness are missing, write useful draft entries and name the unverified paths and blockers; building a new harness is a separate task.

**Done when:** each entry has reproducible proof instructions, real evidence for every verification claim, and explicit gaps.

## 4. Write and hand off

Create the selected maps and index in the requested destination. Preserve caller formats, check links and identities, and keep the index accurate. Limit edits to these maps and their navigation links. Report files, mapped/candidate coverage, exercised paths, failures, and remaining questions. A requested creation authorizes writing the maps; ask only for unresolved domain decisions or actions outside that scope.

**Done when:** the written maps are navigable, their evidence limits are visible, and no existing implementation map or product behavior has been rewritten to fit the narrative.
