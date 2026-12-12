---
name: create-repo-knowledge-base
description: Use when creating a repo knowledge base, creating or maintaining a domain glossary, or recording terminology agreed during design. Find candidate terms in code, resolve naming questions with the user, and link the glossary from agent guidance. Also documents evidenced past decisions and how features are wired.
---

# Create a repo knowledge base

Use `INDEX.md` for new internal navigation indexes; keep the repo-root `README.md` for onboarding. `GLOSSARY.md` contains definitions; use `GLOSSARY-MAP.md` only to link distinct domain glossaries. Feature and Journey entries keep descriptive slugs in their collections. Preserve established custom index names and offer an explicit migration instead of creating a duplicate canonical index.

Choose the documents that serve the request:

| Doc | Question | Read when |
|---|---|---|
| Glossary or glossary map | What does this word mean *here*? | Naming or changing domain types, clarifying a term |
| `docs/adr/NNNN-*.md` | Why is it built this way, and what did we give up? | Before changing something the decision covers |
| `docs/features/<feature>.md` | Where does this feature live and how does a request flow through it? | Before changing or debugging that feature |

The repo's agent guidance links to each with a one-line condition so the detail loads when relevant.

**The evidence rule governs every step:** write only what the code, existing docs, or the user support. A glossary definition, an ADR's rationale, or a feature map's flow that you inferred without evidence is worse than a gap, because agents will act on it. Where evidence is missing, ask; if the user can't answer, record the gap visibly instead of filling it.

For a glossary-only request, follow [the glossary workflow](references/glossary.md) and use steps 6 and 7 for navigation and verification. When a term is settled during authorized design or documentation work, record it in its owning glossary as it is agreed. A request to review terminology can end with findings and questions.

## Step 1: Inventory

- Existing knowledge: `docs/`, `doc/`, `architecture/`, ADR directories (`docs/adr/`, `docs/decisions/`, `doc/architecture/decisions/`), any glossary-like file, wiki links in the README.
- AGENTS.md (or CLAUDE.md) and what it already points to.
- The size and shape of the repo: packages, entry points, number of distinct features.

Existing ADRs are history: never renumber or rewrite them. Extend an existing glossary or ADR directory rather than starting a parallel one.

**Done when** you know what exists, where it lives, and roughly how many features and decisions the repo has.

## Step 2: Agree the scope

Propose which of the three to create, sized to the repo, and confirm with the user (unless they've already said what to create). A small single-purpose tool may need a short glossary and one or two ADRs and no feature maps; a service with several flows benefits from all three. Ask, in the same message, for anything only the user knows: the rationale behind decisions you found evidence of, and terms whose meaning is ambiguous.

## Step 3: Glossary

Follow [the glossary workflow](references/glossary.md) to find terms, resolve ambiguous language, and write in the owning glossary.

**Done when** every entry reflects established usage or an explicit agreement, and unsettled terms appear as open questions in the findings.

## Step 4: ADRs

Follow `references/adr.md` and use `assets/adr-template.md`. Look for decisions already made: framework, datastore, queue, auth, monorepo layout, deliberate oddities explained in comments ("disabled on purpose because…"). For each:

- **Rationale known** (from a comment, an existing doc, a commit message, or the user) → write an ADR with status `accepted`, citing the evidence.
- **Rationale unknown** → do not write an ADR. List it under "Decisions not yet recorded" in `docs/adr/INDEX.md`, with the evidence that the decision exists, so the team can fill it in.

Number new ADRs after the highest existing number. Keep `docs/adr/INDEX.md` as an index of every ADR.

**Done when** every ADR's rationale cites its source, and every unexplained decision you found is in the not-yet-recorded list.

## Step 5: Implementation maps

Follow `references/feature-maps.md`. A feature is a capability a user or another system invokes: a route group, a CLI command, a background job, a pipeline. For each feature worth mapping, trace it from entry point to side effects and write: purpose, entry points, flow, key files (`path` plus symbol), data touched, tests, gotchas, and related ADRs and glossary terms. Every path must exist; read the code to trace the flow rather than guessing from file names.

Use an established implementation-only map directory when available. For a new directory, try `docs/features/`, then `docs/implementation-maps/`. If both hold other content, select a new implementation-only location under `docs/`. List the implementation maps in their directory’s `INDEX.md` (or the established index filename). Preserve functional Feature and Journey entries and their indexes. If a combined document already gives the implementation trace, link to it and skip creating a duplicate. Keep combined documents outside the standalone implementation-map check.

**Done when** each map's flow has been traced through the code, and every path in it exists.

## Step 6: Link from AGENTS.md

Add or update a **Where to look** section in AGENTS.md, one line per doc, each with a condition:

```markdown
## Where to look

- Domain terms: `docs/GLOSSARY.md`. Read before naming new types or when a term is unclear.
- Why things are built this way: `docs/adr/`. Read the relevant ADR before changing what it covers.
- How each feature is wired: `docs/features/`. Read the feature's map before changing or debugging it.
```

Reuse the existing **Where to look** section and preserve unrelated links. Use the actual glossary destination, or the glossary map when it routes readers to distinct vocabularies. If `AGENTS.md` is absent, update the existing agent guidance, such as `CLAUDE.md`. If neither exists, report that there is no guide to link from.

## Step 7: Check, preview, write

1. Run the structural checks against a copy of the repo with the new docs in place:
   ```bash
   python3 scripts/check_knowledge.py <repo>
   ```
   The checker recognizes a glossary map or glossary at the repo root or under `docs/`. Pass `--glossary <repo-relative-path>` to select an established file elsewhere or disambiguate between destinations. Pass `--implementation-dir <repo-relative-path>` if `docs/features/` is reserved for other content or implementation maps live elsewhere. For a glossary or ADRs-only run where `docs/features/` holds functional maps, pass `--implementation-dir docs/implementation-maps`. Resolve findings in scope and report findings outside it. If an established entry style differs from the supported styles, preserve it and report which checks apply.
2. Show the user the file list, the glossary, each ADR's title and rationale source, each feature map's flow, and the not-yet-recorded decisions and open questions.
3. Write when authorized. An explicit request to make the glossary edit or to capture agreed terms during design authorizes those edits. For a preview request, show the proposed changes and wait for acceptance.

**Done when** the files are written, `check_knowledge.py` reports no errors on the real repo, and the user has the list of gaps to fill.

## Reference files

- `references/glossary.md`: initial discovery, targeted updates, context routing, and entry format
- `references/adr.md`: what counts as a decision, the evidence rule for rationale, numbering and status
- `references/feature-maps.md`: choosing features, tracing them, and the map format
- `assets/adr-template.md`: the ADR template
- `scripts/check_knowledge.py`: structural checks for all three, plus AGENTS.md pointers
