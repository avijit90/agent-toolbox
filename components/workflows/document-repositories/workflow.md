---
name: document-repositories
description: Coordinate upstream documentation specialists across checkouts, reconcile overlapping output, and hand back independently reviewable repository documentation.
---

# Document repositories with upstream specialists

Give the coordinator repository URLs or checkouts, a baseline or refresh request, and any publication instructions. A refresh also takes a commit range or PR. This file and [the tool lock](tools.lock) are the golden copy. Target repositories own their resulting docs. Git, Python 3, upstream source access, and an agent with file and process tools are sufficient to start. Running an app or opening a PR requires the relevant runtime or forge access.

## Prepare and dispatch

1. From this directory run `python3 prepare.py <cache-directory>`. It checks out the upstream sources at the locked commits and prints the local entry files. Supply that listing and the workflow revision to each worker. Reading an entry and following its referenced resources is the portable invocation when a host has no native command. Distinguish this from running a host integration. To upgrade a tool, review its upstream changes, revise its pin and paths in the golden copy, then prepare a fresh cache or reuse the existing one.
2. Assign every target to one worker with its clean, isolated branch, source revision, allowed publication actions and review destination. On refresh, reuse the review branch and route only affected artifacts. Preserve existing instructions and historical decisions. The coordinator handles setup, work allocation and read-only review. Only assigned workers run the workflow, edit target files and publish their changes.
3. Workers read the locked entry files for their assignments. Inspect entry points, tests, manifests, CI, existing docs and relevant history once. Match each requested output to its existing home. When the repo has several applications, inventory their boundaries first. When a source is missing, report the gap instead of silently replacing the specialist with a generic prompt.

## Route the outputs

| Output | Upstream entry in the tool lock | Steering and acceptance |
|---|---|---|
| Conventions | Every's `repo-research-analyst`, patterns scope | Keep evidenced rules and label repeated practices as observed. Reuse existing contributor guidance and link examples and enforcement. |
| README and ADRs | Addy Osmani's `documentation-and-adrs` | Test the shortest safe onboarding path. Preserve decision numbering and status. For retrospective records, require evidence of rationale and agreement. Keep unresolved candidates in the report. |
| Glossary | Matt Pocock's `domain-modeling` | Seed candidates from discovery. Retain established domain language and context-specific meanings. Report disagreements requiring a domain owner. |
| Functional feature maps | Lauren Tan's pstack `create-verification-skill` or `maintain-verification-skill` | Cover observable capabilities and how to exercise them. Reuse the existing canonical map and safe local harness. A repo-local verification skill or minimal helper belongs only where it serves the target. Record what actually ran, expected outcomes, unexercised surfaces and prerequisites. Distinguish runtime regressions from stale documentation. |
| C3 components and selected C4 code views | Microsoft HVE Core's `c4-architecture`, Mermaid renderer | Explicitly request Level 3 per relevant container and Level 4 for a named, consequential component. Embed fenced Mermaid inside the owning Markdown and link the source proving nodes and edges. Include C1/C2 links when useful. Sequence and dynamic diagrams are outside this workflow. |
| AGENTS.md | Sentry's `agents-md` | Reconcile commands, agent-specific constraints and pointers after other docs settle. Preserve working repo-specific guidance and existing import/alias layouts. |
| Refresh and prune | Addy's drift procedure; Garry Tan's `document-release` diagram/entity drift checks | Compare the diff with existing claims. Use the appropriate specialist to repair a finding. Restrict release procedures to documentation checks. |

For a UI, service, or CLI, prefer local execution using mocks, synthetic inputs, or isolated test data. Keep private case data, contact details, credentials, production mutations and deployments out of documentation runs. For infrastructure and docs-only repos, examine their actual interfaces and validation paths. Verify a plan, fixture, artifact, or documentation journey where appropriate. Report C3/C4 or runtime coverage as inapplicable with the architectural reason when there is no owned application or implementation to diagram.

## Prune, check and review

- Apply the requested diagram levels again after the renderer runs. For a C3/C4 assignment, keep C3, the selected C4, and source links. Give the parent system and container in the heading or a sentence. Link existing C1/C2 views if available. Prune newly drafted C1/C2 views and sample notation diagrams. Use a short key covering only symbols present in the retained views, and preserve any required attribution. Each retained diagram must explain the target's architecture.
- Prune new duplicates, template filler, unsupported claims and incidental plugin output. Keep canonical docs and link to them. Keep the product, release metadata, existing ADR history and unrelated user edits outside the patch.
- Verify relative links, paths, commands, and map coverage against real entry points. Parse or render each new Mermaid block with compatible tooling and inspect its relationships against the code. Report unavailable checks explicitly. Produce one docs diff per repo. Rerunning on unchanged input should preserve accurate material.
- In the PR body or no-change report, list the baseline SHA, golden revision, upstream entries actually used, each output's path or justified gap, observed checks, and any partial results. Open a review PR when authorized. Keep it open for the requester.
- The coordinator reads the diffs and reports. For a correction, change the steering or pins in this golden copy, identify the affected repos, and redispatch workers at the new revision. Workers update their existing branches and PRs. Record which earlier results the change affects. The coordinator never patches a generated target artifact.
