# Codex distribution

Agent Toolbox ships its skills to Codex as one native plugin, `agent-toolbox`, exposing exactly 20 top-level skills. Behavior stays canonical in `skills/<name>/SKILL.md`; there are no copied skill bodies, no symlinks and no build step.

| File | Role |
|---|---|
| `.codex-plugin/plugin.json` | Plugin manifest: identity, `"skills": "./.codex-plugin/skills/"`, and Codex `interface` metadata. |
| `.codex-plugin/skills/<name>/SKILL.md` | One thin Codex entry point per canonical skill (20). Same `name` and `description`; the body tells the agent to read `skills/<name>/SKILL.md` and follow it. |
| `.agents/plugins/marketplace.json` | Repo marketplace `agent-toolbox` with one entry whose `source.path` is `./` (the repository root). |

The five Claude Code plugins in `.claude-plugin/marketplace.json` are unchanged. Codex also reads that file as a legacy-compatible marketplace, but it describes Claude components, so use the `.agents` marketplace for Codex.

## Why the entry points exist

Codex scans the manifest's skills path recursively. Pointing it at `skills/` exposed 21 skills when the catalog held 19: the 19 intended ones plus `agents-md` and `documentation-and-adrs`, which are vendored upstream sources under `skills/standard-docs/upstream/` (its `SKILL.md` files for `domain-modeling`, `c4-architecture` and others sit there too). Those are reference inputs for `standard-docs`, not supported skills, and their files and hashes must stay untouched.

On `codex-cli 0.172.0` the manifest `skills` field also accepted an array of directories and still scanned recursively, and a path to a single `SKILL.md` file discovered nothing. So no manifest value selects just the top-level skill files. Only the string form is documented upstream, so this repo uses it. The manifest points at `.codex-plugin/skills/`, whose entries Codex discovers as the plugin's skills, and each entry delegates to the canonical file, so Codex users get the canonical behavior. Relative references inside a canonical skill (`references/`, `scripts/`, other skills) resolve against `skills/<name>/`, which is why the wrapper says to read the file at its real location rather than copying it.

The `.codex-plugin/` layout is kept deliberately. The current official Codex plugin creator still emits it, and a root `plugin.json` could interact with the root-sourced Claude plugins in `.claude-plugin/marketplace.json`.

## Install

Tested with `codex-cli 0.172.0`. Older builds without `codex plugin` are untested.

```bash
codex plugin marketplace add avijit90/agent-toolbox                    # GitHub shorthand, default branch
codex plugin marketplace add avijit90/agent-toolbox --ref <reviewed-ref> # a specific ref (see below)
codex plugin marketplace add /path/to/agent-toolbox                    # local checkout
codex plugin add agent-toolbox@agent-toolbox
codex plugin list
```

`--ref main` tracks a branch: it moves with every merge and is not a pinned, immutable release. For a reproducible install, review the revision first and pass a release tag or a full commit SHA. `codex plugin marketplace add --help` documents `--ref` only as a "Git ref to fetch"; installing from a tag or SHA has not been exercised here, so confirm with `codex plugin list` after installing.

Start a new Codex session after installing. Skills appear namespaced as `agent-toolbox:<skill>`. Update with `codex plugin marketplace upgrade agent-toolbox`; remove with `codex plugin remove agent-toolbox@agent-toolbox`.

To enable the plugin for one repository only, set it in that repo's `.codex/config.toml`:

```toml
[plugins."agent-toolbox@agent-toolbox"]
enabled = true
```

## What is supported

- Skills: exactly 20, the same set that APM installs: `audit-feature-maps`, `audit-journey-maps`, `cleanup-merged-worktree`, `create-feature-maps`, `create-journey-maps`, `create-plugin`, `create-repo-docs`, `create-repo-knowledge-base`, `create-skill`, `create-workspace-repo`, `discover-repo-architecture`, `maintain-agent-instructions`, `maintain-repo-docs`, `remote-session-dispatch`, `standard-docs`, `style-evaluator`, `update-feature-maps`, `update-journey-maps`, `update-workspace-repo`, `workspace-lifecycle`.
- `maintain-agent-instructions`, which the Claude marketplace leaves unpackaged, is included because every top-level skill has a Codex entry point.
- Vendored upstream skills are not supported and are not exposed. `remote-session-dispatch` is installed but needs a host adapter (see Limitations).
- Not supported by this plugin: custom agents, slash commands, output styles, hooks, MCP servers and apps. See Orchestration and Limitations.

## Orchestration

Skills that delegate work (for example `workspace-lifecycle` and `create-skill`) are written against portable capabilities such as fresh-context delegation, not Claude tool names. Codex runs subagents natively when a skill or `AGENTS.md` asks for delegation, so no binding is shipped. When fresh-context delegation is unavailable, `workspace-lifecycle` runs its phases sequentially, reports `self-review` and returns a **partial** result. Self-review is never equivalent to independent completion: only a fresh independent review makes an outcome complete.

This plugin ships skills only. It declares no custom agents, and Codex defines those in `~/.codex/agents/` or a project's `.codex/agents/` (per its subagents documentation), outside what this plugin installs. The Claude `workspace-*` and `style-grader` agents are therefore not carried over, and neither are slash commands.

## Limitations

- **No Claude parity.** Agents, slash commands and output styles from `plugins/*/` are Claude Code components and are not in the Codex plugin. Their skills work; the thin entry points do not exist.
- **`remote-session-dispatch` has no Codex adapter.** The skill states that session storage, process control and remote takeover come from a host adapter, and none ships for Codex. The skill is installed, but remote sessions are unsupported until an adapter is added, and the plugin metadata does not advertise them.
- **Whole checkout is copied.** Because the plugin root is the repository root, installation copies the entire repository (about 37 MB including history for a local source), not only `skills/`.
- **Single umbrella plugin.** This repo ships one Codex plugin with all 20 skills. The five Claude plugin groupings are not mirrored, and no per-skill Codex selection is provided here.
- **No hooks, MCP servers or apps.** None are declared, because none exist in this repository.
- **Versioning.** The manifest version must equal `apm.yml` and the Claude marketplace versions. `tests/test_codex_distribution.py` enforces this, so bump all of them together at each release.
- **Entry points must be kept in sync.** Adding, renaming or removing a top-level skill, or changing its `description`, needs the matching `.codex-plugin/skills/<name>/SKILL.md`. The tests fail when the wrapper set, names or descriptions differ from `skills/`, or when a wrapper grows beyond a pointer. A wrapper is the canonical `name` and `description` plus the fixed read-and-follow body of any existing wrapper.
- **Remote install untested.** The GitHub-shorthand commands depend on this branch being merged. Only the local-path install has been exercised.
- Plugins are not available in the IDE extension; use Codex CLI or the ChatGPT desktop app.

## Verification

```bash
python3 -m unittest tests.test_codex_distribution -v
```

The deterministic tests check the manifest, marketplace entry, path containment, absence of symlinks, wrapper synchronisation with `skills/` (same set, `name` and `description`, pointer to the canonical file, no copied body), version agreement, and that no Claude-only fields are claimed. When `codex` is on `PATH`, one more test installs the plugin into a throwaway `HOME` and `CODEX_HOME`, then runs `codex debug prompt-input` and asserts that the discovered `agent-toolbox:*` skills equal the 20 top-level skills exactly, so an extra or missing skill fails. It makes no model call and reads no real credentials.

Historical verification at 1.0.0 (19 skills), on `codex-cli 0.172.0`: `codex plugin marketplace add`, `codex plugin list` and `codex plugin add` succeeded in isolation, and the rendered prompt listed exactly the 19 `agent-toolbox:*` skills of that catalog and none of the vendored upstream ones.

## References

- Package your plugin: https://developers.openai.com/codex/plugins/build (manifest, marketplace metadata, path rules, `plugin marketplace add`)
- Plugins: https://developers.openai.com/codex/plugins
- Agent skills: https://developers.openai.com/codex/skills
- Subagents and custom agents: https://developers.openai.com/codex/subagents
- Reference upstream manifest: obra/superpowers 6.3.0, https://github.com/obra/superpowers (`.codex-plugin/plugin.json` uses a `"skills"` path and an `interface` block; read from the copy in the official Codex plugin cache, not fetched from GitHub)
