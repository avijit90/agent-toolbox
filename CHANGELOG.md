# Changelog

Versions follow semantic versioning. The version here, in `apm.yml` and in every `.claude-plugin/marketplace.json` entry must match; releases are tagged `v<version>`.

## 1.0.0

First release as a Claude Code plugin marketplace and APM package.

- Skills moved from `components/skills/` to `skills/`; each plugin's agents, commands and output styles moved to `plugins/<plugin>/`.
- `.claude-plugin/marketplace.json` now lists each plugin's components directly (`strict: false`), replacing `plugin.yaml` files and the generated plugins in `adapters/claude/`.
- Added `apm.yml`, so the skills install with APM from a git tag.
- `create-plugin` now authors Claude Code plugins directly and covers releasing them; its builder is gone.
- Removed the Codex adapter for `standard-docs` and the offline ZIP packages in `dist/standard-docs/`. Install from a tag instead.
