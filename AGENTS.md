# Working in Agent Toolbox

This repository distributes one skill catalog through Claude Code, Codex, OpenCode, Pi, APM and the optional skills installer. Use `create-skill` for skill authoring and `create-plugin` for Claude Code plugin authoring; host bindings stay in their native packaging folders.

## Layout

- Every skill lives once in `skills/<name>/` with its own references, scripts, tests and evals, so it works when installed alone through APM.
- A plugin's agents, commands, output styles and composition evals live in `plugins/<plugin>/`. Never add `agents/`, `commands/`, `output-styles/` or `hooks/` at the repository root: Claude Code loads those into every plugin.
- `.claude-plugin/marketplace.json` lists each plugin's skills, agents, commands and output styles explicitly. A new skill must be listed in exactly one plugin entry (or added to `UNPACKAGED_SKILLS` in `scripts/check_repo.py` with a reason).
- Agents and commands stay thin: they point at a skill with a `${CLAUDE_PLUGIN_ROOT}/skills/<name>/SKILL.md` link, and that skill ships in the same plugin.
- No symlinks; APM skips them. `scripts/check_repo.py` scans distributable content and ignores nested Git checkouts such as `.worktree/`.
- Codex, OpenCode and Pi load the canonical `skills/` tree through their own manifests (`.codex-plugin/`, `.agents/plugins/`, `.opencode/`, `.pi/`, `package.json`). Skill bodies live only in `skills/<name>/`; the one exception is thin `.codex-plugin/skills/<name>/SKILL.md` wrappers that repeat the frontmatter and point at the canonical file (checked by `scripts/check_repo.py`). Never copy or generate a skill body elsewhere, add a second skill folder such as `.agents/skills/`, or add install scripts, runtime downloads or unpinned `npx`/`@latest` calls to packaging.
- `npx skills` (optional) discovers exactly the folders under `skills/`. The upstream `SKILL.md` files bundled in `skills/standard-docs/upstream/` must stay below `standard-docs/SKILL.md` so they are not offered as extra skills. A new skill also goes in `EXPECTED_SKILLS` in `scripts/check_repo.py` and in `docs/installation.md`.

## Releases

Bump `version` in `apm.yml`, every Claude marketplace entry, `.codex-plugin/plugin.json`, `package.json` and any other host manifest that carries one, together, add a `## <version>` section to `CHANGELOG.md`, and tag the merge commit `v<version>`.

## Agent names

Name agents for their role using nouns, not task verbs. For example: `workspace-creator`, `workspace-maintainer`, and `workspace-explorer`. Apply the name consistently to the file name, the agent's `name` frontmatter, the marketplace entry, and invocation examples. Choose the role name before scaffolding so it is correct in the first draft. Verification is an internal workflow role, distinct from the public exploration role.

Skills may use action names such as `create-workspace-repo` or `discover-repo-architecture`. Preserve existing published names unless renaming them is part of the requested scope.

## Documentation names

Use `INDEX.md` for a directory's navigation index. Keep `README.md` for actual repository onboarding, `GLOSSARY.md` for definitions, and `GLOSSARY-MAP.md` for navigation across distinct domain glossaries. Preserve established user-owned layouts and repair links when a requested migration changes names.

## Verification

Run `python3 scripts/validate.py` for the offline suites (use `--only SUITE` for a focused change) and `claude plugin validate . --strict` when the CLI is available. Report live-agent trials separately from deterministic checks. Changes to bundled copies must preserve the synchronization rules in `scripts/check_repo.py`.
