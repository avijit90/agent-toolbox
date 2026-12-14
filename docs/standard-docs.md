# Install and run standard-docs offline

Install from a local copy of Agent Toolbox, or carry just one ZIP to the target machine. The plugin contains the specialists, their examples and licences, the templates and the checker. It works against a local Git checkout. Python 3 and a working agent host that can delegate workers and read local files are prerequisites. For a disconnected machine, arrange model access that works on that machine or its private network. Application runtimes, cached test dependencies and a local Mermaid CLI/browser are needed for the checks that use them.

## Install from the toolbox

Choose the commands for your host. Use the absolute path to the copied toolbox. If the marketplace is already registered there, install the plugin directly.

```sh
codex plugin marketplace add /absolute/path/to/agent-toolbox
codex plugin add standard-docs@agent-toolbox
```

```sh
claude plugin marketplace add /absolute/path/to/agent-toolbox
claude plugin install standard-docs@agent-toolbox
```

## Install from a ZIP

Copy the appropriate archive and the trusted SHA256SUMS from the same release in `dist/standard-docs/`. Compare the archive's `sha256sum` (or `shasum -a 256`) with its entry. Unzip it locally, retaining the top-level folder. Each native archive contains its own local marketplace, named `standard-docs-offline` so it can coexist with the full toolbox.

| Archive | Use after extraction |
|---|---|
| standard-docs-codex.zip | `codex plugin marketplace add /absolute/path/to/standard-docs-codex`, then `codex plugin add standard-docs@standard-docs-offline` |
| standard-docs-claude.zip | `claude plugin marketplace add /absolute/path/to/standard-docs-claude`, then `claude plugin install standard-docs@standard-docs-offline` |
| standard-docs-portable.zip | Open `skills/standard-docs/SKILL.md` in the extracted folder with your agent host. Run `python3 workflows/standard-docs/prepare.py` from that folder to verify and list all ten entries. |

## Run on a checkout

In a new session, ask: “Use standard-docs to refresh this local checkout against HEAD. Return a local branch or patch and the verification report.” In Claude Code you can invoke `/standard-docs:standard-docs` explicitly. For regeneration, supply the local base and review refs. An offline run never needs a GitHub token, a registry or a populated specialist cache. External citations are for provenance.

The coordinator dispatches the bundled procedures to workers. They generate the README, agent guide, glossary, decisions, conventions, repo-scoped feature map and architecture folder with embedded Mermaid. The reviewer checks navigation, coverage and evidence. The report states which checks ran, including diagram rendering, and which need additional local tools or integration access. Take the resulting diff to a connected machine if you want to publish it.

## Rebuild from the toolbox source

Edit the canonical components under `components/`. Review specialist pins and licences using `components/workflows/standard-docs/UPSTREAM.md`. Then run from the toolbox root:

```sh
python3 components/skills/create-plugin/adapters/claude/build.py --plugin standard-docs
python3 components/skills/create-plugin/adapters/codex/build_standard_docs.py
python3 tools/package_standard_docs.py
python3 tools/package_standard_docs.py --check
```
