# Pi distribution

Agent Toolbox is a Pi package that exposes the canonical `skills/` tree and four prompt templates. It ships no Pi extension: nothing in it needs executable host integration, so there is no code to review or load.

Tested with **Pi 1.8.0**.

| File | Role |
|---|---|
| `package.json` | The `pi` manifest: `skills` (one entry per top-level skill directory) and `prompts: ["./.pi/prompts"]`. |
| `.pi/prompts/` | `/workspace-creator`, `/workspace-maintainer`, `/workspace-explorer`, `/eval-style`. |

The manifest lists each top-level skill directory instead of `./skills`, because Pi searches recursively and would also load the vendored copies under `skills/standard-docs/upstream/`. A new skill must be added to the list; `tests/test_runtime_packages.py` fails until it is. Pi reads the dot-directory `.pi/prompts` only when it is named as a directory, as the manifest does.

## Install

```bash
pi install git:github.com/avijit90/agent-toolbox@v1.2.0 # after release; add -l for this project only
pi install /path/to/agent-toolbox                      # local checkout, loaded in place
pi list
```

Start a new Pi session (or `/reload`). Skills appear as `/skill:<name>`; prompt templates as `/workspace-creator` and so on. Remove with `pi remove <source>`.

Verified here: a local path and a Git clone of a local repository (`file://` URL) both load the package. The GitHub tag form is untested until `v1.2.0` is published after merge; use the local-path form for this PR. Use a reviewed full commit SHA instead of a tag when an immutable source is required. Pi packages can run code and ship instructions that tell the model to run programs; this one declares no extension, but review any package before granting project trust.

## What loads

- All 20 top-level skills. The 19 skills of 1.0.0 were checked through Pi's `get_commands` RPC in a scratch agent directory; `cleanup-merged-worktree` (added in 1.1.0) is covered by the manifest test.
- `/workspace-creator`, `/workspace-maintainer`, `/workspace-explorer`: each loads `workspace-lifecycle` in the matching mode (`setup`, `update`, `discover`).
- `/eval-style`: loads `style-evaluator`.

## Limits

- **No built-in fresh-context delegation.** Pi has no subagent tool, so the workspace prompts tell the model to run phases sequentially, label the review **self-review**, and return a **PARTIAL** result. A subagent extension you install yourself could provide delegation; this package does not assume one and does not claim independent verification, concurrency or parity with Claude Code.
- **No output style feature.** The two Claude output styles in `plugins/principal-engineer-eval/output-styles/` have no Pi counterpart in this package. To try one manually, append the file with `pi --append-system-prompt <file>`.
- **Claude commands and agents** do not translate automatically; the four prompts are Pi-native rewrites. The `telegram-tower` commands are not provided.
- **`remote-session-dispatch`** loads as a skill but needs a host adapter for sessions, process control and remote takeover. None ships for Pi.
- **`style-evaluator`** needs a backend adapter that can apply a style to a Pi run. None ships here.

## Verify

```bash
python3 -m unittest tests.test_runtime_packages -v
```

The Pi tests install the repository into a scratch `PI_CODING_AGENT_DIR` with `PI_OFFLINE=1` and a scrubbed environment, then read the loaded resources over `pi --mode rpc`. No model is called.
