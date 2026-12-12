# Writing ADRs

An architecture decision record captures one decision that is hard or costly to reverse: what was decided, why, and what it costs. Its main reader is someone (or some agent) about to undo the decision without knowing why it was made.

## What counts as a decision

- Choices among real alternatives: framework, datastore, queue, auth scheme, API style, deployment model.
- Structural rules: monorepo layout, which module owns what, "only `internal/store` touches the database".
- Deliberate oddities: something that looks wrong but is intentional ("dialect sniffing is disabled because…").

Not decisions: following a framework's defaults, or a library picked for a one-off task with no lasting consequence.

## The evidence rule

The rationale is the valuable part, and the part most often invented. Write an ADR only when the rationale has a source:

- a code comment ("on purpose", "because", "we chose");
- an existing doc, README section, or design note;
- a commit or PR message, if history is available;
- the user.

Cite the source in the ADR (`Source: comment in src/csvl/transform.py`). When a decision clearly exists but its rationale has no source, don't write an ADR; list it in the index under **Decisions not yet recorded** with the evidence that it exists. A guessed rationale ("probably chosen for performance") will be read as fact.

## Format

Use `assets/adr-template.md`:

```markdown
# 2. Use BullMQ for label printing

Status: accepted
Date: 2026-12-07
Source: team decision, recorded from <who/where>

## Context

<The forces at play: what problem needed solving, what constraints applied.>

## Decision

<What was decided, in one or two sentences, in the active voice.>

## Consequences

<What becomes easier, what becomes harder, what we now depend on. Include the downsides.>
```

## Numbering and status

- Files are `docs/adr/NNNN-kebab-case-title.md`, four digits, with unique identities. Start a new collection at `0001`; preserve existing numbering, including historical `0000` or gaps. The title line is `# N. Title` with the same number. Gaps are a review note, not a reason to rewrite history.
- New ADRs take the next number after the highest existing one. Never renumber existing ADRs.
- `Status:` is `proposed`, `accepted`, `rejected`, `deprecated`, or `superseded by NNNN`. When a new ADR replaces an old one, set the old one to `superseded by NNNN` and say so in the new one's Context.
- Existing ADRs are history. Allowed edits: the status line, a renamed path or command name, and an appended dated `Update:` line when a consequence has played out. Never rewrite the context, decision, or rationale.
- Date new ADRs with today's date; for decisions recorded after the fact, say so in Context ("recorded retroactively; decision made before this repo's history").

## The index

`docs/adr/INDEX.md` lists every ADR as a link with its status, then the decisions not yet recorded:

```markdown
# Architecture decisions

| ADR | Status |
|---|---|
| [1. Use Fastify](0001-use-fastify.md) | accepted |
| [2. Use BullMQ for label printing](0002-use-bullmq-for-label-printing.md) | accepted |

## Decisions not yet recorded

- **Redis on localhost:6379, hardcoded**: `src/jobs/queue.ts`, `src/jobs/worker.ts`. Rationale unknown.
```
