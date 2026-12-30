# Changelog

Versions follow semantic versioning. The version here, in `apm.yml`, every `.claude-plugin/marketplace.json` entry, `.codex-plugin/plugin.json` and `package.json` must match; releases are tagged `v<version>`.

## 1.3.0

- `create-skill` gained `references/pressure-testing.md`, adapted from obra/superpowers `writing-skills` (MIT; see `skills/create-skill/NOTICE.md` and `LICENSE-superpowers.txt`). It adds baseline-first testing, pressure scenarios for rule-enforcing skills, matching the wording of guidance to the kind of failure, and micro-testing wording against a no-guidance control. `SKILL.md` points to it from "Test Cases" and "How to think about improvements".
- New pressure-scenario evals, each combining three or more pressures against a rule: `create-repo-knowledge-base` (invent accepted ADR rationale for click and uv), `create-repo-docs` (invent deploy steps and a Node version, skip the checks), and `maintain-repo-docs` (a 10-line rewrite that must keep the gotchas). With the skill, all six runs passed. Without it, the evidence and nothing-lost rules also held (failures were formats only), so no skill wording changed; the scenarios ship as regression guards with reviewed reference outputs.

## 1.2.0

- `create-plugin` now builds plugins that install on Claude Code, Codex, OpenCode and Pi. Its new `scripts/host_packaging.py` writes every host's packaging from one `skills/` tree: Claude Code `plugin.json`/`marketplace.json`, the Codex plugin and marketplace (with thin entry points when a skill bundles nested `SKILL.md` files), the OpenCode 2.x plugin and the Pi package manifest. `sync` creates and updates it, never overwrites a file it did not write, and writes nothing on a conflict. `check` fails on drift and on any Claude agent or command without its OpenCode and Pi counterpart.
- `create-plugin` gained `references/hosts.md` (per-host packaging, component support, entry-point templates, install commands). Its phases now scaffold, validate, exercise and release on all four hosts.
- `create-skill` registers a finished skill with all four hosts through the same script.
- Documentation describes the per-host packaging directly; wording from the pre-1.0 layout is gone.
- New offline suite `create-plugin-host-packaging`, with native discovery checks in Claude Code, Codex, OpenCode and Pi when their CLIs are installed, and three mutants for it.

## 1.1.0

- Added `cleanup-merged-worktree`: verify the merged PR and local state, fast-forward the local default from remote, then remove the selected clean worktree and local branch. It uses `gh` for GitHub or a Bitbucket CLI discovered on the machine, and escalates CLI failures and conflicts.
- Listed it once, as a standalone skill, in the `workspace-kit` plugin, and added it to the APM, Codex, OpenCode, Pi and `npx skills` catalogs (20 skills).
- `scripts/check_repo.py` keeps the exact workspace-kit inventory: lifecycle, its dependencies and the declared standalone skills.
- The `v1.1.0` tag is published only after this change merges.

## 1.0.0

First release as a Claude Code plugin marketplace and APM package.

- Skills live in `skills/`; each plugin's agents, commands and output styles live in `plugins/<plugin>/`.
- `.claude-plugin/marketplace.json` lists each plugin's components directly (`strict: false`).
- `apm.yml` installs the skills with APM from a git tag.
- `create-plugin` authors Claude Code plugins and covers releasing them.
- Native Codex, OpenCode and Pi packaging loads the same `skills/` tree, and `docs/installation.md` compares every route.
- OpenCode includes native workspace coordinators, four commands, the shared grader and output-style approximations. Pi includes four prompt templates and reports partial results when independent delegation is unavailable.
- Codex entry points and explicit OpenCode/Pi discovery keep vendored upstream skills out of the public catalog. Package archives exclude local worktrees and validation state.
- Documented `npx skills` as an optional installer that reads this repository from Git or a local checkout. It is not published to npm or registered anywhere; docs pin the CLI version and the release tag.
- `scripts/check_repo.py` now checks host manifests and versions, the exact `npx skills` skill set, and that docs pin versions. Its symlink scan ignores nested Git checkouts such as `.worktree/`.
