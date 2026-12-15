# Agent Toolbox

Skills, agents and commands for coding agents, with native Claude Code, Codex, OpenCode and Pi packages, an APM package and optional `npx skills` installation. Every skill procedure lives once under [`skills/`](./skills); Claude plugins select their components from [`plugins/`](./plugins), and the other hosts have native bindings.

## Install

### Claude Code

```bash
claude plugin marketplace add avijit90/agent-toolbox
claude plugin install workspace-kit@agent-toolbox
```

Inside Claude Code (2.1.275 or later), one line adds the marketplace and installs a plugin:

```text
/plugin install authoring-kit --marketplace avijit90/agent-toolbox
/plugin install workspace-kit --marketplace avijit90/agent-toolbox
/plugin install standard-docs --marketplace avijit90/agent-toolbox
/plugin install telegram-tower --marketplace avijit90/agent-toolbox
/plugin install principal-engineer-eval --marketplace avijit90/agent-toolbox
```

To pick up a new release, run `claude plugin marketplace update agent-toolbox`.

| Plugin | What you get |
|---|---|
| `authoring-kit` | `create-skill` and `create-plugin` |
| `workspace-kit` | The `workspace-creator`, `workspace-maintainer` and `workspace-explorer` agents and commands, the shared `workspace-lifecycle` skill, repo docs and knowledge-base skills, workspace repo skills, the Feature and Journey map skills, and the standalone `cleanup-merged-worktree` skill |
| `standard-docs` | One offline documentation skill with its bundled specialists |
| `telegram-tower` | `remote-session-dispatch` and the `/spawn-rc`, `/list-sessions`, `/resume-rc`, `/list-rc` and `/kill-rc` commands |
| `principal-engineer-eval` | Two radical-candor output styles, the `style-evaluator` skill, the `style-grader` agent and `/eval-style` |

### Codex, OpenCode and Pi

Each host has a native package that reads the same canonical skill procedures. Codex uses thin entry points to keep vendored reference skills out of its catalog:

| Host | Guide |
|---|---|
| Codex | [`docs/codex.md`](./docs/codex.md) |
| OpenCode | [`docs/opencode.md`](./docs/opencode.md) |
| Pi | [`docs/pi.md`](./docs/pi.md) |

[`docs/installation.md`](./docs/installation.md) compares every route and says what each one installs. OpenCode adds native workspace agents, commands and style approximations; Pi adds prompt templates. The host guides document their differences from Claude Code.

### APM

[`apm.yml`](./apm.yml) makes the repository an APM package whose skills install into `.claude/skills/` (and other agents' skill folders). Pin a release tag:

```bash
apm install https://github.com/avijit90/agent-toolbox.git#v1.2.0
apm install https://github.com/avijit90/agent-toolbox.git#v1.2.0 --skill create-skill --skill create-plugin
```

This repository's APM package exposes skills. Use a native package for the additional host components documented above.

### `npx skills` (optional)

Vercel's `skills` installer can read this repository directly from Git or a local checkout. It is optional and needs no npm publication or registration. Pin the CLI version and the release tag, and disable telemetry:

```bash
DISABLE_TELEMETRY=1 npx skills@1.11.0 add avijit90/agent-toolbox@v1.2.0 --skill create-skill --copy
```

It installs skill folders (with their supporting scripts, tests and evals), not the Claude Code agents, commands and output styles, and it adds no tool mappings. It offers the 20 top-level skills; the upstream skills bundled inside `standard-docs` are not offered separately. See [`docs/installation.md`](./docs/installation.md#optional-npx-skills).

## Layout

```text
.claude-plugin/marketplace.json   one entry per plugin: skills, agents, commands, output styles, version
apm.yml                           APM package name and version
skills/<name>/SKILL.md            every skill, with its references, scripts, tests and evals
plugins/<plugin>/                 a plugin's agents/, commands/, output-styles/ and composition evals
scripts/                          validate.py, check_repo.py, mutation_check.py
tests/                            tests for the scripts
docs/                             design notes and guides
```

Each marketplace entry uses `"source": "./"` and `"strict": false` with explicit paths, so plugins share one `skills/` folder without loading each other's skills. That is why there is no `agents/` or `commands/` folder at the root: Claude Code would load those into every plugin. Agents and commands link to their skills with `${CLAUDE_PLUGIN_ROOT}` paths.

## Skills

**authoring-kit**

| Skill | Purpose |
|---|---|
| [`create-skill`](./skills/create-skill) | Create, evaluate, and improve skills: draft → test with and without the skill → human review in a viewer → improve, plus benchmarking, blind comparison, and description optimization through a small backend contract with an offline fake. Adapted from Anthropic's skill-creator (Apache-2.0; see its `NOTICE.md`). |
| [`create-plugin`](./skills/create-plugin) | Plan, scaffold, validate, exercise and release plugins that install on Claude Code, Codex, OpenCode and Pi, with their skills, agents, commands, hooks, MCP servers and output styles, as a standalone plugin or a shared-skills marketplace entry like this repo. A bundled script writes and checks every host's packaging from one `skills/` tree; agents and commands get per-host entry points. Adapted from Anthropic's plugin-dev (Apache-2.0; see its `NOTICE.md`). |

**workspace-kit**

| Skill | Purpose |
|---|---|
| [`cleanup-merged-worktree`](./skills/cleanup-merged-worktree) | After a merge, remove the selected worktree and local branch, then fast-forward the default branch to its remote. Uses `gh` for GitHub or a discovered Bitbucket CLI to confirm the merge, and escalates CLI failures and conflicts instead of forcing. |
| [`workspace-lifecycle`](./skills/workspace-lifecycle) | Shared ownership ledger, skill routing, terminal implementer/verifier roles, quality rubric, report checker, and bounded repair/pruning loop. |
| [`discover-repo-architecture`](./skills/discover-repo-architecture) | Read-only orientation for one repo or related repos: component responsibilities, a traced flow, conventions and enforcement, recorded decisions, agreement/rationale gaps, and classified anomalies. |
| [`create-workspace-repo`](./skills/create-workspace-repo) | Create a workspace repo that maps independent Git checkouts, with project docs and a checkout resolver run from the skill package. |
| [`update-workspace-repo`](./skills/update-workspace-repo) | Update an existing workspace repo without overwriting edits, overrides, or checkouts; reports conflicts and checks reruns are stable. |
| [`create-repo-docs`](./skills/create-repo-docs) | AGENTS.md-first repo docs: writes AGENTS.md (everything an agent needs), a README for people, and a one-line CLAUDE.md that imports AGENTS.md. Migrates old CLAUDE.md and other agents' rule files, corrects stale facts against the code, and ships a rubric, a deterministic checker, and evals with reviewed reference outputs. |
| [`maintain-repo-docs`](./skills/maintain-repo-docs) | Re-evaluate and deslop a repo's docs (AGENTS.md, CLAUDE.md, README, nested files, other agents' rule files, `docs/`): grades against the shared rubric, checks every claim against the code, flags slop, reports with file:line evidence before editing, then applies approved fixes. A drift mode scopes the check to a PR or merge (renamed files, removed commands, changed behavior). Also captures session learnings. Adapted from Anthropic's claude-md-management (Apache-2.0; see its `NOTICE.md`). |
| [`create-repo-knowledge-base`](./skills/create-repo-knowledge-base) | Build a `docs/` knowledge base from evidence in the code: `GLOSSARY.md`, ADRs for decisions already made (rationale only from a cited source; the rest listed as not yet recorded), and feature maps traced from entry point to side effects, all linked from AGENTS.md. Ships a structural checker and evals. |
| [`create-feature-maps`](./skills/create-feature-maps) | Discover supported capabilities across interfaces/repos and write behavior-level maps with proof recipes, implementation links, and scoped evidence. |
| [`update-feature-maps`](./skills/update-feature-maps) | Correct existing maps after changes or audit findings while preserving identities, references, and expected behavior. |
| [`audit-feature-maps`](./skills/audit-feature-maps) | Report-only source and runtime audit of Feature coverage, drift, verification gaps, and product regressions. |
| [`create-journey-maps`](./skills/create-journey-maps) | Map an actor's trigger-to-outcome scenario through existing Features, including human/external handoffs and review of inferred steps. |
| [`update-journey-maps`](./skills/update-journey-maps) | Update affected scenarios and re-check continuity after Feature, contract, or process changes. |
| [`audit-journey-maps`](./skills/audit-journey-maps) | Report-only review of Journey dependencies, handoffs, process evidence, and coherent end-to-end proof. |

**standard-docs**

| Skill | Purpose |
|---|---|
| [`standard-docs`](./skills/standard-docs) | Verify bundled upstream specialists and assign repo documentation to workers. Rerun affected workers from the golden copy when review finds a correction. Bundles its upstream specialists, so it works offline. |

**telegram-tower**

| Skill | Purpose |
|---|---|
| [`remote-session-dispatch`](./skills/remote-session-dispatch) | Spawn, discover, resume, monitor, and stop named interactive coding-agent sessions. Used through the `telegram-tower` commands. |

**principal-engineer-eval**

| Skill | Purpose |
|---|---|
| [`style-evaluator`](./skills/style-evaluator) | Evaluates output styles against baselines across six behavioral categories. Includes 28 prompts, code fixtures, deterministic and judge grading, comparison, HTML reporting, and a backend contract with an offline fake. |

**Not in a plugin**

| Skill | Purpose |
|---|---|
| [`maintain-agent-instructions`](./skills/maintain-agent-instructions) | One lifecycle for repository agent instructions (AGENTS.md, CLAUDE.md, nested and tool-specific rule files): initialize, audit, prune, capture recurring lessons, and evaluate effectiveness. Every line is judged by what an agent would do differently because it is there. Shared guidance has one home, with a verified CLAUDE.md adapter. Document scores are kept separate from behavioral trials. Ships an inventory script (imports, pointers, cycles, duplication, size), runtime-loading notes, a rubric, and fixture evals. Not in a plugin yet; install it with APM (`--skill maintain-agent-instructions`). See [the design notes](./docs/maintain-agent-instructions-design.md). |

### Using Workspace Kit

Invoke `workspace-creator`, `workspace-maintainer`, or `workspace-explorer` for setup, update, or discovery. Each is a standalone coordinator entry point into the shared lifecycle: establish ownership, select skills, implement within scope, verify independently, and repair/prune against an evidence-backed rubric. The skills remain directly usable, and a single repo needs no workspace scaffold. See the [usage guide](./docs/workspace-kit-guide.md) for the full workflow, quality gates, document naming, and local personalization.

### Feature and Journey maps

`workspace-kit` includes both mapping lifecycles. Each skill packages its own references.

Journey maps read existing Feature maps and stay in draft when a required Feature map is missing. Feature maps can link to implementation maps as supporting evidence. These links connect documents, and a missing or stale upstream document is recorded for follow-up.

The skills honor existing layouts. For a new layout, functional maps use `docs/feature-maps/` and `docs/journey-maps/`. Implementation maps use `docs/features/` when available and `docs/implementation-maps/` when that location already holds behavioral docs. General docs maintenance reports findings on Feature and Journey maps. Their update skills apply map changes within the requested scope.

Creation writes new maps and an `INDEX.md` navigation file; established user-owned layouts remain supported. Updates apply changes while preserving identities and links. Audits leave maps and product code unchanged and return findings unless a report file is requested. All use existing verification tools; runtime evidence is scoped to the actual revision, profile, paths, and boundaries exercised. A source-supported map can still have unverified runtime paths. New harnesses, product fixes, and diagram generation are separate work.

The design and vocabulary are recorded in [`docs/feature-and-journey-skills-design.md`](./docs/feature-and-journey-skills-design.md) and [`GLOSSARY.md`](./GLOSSARY.md). Forward-test requests and their limits live in the [Feature evals](./plugins/workspace-kit/evals/features/README.md) and [Journey evals](./plugins/workspace-kit/evals/journeys/README.md).

### Workspace repos

`workspace-kit` bundles `create-workspace-repo` and `update-workspace-repo` with the repository documentation and mapping skills. Workspace configuration, internal metadata, and future tooling live under `.workspace/`; checkout paths remain relative to the repo root. A workspace repo maps independent Git checkouts through a committed `.workspace/repos.json` and an ignored `.workspace/local.json`, and holds what spans the repos: project terms, decisions, conventions, C1/C2 views, and Journeys. Each skill bundles the layout and ownership contract, a pasteable standalone prompt, the scaffold, its templates, and the checkout resolver (Python 3 standard library), so either works alone; repository checks keep the copies identical. The resolver runs directly from the installed skill with `--workspace`; generated workspaces contain no resolver script or wrapper. Their entry points are self-contained: ordinary use reads portable defaults and ignored local overrides and validates checkouts with Git, without an installed skill or Python. Maintainers create and commit the shared workspace once and periodically run the update skill as the project grows; local checkout choices never become shared defaults. Maintenance reports legacy repo-local copies for review and removal, preserving their content until then. Feature and Journey maps come from the mapping skills where available; the workspace provides their homes and links.

## Contributing and releasing

Use the `create-skill` and `create-plugin` skills from `authoring-kit`; [AGENTS.md](./AGENTS.md) has the repository rules. A release is:

1. Bump `version` in `apm.yml`, every entry in `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json` and `package.json` together (`scripts/check_repo.py` checks agreement).
2. Add a `## <version>` section to [CHANGELOG.md](./CHANGELOG.md).
3. Merge, then tag the merge commit `v<version>` and push the tag.

Keep the Pi skill list and Codex entry-point frontmatter synchronized when adding or changing a skill; the host contract suites check both. After publishing a tag, repeat the native Git installs and the pinned skills-installer check against that tag.

## Verification

`validate.py` runs every offline check, writes per-suite logs and summaries, and exits non-zero on failure. Claude Code's own validator checks the marketplace and every plugin's frontmatter:

```bash
python3 scripts/validate.py
claude plugin validate . --strict
```

CI runs both. `validate.py` takes `--list` and `--only <id>`; artifacts land in `artifacts/validation/<run-id>/`.

The offline suites are classified deliberately:

- **Static invariants** — marketplace entries, plugin layout, version sync, skill and agent frontmatter, `${CLAUDE_PLUGIN_ROOT}` links, skill self-containment, fixture sufficiency, remote-session skill specification clauses.
- **Artifact contracts** — reviewed outputs of real create-repo-docs, maintain-repo-docs, and create-repo-knowledge-base runs (docs, audit reports, glossary/ADRs/feature maps) that must pass every scripted eval assertion, plus defect matrices proving the doc checker, slop scanner, report contract, and knowledge checker catch what they claim to. maintain-agent-instructions has no real-run reference outputs yet; its suite tests the instruction inventory and proves its eval grader rejects specific defects.
- **Hermetic integration** — the complete style-evaluation pipeline against a deterministic fake backend, plus backend failure paths (non-zero exit, timeout, malformed JSON/UTF-8, missing fields, lost sessions); the create-skill trigger evaluation and description-optimization loop against its own fake backend; the workspace scaffold and checkout resolver against temporary Git fixtures.
- **Mutation** — deliberately injected bugs across those suites, each of which must be rejected.

`python3 scripts/validate.py --list` shows individual suites; `--only <id>` runs a subset. The full matrix, including capabilities that are deliberately unsupported in this repository, is in [`docs/validation-matrix.md`](./docs/validation-matrix.md).

These checks do **not** prove live model quality. Live runs of the docs skills are manual and documented, with results, in [`skills/create-repo-docs/evals/README.md`](./skills/create-repo-docs/evals/README.md), [`skills/maintain-repo-docs/evals/README.md`](./skills/maintain-repo-docs/evals/README.md), [`skills/create-repo-knowledge-base/evals/README.md`](./skills/create-repo-knowledge-base/evals/README.md), and [`skills/maintain-agent-instructions/evals/README.md`](./skills/maintain-agent-instructions/evals/README.md) (not yet run). Live output-style evaluation is documented in [`plugins/principal-engineer-eval/evals/README.md`](./plugins/principal-engineer-eval/evals/README.md). Live results must be reported separately from offline checks.

## License

MIT, see [LICENSE](./LICENSE). Adapted skills keep their upstream license and a `NOTICE.md`.
