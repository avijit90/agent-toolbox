---
name: setup-repo-knowledge
description: Set up a repository's knowledge base under docs/, built from evidence in the code: a GLOSSARY.md of domain terms, ADRs for decisions already made (docs/adr/), and feature maps showing how each feature is wired (docs/features/), all linked from AGENTS.md with a note on when to read each. Use when the user asks for a glossary, ADRs or architecture decision records, feature maps, a docs/ knowledge base, or "document the domain/decisions/features", or when AGENTS.md is getting too long and needs somewhere deeper to point.
---

# Set up repo knowledge

Create three kinds of doc under `docs/`, each answering one question an agent (or a new teammate) has to answer before changing code safely:

| Doc | Question | Read when |
|---|---|---|
| `docs/GLOSSARY.md` | What does this word mean *here*? | Naming things, reading domain code, talking to the user about the domain |
| `docs/adr/NNNN-*.md` | Why is it built this way, and what did we give up? | Before changing something the decision covers |
| `docs/features/<feature>.md` | Where does this feature live and how does a request flow through it? | Before changing or debugging that feature |

AGENTS.md links to each with a one-line condition. The detail lives in `docs/` and loads only when relevant, so AGENTS.md stays lean.

**The evidence rule governs every step:** write only what the code, existing docs, or the user support. A glossary definition, an ADR's rationale, or a feature map's flow that you inferred without evidence is worse than a gap, because agents will act on it. Where evidence is missing, ask; if the user can't answer, record the gap visibly instead of filling it.

## Step 1: Inventory

- Existing knowledge: `docs/`, `doc/`, `architecture/`, ADR directories (`docs/adr/`, `docs/decisions/`, `doc/architecture/decisions/`), any glossary-like file, wiki links in the README.
- AGENTS.md (or CLAUDE.md) and what it already points to.
- The size and shape of the repo: packages, entry points, number of distinct features.

Existing ADRs are history: never renumber or rewrite them. Extend an existing glossary or ADR directory rather than starting a parallel one.

**Done when** you know what exists, where it lives, and roughly how many features and decisions the repo has.

## Step 2: Agree the scope

Propose which of the three to create, sized to the repo, and confirm with the user (unless they've already said what to create). A small single-purpose tool may need a short glossary and one or two ADRs and no feature maps; a service with several flows benefits from all three. Ask, in the same message, for anything only the user knows: the rationale behind decisions you found evidence of, and terms whose meaning is ambiguous.

## Step 3: Glossary

Follow `references/glossary.md`. Harvest candidate terms from domain types, table and queue names, enum values, API resources, CLI commands, and the README. Keep a term only if it has a project-specific meaning, an agent might misuse it, or it has aliases. Define each in one sentence in the project's own terms, note aliases and confusable terms, and point at where it lives in code.

**Done when** every kept term has a definition traceable to code or docs, and ambiguous terms are either resolved by the user or listed as open questions.

## Step 4: ADRs

Follow `references/adr.md` and use `assets/adr-template.md`. Look for decisions already made: framework, datastore, queue, auth, monorepo layout, deliberate oddities explained in comments ("disabled on purpose because…"). For each:

- **Rationale known** (from a comment, an existing doc, a commit message, or the user) → write an ADR with status `accepted`, citing the evidence.
- **Rationale unknown** → do not write an ADR. List it under "Decisions not yet recorded" in `docs/adr/README.md`, with the evidence that the decision exists, so the team can fill it in.

Number new ADRs after the highest existing number. Keep `docs/adr/README.md` as an index of every ADR.

**Done when** every ADR's rationale cites its source, and every unexplained decision you found is in the not-yet-recorded list.

## Step 5: Feature maps

Follow `references/feature-maps.md`. A feature is a capability a user or another system invokes: a route group, a CLI command, a background job, a pipeline. For each feature worth mapping, trace it from entry point to side effects and write: purpose, entry points, flow, key files (`path` plus symbol), data touched, tests, gotchas, and related ADRs and glossary terms. Every path must exist; read the code to trace the flow rather than guessing from file names.

Add `docs/features/README.md` listing each map with a one-line summary.

**Done when** each map's flow has been traced through the code, and every path in it exists.

## Step 6: Link from AGENTS.md

Add or update a **Where to look** section in AGENTS.md, one line per doc, each with a condition:

```markdown
## Where to look

- Domain terms: `docs/GLOSSARY.md`. Read before naming new types or when a term is unclear.
- Why things are built this way: `docs/adr/`. Read the relevant ADR before changing what it covers.
- How each feature is wired: `docs/features/`. Read the feature's map before changing or debugging it.
```

Don't paste glossary entries, ADR content, or feature maps into AGENTS.md. If there is no AGENTS.md, suggest the `init-repo-docs` skill and put the pointers in whatever agent file exists.

## Step 7: Check, preview, write

1. Run the structural checks against a copy of the repo with the new docs in place:
   ```bash
   python3 scripts/check_knowledge.py <repo>
   ```
   Fix every error (numbering, index entries, missing sections, paths that don't exist, missing AGENTS.md pointers, broken links).
2. Show the user the file list, the glossary, each ADR's title and rationale source, each feature map's flow, and the not-yet-recorded decisions and open questions.
3. Write after the user accepts; an earlier "go ahead and write them" counts. Don't overwrite existing knowledge files the user hasn't seen the change to.

**Done when** the files are written, `check_knowledge.py` reports no errors on the real repo, and the user has the list of gaps to fill.

## Reference files

- `references/glossary.md`: what makes a term worth defining, and the entry format
- `references/adr.md`: what counts as a decision, the evidence rule for rationale, numbering and status
- `references/feature-maps.md`: choosing features, tracing them, and the map format
- `assets/adr-template.md`: the ADR template
- `scripts/check_knowledge.py`: structural checks for all three, plus AGENTS.md pointers
