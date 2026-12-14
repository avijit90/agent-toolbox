# Provenance and changes

This component adapts Anthropic's `claude-md-management` plugin (its `claude-md-improver` skill and `revise-claude-md` command).

- **Source:** https://github.com/anthropics/claude-plugins-official, path `plugins/claude-md-management/`
- **Commit:** `669039194fe272fe458c3c112cb6441b6dcc25a2`
- **Copyright:** Anthropic, PBC
- **License:** Apache License 2.0, see [`LICENSE.txt`](./LICENSE.txt) (copied unchanged from the source)

## What was changed (2026-12-07)

The upstream skill audits one harness's memory file. This component audits a repository's whole doc set with AGENTS.md as the primary agent file, and adds deslopping.

| Upstream | Here |
|---|---|
| `claude-md-improver` workflow: discover → assess → report before updating → targeted updates → apply with approval | `SKILL.md` phases 1–5, same order and the same report-first rule; scope widened to AGENTS.md, README, nested files, other agents' rule files, and `docs/`; a code-checking phase added |
| `references/quality-criteria.md` (100-point rubric, red flags) | Replaced by the A–F rubric shared with `create-repo-docs` (`references/rubric.md`); the upstream criteria (commands, architecture, non-obvious patterns, conciseness, currency, actionability) map onto its criteria 1–6, and its red flags feed `references/slop-patterns.md` |
| `references/update-guidelines.md` | `references/update-guidelines.md`: same what-to-add / what-not-to-add guidance and diff format, retargeted at AGENTS.md and `docs/` |
| Report format in `SKILL.md` | `references/report-format.md`, made exact and checked by `scripts/report_contract.py` |
| `commands/revise-claude-md.md` (session learnings) | `SKILL.md` § Capture learnings |
| `references/templates.md` | Not carried over; `create-repo-docs` owns templates |
| (new) | `references/slop-patterns.md`, `scripts/slop_scan.py`, `scripts/report_contract.py`, `scripts/check_docs.py` (shared with `create-repo-docs`), evals and tests |

Harness-specific user tips (keyboard shortcuts, global memory file locations) were dropped.
