# Provenance and changes

This component is a modified copy of Anthropic's `skill-creator` skill.

- **Source:** https://github.com/anthropics/claude-plugins-official, path `plugins/skill-creator/skills/skill-creator/`
- **Commit:** `669039194fe272fe458c3c112cb6441b6dcc25a2`
- **Copyright:** Anthropic, PBC
- **License:** Apache License 2.0, see [`LICENSE.txt`](./LICENSE.txt) (copied unchanged from the source)

## What was changed (2026-12-07)

The upstream skill drives one CLI directly. This copy runs description optimization through a backend contract, so an adapter for any host's CLI (Claude Code, Codex, OpenCode or Pi) can drive it.

- **Backend contract (new):** `scripts/agent_backend.py` and `references/backend-contract.md`. Description optimization reaches a live agent through an adapter command (`--backend-command` or `SKILL_EVAL_COMMAND`) that speaks JSON over stdin/stdout, instead of launching a specific vendor CLI.
- **`scripts/run_eval.py` (rewritten):** trigger probes go through the contract. The upstream version wrote a temporary command file into a harness config directory and parsed that harness's stream output; that logic belongs in an adapter. Backend failures are now counted separately and never scored as a trigger miss (upstream counted a failed probe as "did not trigger", which silently passes negative queries).
- **`scripts/improve_description.py`, `scripts/run_loop.py` (modified):** completions go through the contract; the loop stops if any query has no successful probe.
- **`SKILL.md` (modified):** product-specific wording generalized so the instructions apply on Claude Code, Codex, OpenCode and Pi; the host-specific sections were generalized into `references/host-capabilities.md` (new); the description-optimization steps now require a configured backend.
- **Wording only:** `scripts/generate_report.py`, `eval-viewer/viewer.html`, `references/schemas.md` (a model-ID example and a timing-capture note).
- **Tests (new):** `tests/fake_backend.py`, `tests/test_backend.py`.

Unchanged from upstream: `agents/`, `assets/eval_review.html`, `eval-viewer/generate_review.py`, `scripts/aggregate_benchmark.py`, `scripts/package_skill.py`, `scripts/quick_validate.py`, `scripts/utils.py`, `scripts/__init__.py`.

## Second source: superpowers `writing-skills` (2026-12-30)

`references/pressure-testing.md` adapts ideas from obra/superpowers' `writing-skills` skill.

- **Source:** https://github.com/obra/superpowers, path `skills/writing-skills/` (`SKILL.md`, `references/testing-skills-with-subagents.md`, `references/bulletproofing.md`)
- **Commit:** `522986dabe61efd8bee711a6ffe30df679cf6195`
- **Copyright:** Jesse Vincent
- **License:** MIT, see [`LICENSE-superpowers.txt`](./LICENSE-superpowers.txt) (copied unchanged from the source)

What was taken and how it changed:

- Baseline-first testing ("watch it fail"), skill types and how to test each, pressure scenarios and pressure types, "match the form to the failure", micro-testing wording with a no-guidance control, and closing loopholes with verbatim justifications and red flags.
- Rewritten for this skill's eval loop: pressure scenarios are ordinary eval prompts with assertions decided before the first run, and passing is defined by what the rule protects rather than by obedience to the user. Upstream's dependency on a separate test-driven-development skill, its A/B/C quiz format, and its "delete means delete" absolutes were not carried over.
- `SKILL.md` gained pointers to the reference in "Test Cases" and "How to think about improvements".

## Updating from upstream

Diff the source path at a newer commit against the commit above, apply changes to the unchanged files directly, and re-apply the adaptations listed here to the modified ones. Run `python3 scripts/validate.py --only skill-creator-backend --only catalog-static` afterwards.
