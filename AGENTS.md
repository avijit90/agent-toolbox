# Working in Agent Toolbox

This repository is a Claude Code plugin marketplace and an APM package. Use the `create-skill` and `create-plugin` skills for authoring.

## Layout

- Every skill lives once in `skills/<name>/` with its own references, scripts, tests and evals, so it works when installed alone through APM.
- A plugin's agents, commands, output styles and composition evals live in `plugins/<plugin>/`. Never add `agents/`, `commands/`, `output-styles/` or `hooks/` at the repository root: Claude Code loads those into every plugin.
- `.claude-plugin/marketplace.json` lists each plugin's skills, agents, commands and output styles explicitly. A new skill must be listed in exactly one plugin entry (or added to `UNPACKAGED_SKILLS` in `scripts/check_repo.py` with a reason).
- Agents and commands stay thin: they point at a skill with a `${CLAUDE_PLUGIN_ROOT}/skills/<name>/SKILL.md` link, and that skill ships in the same plugin.
- No symlinks; APM skips them.

## Releases

Bump `version` in `apm.yml` and in every marketplace entry together, add a `## <version>` section to `CHANGELOG.md`, and tag the merge commit `v<version>`.

## Agent names

Name agents for their role using nouns, not task verbs. For example: `workspace-creator`, `workspace-maintainer`, and `workspace-explorer`. Apply the name consistently to the file name, the agent's `name` frontmatter, the marketplace entry, and invocation examples. Choose the role name before scaffolding so it is correct in the first draft. Verification is an internal workflow role, distinct from the public exploration role.

Skills may use action names such as `create-workspace-repo` or `discover-repo-architecture`. Preserve existing published names unless renaming them is part of the requested scope.

## Documentation names

Use `INDEX.md` for a directory's navigation index. Keep `README.md` for actual repository onboarding, `GLOSSARY.md` for definitions, and `GLOSSARY-MAP.md` for navigation across distinct domain glossaries. Preserve established user-owned layouts and repair links when a requested migration changes names.

## Verification

Run `python3 scripts/validate.py` for the offline suites (use `--only SUITE` for a focused change) and `claude plugin validate . --strict` when the CLI is available. Report live-agent trials separately from deterministic checks. Changes to bundled copies must preserve the synchronization rules in `scripts/check_repo.py`.
