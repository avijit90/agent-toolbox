# Writing ADRs

An architecture decision record captures one decision that is hard or costly to reverse: what was decided, why, and what it costs. Its main reader is someone (or some agent) about to undo the decision without knowing why it was made.

## What counts as a decision

- Choices among real alternatives: framework, datastore, queue, auth scheme, API style, deployment model.
- Structural rules: monorepo layout, which module owns what, "only `internal/store` touches the database".
- Deliberate oddities: something that looks wrong but is intentional ("dialect sniffing is disabled because…").

Not decisions: following a framework's defaults, or a library picked for a one-off task with no lasting consequence.

## The evidence rule

Separate implementation or proposal evidence from rationale and decision status. Evidence of implementation can establish the choice itself. Look for rationale in these sources:

- a code comment ("on purpose", "because", "we chose");
- an existing doc, README section, or design note;
- a commit or PR message, if history is available;
- the user.

Cite the reason in the ADR and identify who or what authorized the status at the stated scope. An approved decision record, an explicit instruction in authoritative repo guidance, or a responsible owner's recorded resolution can establish acceptance. A source comment or an implemented change can support the rationale or behavior without establishing agreement. Attribute a user-supplied decision to the user and the scope they stated. Record an explicit proposal as proposed when it is in scope to document it.

When either rationale or decision status lacks support, list the choice under **Decisions not yet recorded** with the observed evidence and what is missing. Preserve historical ADRs that already exist, including their recorded status, and note gaps in the findings. Keep hypotheses and proposed explanations visible as open questions.

## Format

Use `assets/adr-template.md` and replace the example status with the status supported by evidence:

```markdown
# 2. Use BullMQ for label printing

Status: accepted
Date: 2026-12-07
Source: <repo guidance or owner resolution confirming acceptance, and rationale source>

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
- `Status:` is `proposed`, `accepted`, `rejected`, `deprecated`, or `superseded by NNNN`. When a documented decision explicitly supersedes an older one and the edit is authorized, set the old one to `superseded by NNNN` and say so in the new one's Context.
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
