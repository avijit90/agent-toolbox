---
name: document-repositories
description: Coordinate upstream documentation specialists across checkouts, reconcile overlapping output, and hand back independently reviewable repository documentation.
---

# Document repositories with upstream specialists

Give the coordinator repository URLs or checkouts, a baseline, regeneration or refresh request, and any publication instructions. A refresh also takes a commit range or PR. This directory is the golden copy, including the [tool lock](tools.lock) and [document templates](templates.json). Target repositories own their resulting docs. Git, Python 3, upstream source access, and an agent with file and process tools are sufficient to start. Running an app or opening a PR requires the relevant runtime or forge access.

## Prepare and dispatch

1. From this directory run `python3 prepare.py <cache-directory>`. It checks out the upstream sources at the locked commits and prints the local entry files. Supply that listing and the workflow revision to each worker. Reading an entry and following its referenced resources is the portable invocation when a host has no native command. Distinguish this from running a host integration. To upgrade a tool, review its upstream changes, revise its pin and paths in the golden copy, then prepare a fresh cache or reuse the existing one.
2. Assign every target to one worker with its clean, isolated branch, source revision, allowed publication actions and review destination. On refresh, reuse the review branch and route only affected artifacts. Preserve existing instructions and historical decisions. The coordinator handles setup, work allocation and read-only review. Only assigned workers run the workflow, edit target files and publish their changes.
3. Workers read the locked entry files for their assignments. Inspect entry points, tests, manifests, CI, existing docs and relevant history once. Match each requested output to its existing home. When the repo has several applications, inventory their boundaries first. When a source is missing, report the gap instead of silently replacing the specialist with a generic prompt.
4. For regeneration, record the remote base and existing PR head. Start in a clean checkout of that base. Use the original repository material and locked specialists as inputs. Compare against the prior generated output only after producing the new candidate. Before publishing, check again for intervening commits or human edits. Apply the regenerated tree differences to the existing review branch in a normal commit, preserving review history and out-of-scope changes. Record both inputs and the new head.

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

## Shape and navigation

After specialist drafting, apply the named template to **every canonical page for each selected output**. Use a descriptive H1 followed by the exact level-two headings in [templates.json](templates.json), in order. Add short introductions and level-three subsections as needed. For an inapplicable section, give a scoped reason in one line. Preserve historical ADRs, imported documents and machine-required skill wrappers in their native shape. Index their paths and explicitly report these exceptions. A new or rewritten decision record follows the ADR template.

| Page | What the sections should contain |
|---|---|
| README | Purpose and audience in the opening. Quick start has one safe action and expected result. Find an answer routes ordinary reader questions to canonical docs, preferably within two links. Working locally covers environment-specific details or points to a runbook. In product hubs include “Which repo owns this?” |
| AGENTS | Scope and consequential constraints, runnable checks with their working directory, and pointers for changing a particular area. |
| Glossary | Alphabetical terms within each domain, brief definitions and useful aliases. Give scope when the same word has several meanings. |
| ADR index and records | Index by decision title, status and link. In individual records keep decision, rationale, trade-offs and source of authority distinct. Retain historical statuses and supersession links. |
| Conventions | For rules cite the governing guidance or check. For observed practices give examples. Explain where each exception applies. |
| Feature index and task pages | Index by actor goal and familiar UI, API or CLI wording. For each capability give its actor and preconditions, action and result, owning symbols, exercised proof and known gaps. For a small inventory link to anchored task sections in a shared page following the same field order at a lower heading level. The index remains the common entry point. |
| Architecture | Name the system and owned containers. Group C3 diagrams by container and C4 by parent component. Keep fenced Mermaid beside its explanation and give traceable source links. |

### Conciseness and repository scope

From the target root run `python3 <golden-directory>/check_pages.py readme=README.md agents=AGENTS.md …` with every applicable canonical page and its template. The checker enforces H2 structure on standalone pages and reports visible-word, table-row and fenced-line totals. Check inline task fields and exempt legacy formats by inspection. The limits in the templates and checker are **review triggers**. First prune repeated setup, copied glossary/ADR text, oversized examples and needless diagram styling. Keep necessary exceptions, safety constraints and evidence. Rerun after pruning.

In each PR include a distinct **Reading load** result. For every remaining alert report page, measured size versus budget, reader impact, reason retained and a concrete improvement or a reason the size is appropriate. Also flag repetition, buried answers and sprawling ownership even below budget. Surface material alerts in the user handback. Consider repo scope only when supported by evidence such as unrelated independently changed domains or multiple applications forcing unrelated onboarding paths. Explain that evidence and label the boundary question as a hypothesis. Long glossaries, regulatory constraints and long generated diagrams can each have a simpler explanation.

### Coverage and reader check

Build an inventory from real surfaces independently of the draft (routes, actions, commands, jobs, events and integrations as applicable). Reconcile source → documented capability or justified exclusion, then doc → implementation, decision evidence or test. In PR evidence identify the inventory source, mapped items, exemptions and gaps. Keep source-inspected, test-exercised and live-exercised claims distinct. A source file beside a claim establishes traceability; exercise or mark the promised outcome as unverified.

Give a fresh reader the repo root and representative questions about setup, a task, ownership or an architectural decision. Record their link path and answer/evidence or gap. Target two navigation links to the answer; source links supporting the answer can follow it. A structural pass alone cannot establish accuracy or coverage. If a question fails, route the correction through the golden-copy rerun procedure.

For each questioned task, read the assertion in the closest test. State the starting condition, action and user-visible acceptance result. Separate intermediate acknowledgements from downstream outcomes (such as receipt or persistence after reloading). Link the test that actually exercises that boundary and give a safe way to verify what remains, including prerequisites where local proof is unavailable. Replace repeated generic warnings with the specific limit for that task. Keep run SHAs, benchmark counts, template compliance and reviewer transcripts in the PR. Retain durable instructions, source ownership and verification limits in the docs.

When intended policy differs from shipped behavior, state both on the reachable task page and link the authoritative decision and implementation. Check the strength of each verification verb against the assertion (a count, for example, cannot prove membership). Before publishing, remove unfinished result markers and cross-repo boilerplate; include only checks and limitations relevant to that repo.

Where a quick start promises a successful action, exercise the ordinary success branch with a synthetic input. A validation-only test or an intentional early-return fixture may serve a different purpose. If the app has no local launcher, prefer an existing test seam or a small reproducible recipe in disposable local state. Report the observed result and any downstream effects that still require integration proof.

## Prune, check and review

- Apply the requested diagram levels again after the renderer runs. For a C3/C4 assignment, keep C3, the selected C4, and source links. Give the parent system and container in the heading or a sentence. Link existing C1/C2 views if available. Prune newly drafted C1/C2 views and sample notation diagrams. Use a short key covering only symbols present in the retained views, and preserve any required attribution. Each retained diagram must explain the target's architecture.
- Prune new duplicates, template filler, unsupported claims and incidental plugin output. Keep canonical docs and link to them. Keep the product, release metadata, existing ADR history and unrelated user edits outside the patch.
- Verify relative links, paths, commands, and map coverage against real entry points. Parse or render each new Mermaid block with compatible tooling and inspect its relationships against the code. Report unavailable checks explicitly. Produce one docs diff per repo. Rerunning on unchanged input should preserve accurate material.
- In the PR body or no-change report, list the baseline SHA, golden revision, upstream entries actually used, each output's path or justified gap, observed checks, and any partial results. Open a review PR when authorized. Keep it open for the requester.
- The coordinator reads the diffs and reports. For a correction, change the steering or pins in this golden copy, identify the affected repos, and redispatch workers at the new revision. Workers update their existing branches and PRs. Record which earlier results the change affects. The coordinator never patches a generated target artifact.
