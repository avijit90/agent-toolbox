# maintain-agent-instructions: design notes

`components/skills/maintain-agent-instructions` gives one skill the whole lifecycle of a repository's agent instructions: initialize, audit, prune or improve, capture recurring lessons, and evaluate. It replaces two predecessors for this purpose: the `writing-for-agents` skill and Anthropic's `claude-md-management` plugin. Neither needs to be installed. The skill was written from a build brief, and its workflows, rubric, and thresholds are design choices whose effectiveness has not yet been measured.

## Governing decision

Include guidance when it changes an agent's decision, prevents a meaningful error, or saves recurring effort at a reasonable context and upkeep cost. Discoverability is one factor, not a veto. Brevity controls cost; it is not the goal. The skill applies this test to each line through three content kinds: repository expectations, facts available from source, and task-specific reference.

## What was kept and what changed

| Source | Kept | Changed |
|---|---|---|
| `writing-for-agents` | Precise pointers that say when to read their target, progressive disclosure, concrete completion criteria, co-location, pruning, one source of truth | The categorical rule against caching cheap lookups gave way to the decision-value test. Writing techniques (leading words, positive phrasing) are treated as hypotheses to test, not guarantees |
| `claude-md-management` overview and `revise-claude-md` | Audit and session-learning capture in one lifecycle; selective, recurring lessons | Lessons are reconciled with existing lines instead of always appended |
| `claude-md-improver` | Evidence-based assessment and reviewable changes | Correction, deletion, and restructuring are allowed. An edit request needs no second confirmation; an audit alone never edits |
| `claude-md-improver` quality criteria | Correctness, actionability, conciseness | Section-coverage scoring gave way to decision value. Unverified dimensions and readiness blockers were added. Behavioral evaluation is kept separate |

No upstream text is copied, so this component is not listed among the adapted components that must carry an upstream license.

## Runtime loading was verified, not assumed

`references/runtime-loading.md` records how Claude Code and Codex load instruction files, checked against their documentation on 2026-12-12. Two facts shaped the design:

- Claude Code reads `AGENTS.md` on its own only when no `CLAUDE.md` exists. Its `@` imports are expanded at launch, so an import saves no context. The supported adapter is therefore a `CLAUDE.md` that imports `@AGENTS.md`.
- Codex has no import syntax and stops loading at 32 KiB by default. Neither runtime documents loading nested `AGENTS.md` files below the working directory. So package guidance in a monorepo gets a conditional pointer from the root as well as its nested file.

The skill tells the agent to re-check before relying on any other runtime or a newer version.

## Relationship to create-repo-docs and maintain-repo-docs

The two older skills overlap with this one. Both cover README and `docs/` as well as agent files. Both also use a different rubric (A–F grades with a 150/200-line budget), and `maintain-repo-docs` asks for approval before applying fixes. This skill deliberately covers instruction files only: it sets no line limit, treats an edit request as authorization, and adds behavioral evaluation.

All three skills ship side by side for now, and this one belongs to no plugin. Adding it to `workspace-kit` next to the other two would give one host overlapping skills that compete for the same requests. Retiring or narrowing the older skills is a separate decision.

## Evaluation status

The offline suite (`maintain-agent-instructions-contract`) tests the inventory script and proves the eval grader rejects specific defects. No live skill or instruction trials have been run, so effectiveness is unmeasured. `evals/README.md` explains how to run a trial and where results belong.
