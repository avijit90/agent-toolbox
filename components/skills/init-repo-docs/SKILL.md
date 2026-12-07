---
name: init-repo-docs
description: Set up or redo a repository's agent and human docs, AGENTS.md-first. Writes AGENTS.md (everything a coding agent needs to work in the repo), a README.md for people, and a one-line CLAUDE.md that imports AGENTS.md. Use when the user asks to init, bootstrap, generate, or regenerate a README, AGENTS.md, or CLAUDE.md, wants /init-style docs, wants to migrate an existing CLAUDE.md or Cursor/Copilot rules into AGENTS.md, or says their agent docs are missing, stale, or bloated.
---

# Init repo docs

Produce three files at the repository root, each with one job:

| File | Reader | Job |
|---|---|---|
| `AGENTS.md` | coding agents, every session | How to work in this repo: commands, architecture, conventions, gotchas, where to look |
| `README.md` | people | What this is, why it exists, how to install and use it |
| `CLAUDE.md` | one harness that reads CLAUDE.md, not AGENTS.md | Exactly one line: `@AGENTS.md` |

`AGENTS.md` holds the meat. It is loaded into context at the start of every session, and the `@AGENTS.md` import pulls it into the CLAUDE.md-reading harness the same way, so **every line is paid for on every turn**. That is the single idea behind most rules below: be complete about what an agent would get wrong, and ruthless about everything else.

## Step 1: Inventory what exists

Read, without exploring the whole tree yet:

- `README.md`, `AGENTS.md`, `CLAUDE.md` and `CLAUDE.local.md` at the root, and any nested `AGENTS.md`/`CLAUDE.md`;
- other agents' instruction files: `.cursorrules`, `.cursor/rules/`, `.github/copilot-instructions.md`, `.windsurfrules`, `.windsurf/rules/`, `.clinerules`, `GEMINI.md`;
- `docs/` (especially a glossary, ADRs, or feature maps).

Classify each of the three target files as **missing**, **stub** (title or TODO only), or **substantive**. Substantive files are source material: carry forward everything in them that is still true. Never silently drop a gotcha someone wrote down.

**Done when** you can list every existing instruction source and its status.

## Step 2: Survey the repository

Read `references/detection.md` and collect evidence for:

- **commands**: install, build, run, test, *single test*, lint, format, migrate, from manifests, task runners, and CI config;
- **architecture**: entry points, the major modules and how a request or job flows through them, boundaries that matter (only one package may touch the database, generated code you must not edit);
- **conventions** that differ from the language's defaults (from linters, formatters, existing rule files, and visible patterns);
- **gotchas**: required env vars, services that must be running, ordering constraints, surprising behavior documented in comments.

Every command you will write must trace to a file you read (a `package.json` script, a Makefile target, a CI step). Where evidence conflicts with an existing doc, the code wins; note the correction for the summary.

**Done when** each fact you plan to write has a source, and you have a short list of what the code could not tell you.

## Step 3: Ask only what the code can't answer

Ask the user, conversationally, for the gaps from Step 2: typically purpose (if the README doesn't say), gotchas nobody wrote down, team conventions (branching, commits, review), and anything ambiguous. Skip what the user already told you. If the user has said they won't answer or to proceed, don't ask: leave out what you couldn't verify and list it in the summary instead of writing guesses or "unknown" into the files.

## Step 4: Draft AGENTS.md

Follow `references/agents-md.md`. In short:

- Start with one or two sentences on what the repo is, then the sections that have real content: **Commands**, **Architecture**, **Conventions**, **Gotchas**, **Where to look**. Omit a section rather than pad it.
- Apply the test to every line: *would an agent make a mistake without this?* If not, cut it.
- Point, don't paste. Long references, ADRs, a glossary, per-feature notes go in `docs/` and get a one-line pointer saying when to read them.
- Aim for 150 lines or fewer; 200 is the ceiling.

## Step 5: Draft README.md

Follow `references/readme.md`. Keep a substantive README's voice and structure and fix only what is wrong or missing. Give each fact one home: humans get purpose, install, and usage here; agent-only detail stays in AGENTS.md, and README may link to it for contributors.

## Step 6: Write CLAUDE.md as a pointer

`CLAUDE.md` contains exactly:

```markdown
@AGENTS.md
```

If an existing CLAUDE.md has content, everything still true in it must already be in your AGENTS.md draft. Say so explicitly in the preview ("migrated from CLAUDE.md: …"). Personal, machine-specific notes belong in the user's untracked local file, not in AGENTS.md; offer to move them there.

## Step 7: Check, preview, write

1. Write the drafts to a scratch directory (or hold them), then run the deterministic checks against a copy of the repo with the drafts in place:
   ```bash
   python3 scripts/check_docs.py <repo-with-drafts>
   ```
   Fix every error. Treat warnings as prompts to cut or move text.
2. Score the drafts against `references/rubric.md` and fix anything below a B.
3. Show the user each file (or, for a substantive existing file, a diff), plus: what was migrated, what was corrected and why, what was left out for lack of evidence.
4. Write only after the user accepts. If the user already said to write without asking, that counts as acceptance. Never overwrite a substantive file the user hasn't seen the replacement for.

**Done when** the three files are written, `check_docs.py` reports no errors on the real repo, and the user has the summary.

## Step 8: Suggest next steps

Only those that apply, in one short list:

- `docs/` has no glossary, ADRs, or feature maps and the repo is big enough to need them → suggest the docs-setup skill (`setup-repo-knowledge`) if available.
- Other agents' rule files now duplicate AGENTS.md → offer to replace them with pointers too.
- Docs drift as code changes → suggest the `reevaluate-docs` skill after large changes, or at the end of a session to capture what was learned.

## Reference files

- `references/detection.md`: where commands, conventions, and gotchas hide, per ecosystem
- `references/agents-md.md`: what belongs in AGENTS.md, what doesn't, and a skeleton
- `references/readme.md`: README structure and what to leave out
- `references/rubric.md`: the scoring rubric, also used by the evals
- `scripts/check_docs.py`: deterministic checks (pointer, length, placeholders, links, commands, filler, tree dumps, duplication)
