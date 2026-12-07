---
name: draft-repo-instructions
description: Drafts repository guidance in AGENTS.md for coding agents. Use when the user asks to draft, bootstrap, generate, write, or scaffold an AGENTS.md (or asks to document a repo's conventions, commands, and architecture for agents). Detects the build stack, auto-fills the Commands section, then interactively prompts the user for Purpose, Features, Architecture, Gotchas, and Conventions selection. Harness-neutral - works in any coding-agent session; assumes no proprietary command dispatch or question UI.
---

# Drafting repository guidance (AGENTS.md)

You are guiding the user through drafting an AGENTS.md file for the current repo. The output is a single AGENTS.md at the repo root, with the 7 standard sections, capped at 150 lines.

## Bundled references

This skill is self-contained: it carries its own resources and works when selected on its own, with no dispatching step that pre-injects content. Everything is inside this component, referenced by repository-relative paths:

- `references/AGENTS.md.template` — the structural skeleton with placeholder tokens.
- `references/conventions.md` — the canonical org conventions list, presented to the user in Step 4.
- `references/section-guides.md` — what good looks like per section (consult for the prose prompts).
- `references/feature-detection.md` — stack-detection and command-extraction heuristics (consult for Steps 1–2).
- `references/example-agents-md.md` — an exemplar produced by this workflow.

Read them with your file-reading tool, using paths relative to this skill's directory (the harness resolves relative paths against the skill location when a skill is loaded).

## Flow

### Step 1 — Detect the build stack

Search the working directory for manifest files, in this order (use your file-search tooling — glob or equivalent):

- `package.json` (Node)
- `pom.xml`, `build.gradle`, `build.gradle.kts` (JVM)
- `pyproject.toml`, `setup.py`, `requirements.txt` (Python)
- `Cargo.toml` (Rust)
- `go.mod` (Go)
- `Gemfile` (Ruby)

If **none** are present: warn the user, ask "What does this repo build with?", and accept their answer as a starting point for Commands.

If **multiple** are present (e.g., Node + Python): ask the user, in plain conversation, which to document — or "both" for a dual-stack repo.

### Step 2 — Draft the Commands section from detected files

For each detected stack, extract real commands. Examples:

- Node: read `package.json` scripts; populate `npm install`, `npm test`, `npm run build`, `npm start` from what's actually defined.
- JVM (Maven): if `mvnw` + `.mvn/wrapper/` present, use `./mvnw clean install`, `./mvnw test`, `./mvnw spring-boot:run`. Otherwise use `mvn clean install`, `mvn test`, `mvn spring-boot:run` (if Spring detected).
- Python (pyproject): `pip install -e .`, `pytest`, `python -m <module>`.

Auto-detection earns its keep here. If you can't be specific, leave a TODO in the section and prompt the user once.

### Step 3 — Conversational prose prompts (visible in the main conversation)

Ask the user, one at a time, in natural conversation. For per-section guidance on what good looks like, read `references/section-guides.md` (relative to this skill).

1. **Purpose** — "In one or two sentences, what is this repo? Positive definition — what it IS, not what it isn't." If the answer is vague (e.g. "does payments stuff"), prompt once for sharper text. Accept whatever they give the second time.

2. **Features** — "List the capabilities this service provides. Bullet form, specific. What can a caller actually do?" Cannot be auto-detected; user input is the source of truth.

3. **Architecture** — Draft a starter shape from the repo tree (map the top 2 levels of directories). Show it to the user: "Here's what I see — entry points at `<paths>`, major dirs are `<list>`. Confirm or rewrite."

4. **Gotchas** — "What would a new engineer trip over? Runtime quirks, ordering constraints, deployment idiosyncrasies. Also: what adjacent repos does this one talk to, and where are the boundaries?" One-liner per gotcha.

### Step 4 — Conventions selection (conversational)

Read `references/conventions.md` (relative to this skill). Present its numbered rule list to the user with a header:

"Here is the canonical org conventions list. Which apply to this repo? Reply with the rule numbers (e.g. '1, 2, 5-8, 13'), or 'all' to include everything relevant to the detected stack."

This list is larger than most discrete-choice UIs allow, so it MUST be asked conversationally. Parse their reply, extract the rules they named, and inline those rule TEXTS (not just numbers) into the Conventions section as bullets. Curate the wording for the repo's stack — drop irrelevant references (e.g., no React rules in a backend service).

### Step 5 — Assemble and preview

Read `references/AGENTS.md.template` (relative to this skill). Substitute each `{{TOKEN}}` in it with the gathered content and produce the final AGENTS.md.

**Reference section:** auto-list `docs/` subdirectories if present. Otherwise prompt: "Do you have an existing `docs/` folder I should index? If not, leave Reference as a TODO."

Print the assembled AGENTS.md in the conversation as a preview. Do not write the file yet.

### Step 6 — Accept or reject

Ask the user, conversationally: "Write this to AGENTS.md, or cancel?" On accept, write the file at the repo root. On cancel, exit without writing.

## Constraints

- Final file must be ≤150 lines including headers and blank lines. If the draft exceeds, prune the longest sections (likely Conventions or Features) and re-preview before asking accept/reject.
- Section headers MUST be exactly: `## Purpose`, `## Features`, `## Architecture`, `## Commands`, `## Gotchas`, `## Conventions`, `## Reference`. The auditor relies on these for section-replacement.
- Do NOT auto-fill Features. Always ask the user.
- Ask all prose questions conversationally; do not assume a proprietary question UI exists.
- Do NOT @import or otherwise reference the canonical conventions file from the produced AGENTS.md as a pointer — inline the curated subset.
- The final file targets `AGENTS.md` at the repo root. If the repo already has one, confirm with the user before overwriting.

## On cancellation

If the user cancels at any point, exit cleanly. Do not write a partial file.

## Additional references

- See `references/section-guides.md` for what good looks like per section.
- See `references/feature-detection.md` for the heuristics used in Step 1–2.
- See `references/example-agents-md.md` for an exemplar.
