---
name: audit-feature-maps
description: Audit existing behavior-level Feature maps for missing capabilities, drift, broken links, and verification gaps. Produce evidence-backed findings without editing maps or product code; use update-feature-maps to apply corrections.
---

# Audit Feature maps

Read [references/map-contract.md](references/map-contract.md). Audit is report-only: inspect source and exercise behavior with existing tools, but leave tracked maps, indexes, verification tools, and product code unchanged. Put requested reports in the requested location; otherwise return the report in the response. Disposable runtime state and evidence are permitted, while the source tree stays unchanged.

## 1. Establish the audit universe

Read caller instructions, glossary, maps, indexes, and selected repos. Record the map set and revision of each available repo. Inspect index entries against actual files for missing, duplicated, retired, or broken entries. If the request targets implementation-only maps, identify the different contract rather than grading them as broken functional maps.

Honor a targeted request. For a full audit, account for every entry and inspect supported interfaces for unmapped capabilities; source-backed candidates are coverage findings, not automatically new Features. Missing repos or runtime prerequisites limit the audit, not the existence of the Features.

**Done when:** the coverage universe and exclusions are explicit.

## 2. Check each Feature against sources

For each in-scope map, check its consumer-facing behavior, reachable entry points, contract and implementation links, preconditions, proof recipe, and evidence freshness. Support a proposed missing Feature with a concrete interface and source path. Flag granularity ambiguity for review instead of silently redefining identities.

Classify each issue as documentation drift, verification-tool gap, product regression, or unresolved intent. A changed source location can be drift; a failed promised outcome is a possible regression until intent is established. Preserve that distinction in the finding.

**Done when:** every in-scope entry has a source result and each finding has a citation and proposed next action.

## 3. Exercise and preserve evidence

Use existing verification tools in disposable state. For a full audit, exercise every mapped Feature and its documented reachable entry points and relevant variants, reusing setup where practical. A targeted pass reports precisely the paths it covers. Health-check the instance, follow the real consumer path, observe side effects, and retain evidence after cleanup.

Record each path as passed, failed, or unverified with the attempted check and unmet prerequisite. Source review, mocked tests, or a passing adjacent path cannot stand in for missing runtime coverage. If the harness is broken, report the gap; audits do not fix it. Compare the final source-tree state with the initial state to establish that the audit made no tracked edits.

**Done when:** each planned check has a result or blocker, and the audit's own source-tree changes are absent.

## 4. Report

Report scope/revisions; coverage by Feature and entry point; findings ordered by impact, each with map location, category, source/runtime evidence, and suggested correction; runtime artifacts and gaps; and remaining decisions. Use `clean` only for complete source and runtime coverage with no findings. Use `findings` when issues were found and state any incomplete coverage too; use `incomplete` when coverage could not finish without a confirmed finding. Never call a source-only pass clean.

**Done when:** every entry is accounted for and an update task can act on the report without reinterpreting its evidence.
