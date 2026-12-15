# Install and run standard-docs offline

Install from Agent Toolbox, either from GitHub or from a local copy for a machine without network access. The plugin contains the specialists, their examples and licences, the templates and the checker. It works against a local Git checkout. Python 3 and a working agent host that can delegate workers and read local files are prerequisites. For a disconnected machine, arrange model access that works on that machine or its private network. Application runtimes, cached test dependencies and a local Mermaid CLI/browser are needed for the checks## Install in Claude Code

```sh
claude plugin marketplace add avijit90/agent-toolbox
claude plugin install standard-docs@agent-toolbox
```

On a disconnected machine, copy a checkout of Agent Toolbox at a release tag and add it by its absolute path instead: `claude plugin marketplace add /absolute/path/to/agent-toolbox`.

## Install with APM

```sh
apm install https://github.com/avijit90/agent-toolbox.git#v1.2.0 --skill standard-docs
```

APM copies the skill into `.claude/skills/standard-docs/` (and other agents' skill folders). Run `python3 .claude/skills/standard-docs/prepare.py` to verify and list all ten bundled entries.

 ten entries. |

## Run on a checkout

In a new session, ask: “Use standard-docs to refresh this local checkout against HEAD. Return a local branch or patch and the verification report.” In Claude Code you can invoke `/standard-docs:standard-docs` explicitly. For regeneration, supply the local base and review refs. An offline run never needs a GitHub token, a registry or a populated specialist cache. External citations are for provenance.

The coordinator dispatches the bundled procedures to workers. They generate the README, agent guide, glossary, decisions, conventions, repo-scoped feature map and architecture folder with embedded Mermaid. The reviewer checks navigation, coverage and evidence. The report states which checks ran, including diagram rendering, and which need additional local tools or integration access. Take the resulting diff to a connected machine if you want to publish it.

## Update the bundled specialists

Review specialist pins and licences using `skills/standard-docs/UPSTREAM.md`, edit `skills/standard-docs/`, run `python3 scripts/validate.py`, and release a new version as the README describes.
