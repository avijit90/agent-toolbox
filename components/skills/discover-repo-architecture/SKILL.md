---
name: discover-repo-architecture
description: Understand architecture, conventions, recorded decisions, and anomalies in an existing repo or related repos before deciding what to document. Use for codebase orientation, architecture discovery, unexpected inconsistencies, or asking how a system fits together and why it was built that way. Read-only report in chat by default; use the documentation or mapping skills when asked to save or change docs.
---

# Discover repo architecture

Explain the system as it exists, with evidence a contributor can follow. Required capabilities: read local files and Git state/history; connected PR or issue access is optional and its absence limits rationale coverage. No workspace or installed setup skill is required.

Keep target worktrees unchanged. Do not generate docs, scripts, indexes, local overrides, or a new harness during discovery. Do not install dependencies, clone missing repos, switch branches, fetch, or run commands that write into the target. Use existing tests only when they can run in disposable state outside the target and are needed to resolve an uncertainty. Read-only discovery is not an authorization to apply recommendations or publish messages.

## 1. Establish scope and evidence

Use the repo or related group the user selected. If the scope is unclear, inspect the current repo first and state that assumption. Read active instructions, the glossary, and existing architecture docs. For a multi-repo workspace, follow its committed map and any ignored local overrides; validate checkout roots and remotes with Git. A missing or stale override is a coverage gap, not permission to use a different checkout silently.

Record each selected repo's branch, HEAD revision, and initial status, including existing uncommitted changes. Distinguish observations of dirty files from claims about the committed revision. Identify unavailable repos, shallow history, inaccessible hosted discussions, and excluded areas. Stay within scope and skip generated dependency trees and build output. Do not expose credentials from remotes or configuration.

**Done when:** scope, revisions, dirty-state limits, available evidence, and exclusions are explicit.

## 2. Recover structure and trace a flow

Start with README and architecture docs, package/build manifests, CI, deployment configuration, tests, and public entry points. Check descriptions against source. Identify the major components, responsibilities, data stores, and external dependencies that matter to the selected question; a directory listing alone does not establish architecture.

Trace one representative flow from a real entry point through calls and side effects. For related repos, follow a concrete API, event, data, or package boundary into the receiving side; cite both endpoints and the shared contract or payload. Distinguish a deployment boundary from a code import. If a receiver or contract is unavailable, stop the trace there and report the gap. Separate source-supported paths, documented intent, and runtime observations; passing tests do not establish deployed behavior.

**Done when:** the reader can follow a concrete flow through the named components and see where evidence ends.

## 3. Identify conventions, exceptions, and anomalies

Look for recurring patterns across representative modules: boundaries, naming, validation, errors, configuration, tests, and dependency direction. Cite examples rather than treating a single occurrence as a convention. Identify what actually enforces a rule: lint, build, tests, or a CI job. Distinguish configured enforcement from an observed passing check, and state when a convention is merely documented or inferred.

For multiple repos, mark each convention shared or repo-specific. Show meaningful exceptions, their effects on the traced flow, and whether a source explains them. Do not impose one repo's conventions on another.

Surface evidence-backed anomalies: a convention bypass, an unexpected dependency, conflicting decisions, docs that disagree with source, or mismatched contracts across a boundary. For each, cite the expected rule and observed difference, explain the practical impact, and classify it as a documented exception, suspected drift or defect, conflicting evidence, or unknown intent. Distinguish a source-backed contradiction from a runtime-confirmed failure. An unusual implementation alone does not establish a bug or justify a new rule.

**Done when:** conventions have examples and enforcement status, relevant exceptions are accounted for, and anomalies have evidence, impact, classification, and any unresolved intent.

## 4. Recover decisions without inventing reasons

Read relevant ADRs and RFCs, check status and supersession, and search decision-bearing history (`git log`, targeted `git show` or `git blame`). Inspect linked PRs and issues when accessible. A dependency or implementation proves a choice exists; it does not establish why someone made it.

For each material choice, cite its implementation separately from its rationale source. Record rationale as **known**, **unknown**, or **inferred**. Known rationale requires a decision record, maintainer discussion, meaningful commit message, comment, or user statement that actually explains the reason. Label hypotheses as inference and never convert them into accepted ADRs. Unavailable history or hosted evidence stays a visible limitation; it does not prove no rationale exists anywhere.

Treat agreement as a separate claim from implementation and rationale. Cite an ADR's actual status and scope, follow supersession links, and distinguish accepted, proposed, rejected, and superseded decisions. For an RFC, PR, or issue, look for an explicit resolution by the responsible owner; a merged implementation alone proves neither architectural agreement nor its reason. Attribute user statements to the user and their stated scope; do not infer team-wide agreement. With no clear resolution, report agreement as unknown. A comment may explain a choice without making it an accepted project convention.

**Done when:** observed choices have a cited explanation or rationale gap, and every agreement claim has explicit status and authority evidence or is marked unknown.

## 5. Report and hand off

Return a concise report in chat by default:

- scope, branches/revisions, dirty state, exclusions, and evidence limits;
- component responsibilities and the representative flow, with source paths and symbols;
- recurring conventions, enforcement evidence, shared/local scope, and exceptions;
- anomalies with the expected rule, observed difference, impact, classification, and unresolved intent;
- material choices, separate implementation and rationale citations, agreement status/scope, and unknown or inferred reasons;
- coverage gaps and the next useful action, if any;
- final worktree comparison showing discovery made no changes, including untracked files. Compare relevant file content as well as Git status when pre-existing dirty files could conceal edits.

Use file/line references for local evidence and revision links for hosted evidence. A concise diagram can help when it explains an evidenced boundary. Avoid exhaustive inventories that obscure the user's question.

When the user asks to save findings, route to the smallest relevant job: `create-repo-docs` for entry points and established conventions; `create-repo-knowledge-base` for domain terms, evidenced decisions, and implementation traces; Feature maps for supported behavior and its proof; Journey maps for actor-to-outcome handoffs across existing Features. Use their update or maintenance skills for existing docs. A combined request to discover and document authorizes these phases in the same task without requiring the user to invoke each skill or repeat an existing writing approval. Preserve anomaly findings, proposals, and unresolved intent as gaps; do not turn them into accepted ADRs or established guidance. The discovery phase itself leaves the target unchanged and does not require running the rest of Workspace Kit.

**Done when:** claims have evidence, uncertainty is visible, the target is unchanged, and any proposed writing is clearly a separate requested action.
