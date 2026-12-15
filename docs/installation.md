# Installation

Every skill body lives once in [`skills/`](../skills). Each route selects from that catalog; the Claude plugins select their own subsets, while the other native packages expose all 20 skills. Nothing is generated; Codex lists thin wrappers that point at those canonical files. Pick the native route for your host, or use APM or the optional `npx skills` installer for skills alone.

| Host | Native route | Guide |
|---|---|---|
| Claude Code | Plugin marketplace: five plugins with skills, agents, commands and output styles | [README](../README.md#claude-code) |
| Codex | Plugin from `.codex-plugin/` and `.agents/plugins/` | [codex.md](./codex.md) |
| OpenCode | Package and skills discovery from `.opencode/` | [opencode.md](./opencode.md) |
| Pi | Pi package from `.pi/` and `package.json` | [pi.md](./pi.md) |
| Any agent that reads `SKILL.md` | [APM](#apm) or [`npx skills`](#optional-npx-skills) | below |

Releases are tagged `v1.0.0`, `v1.1.0`, and so on. Pin a tag instead of following a branch: `main` moves with every merge. A tag is a better pin but its owner can move it, so use a full commit SHA when you need an immutable one.

## What each route installs

| Route | Skills and their references, scripts, tests, evals | Claude agents, commands, output styles | Hooks or tool mappings for other hosts |
|---|---|---|---|
| Claude Code marketplace | yes, per plugin | yes | not applicable |
| Codex native plugin | yes, all skills through thin entry points | no | native Codex capabilities; see its guide |
| OpenCode native package | yes, all skills | native coordinator agents, commands and style approximations | OpenCode tool bindings; see its guide |
| Pi native package | yes, all skills | native prompt templates | independent delegation needs a separate extension |
| APM | yes | no | no |
| `npx skills` | yes, as a copy or link of each skill folder | no | no |

The components under `plugins/` target Claude Code. OpenCode has separately authored coordinators and commands, reuses the grader, and approximates the output styles as primary agents. Pi has separately authored prompt templates. These bindings are documented in each host guide. Skills installed alone by APM or `npx skills` do not get those bindings or automatic tool-name translation.

## APM

```bash
apm install https://github.com/avijit90/agent-toolbox.git#v1.1.0
apm install https://github.com/avijit90/agent-toolbox.git#v1.1.0 --skill create-skill --skill create-plugin
```

## Optional: `npx skills`

[`skills`](https://github.com/vercel-labs/skills) is Vercel's installer for the open skill ecosystem. It is optional. This repository is not published to npm, has no package named `skills`, and needs no registration with skills.sh or any other directory: the installer reads a Git repository or local folder directly. There is no `skills.sh.json`, because the default `skills/` folder is already the only discovery root.

### Pin everything

Running `npx skills` downloads and executes a package from the npm registry. Pin its version, and pin this repository to a release tag so the content is the tag's content:

```bash
export DISABLE_TELEMETRY=1   # also DO_NOT_TRACK=1; turns off usage telemetry and the skills.sh audit lookup
npx skills@1.11.0 add avijit90/agent-toolbox@v1.1.0 --list
npx skills@1.11.0 add avijit90/agent-toolbox@v1.1.0 --skill create-skill --skill create-plugin -a codex -a opencode -a pi --copy
```

Never run `npx skills` without a version or with `@latest`, and read the version you pin before you run it. This repository documents `skills@1.11.0`, the version exercised offline; `scripts/check_repo.py` fails when a doc names another version or none.

To review a checkout before passing it to the installer, clone the tag yourself and install from the local folder:

```bash
git clone --branch v1.1.0 --depth 1 https://github.com/avijit90/agent-toolbox.git
npx skills@1.11.0 add ./agent-toolbox --list
```

Review the skills before installing them: they run with your agent's permissions. `--copy` makes independent copies under `.agents/skills/` (the shared folder for Codex, OpenCode and Pi) instead of symlinks to a cache.

### What it discovers

The installer offers exactly the 20 top-level skills, one per folder under `skills/`:

`audit-feature-maps`, `audit-journey-maps`, `cleanup-merged-worktree`, `create-feature-maps`, `create-journey-maps`, `create-plugin`, `create-repo-docs`, `create-repo-knowledge-base`, `create-skill`, `create-workspace-repo`, `discover-repo-architecture`, `maintain-agent-instructions`, `maintain-repo-docs`, `remote-session-dispatch`, `standard-docs`, `style-evaluator`, `update-feature-maps`, `update-journey-maps`, `update-workspace-repo`, `workspace-lifecycle`.

`standard-docs` bundles seven upstream skills under `skills/standard-docs/upstream/`. A `SKILL.md` found at a shallower level hides anything nested below it, so those stay inside `standard-docs` and are not offered as extra skills. Do not pass `--full-depth`, which also walks outside the skill containers. `maintain-agent-instructions` belongs to no Claude plugin but is offered here like every other skill. `scripts/check_repo.py` keeps this list, the hidden upstream files and the absence of any second discovery folder under test.

### What it does not install

`npx skills` copies or links each selected skill's folder: `SKILL.md`, references, scripts, assets, and also any tests and evals that sit inside it. Expect those supporting files, which are how the skills run their checkers.

It does not install the Claude Code agents, commands and output styles under `plugins/`, a Claude plugin, or any tool mapping. It also does not record Claude dependencies: a skill that lists `depends_on` skills needs those installed too (select them with `--skill`, or install all). The workspace-kit group depends on `workspace-lifecycle` and the repo-docs skills; installing the whole set is simplest. `cleanup-merged-worktree` is standalone and has no dependencies.

### Updating and removing

```bash
npx skills@1.11.0 list
npx skills@1.11.0 check      # compares with skills-lock.json; contacts the source
npx skills@1.11.0 remove create-skill
```

`add` writes `skills-lock.json` in the project. To move to a new release, remove the skills and add them again with the new tag. Do not use `skills update` for this repository, which would follow the ref rather than a tag you reviewed.

### Evidence

The pinned `skills@1.11.0` installer was downloaded into an empty scratch folder with `npm install --ignore-scripts`. Local installation tests then ran with a throwaway `HOME`, telemetry disabled and no credentials or live models. The implementation run discovered exactly 19 skills and installed selected skills with their supporting files. An independent verifier repeated discovery and installed all 19 skills targeting Codex, OpenCode and Pi; all 461 installed files matched the canonical source byte for byte, and `skills-lock.json` was written. Installing from a `v1.0.0` tag on GitHub was not run because that release tag did not exist at the time. This evidence is historical and covers the 19-skill 1.0.0 catalog. The catalog is now 20 skills at 1.1.0 (adding `cleanup-merged-worktree`); the `v1.1.0` tag is not yet published, and the release checklist should repeat discovery and installation against it once it is.
