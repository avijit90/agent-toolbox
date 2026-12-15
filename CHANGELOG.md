# Changelog

Versions follow semantic versioning. The version here, in `apm.yml`, every `.claude-plugin/marketplace.json` entry, `.codex-plugin/plugin.json` and `package.json` must match; releases are tagged `v<version>`.

## 1.0.0

First release as a Claude Code plugin marketplace and APM package.

- Skills moved from `components/skills/` to `skills/`; each plugin's agents, commands and output styles moved to `plugins/<plugin>/`.
- `.claude-plugin/marketplace.json` now lists each plugin's components directly (`strict: false`), replacing `plugin.yaml` files and the generated plugins in `adapters/claude/`.
- Added `apm.yml`, so the skills install with APM from a git tag.
- `create-plugin` now authors Claude Code plugins directly and covers releasing them; its builder is gone.
- Removed the Codex adapter for `standard-docs` and the offline ZIP packages in `dist/standard-docs/`. Install from a tag instead.
- Added native Codex, OpenCode and Pi packaging that loads the same `skills/` tree, and `docs/installation.md` comparing every route.
- OpenCode includes native workspace coordinators, four commands, the shared grader and output-style approximations. Pi includes four prompt templates and reports partial results when independent delegation is unavailable.
- Codex entry points and explicit OpenCode/Pi discovery keep vendored upstream skills out of the public catalog. Package archives exclude local worktrees and validation state.
- Documented `npx skills` as an optional installer that reads this repository from Git or a local checkout. It is not published to npm or registered anywhere; docs pin the CLI version and the release tag.
- `scripts/check_repo.py` now checks host manifests and versions, the exact `npx skills` skill set, and that docs pin versions. Its symlink scan ignores nested Git checkouts such as `.worktree/`.
