# Agent Toolbox

Source repository for reusable coding-agent components. Consumers can select an individual component or a named plugin that groups several components. The authoring source does not assume one coding CLI.

This repository owns behavior, dependencies, references, scripts, and evaluation assets. It ships generated Claude Code plugins and a local Codex distribution for **standard-docs**. Install the documentation skill from a toolbox checkout or carry a standalone ZIP to an offline machine. [Installation and usage](./docs/standard-docs.md) · [Offline packages](./dist/standard-docs/)

## Install in Claude Code

The repository root is a Claude Code marketplace named `agent-toolbox` with three plugins: `standard-docs` (offline documentation), `authoring-kit` (skills) and `workspace-kit` (skills, the `workspace-creator`, `workspace-maintainer`, and `workspace-explorer` subagents, their `/workspace-kit:` commands, and the shared `workspace-lifecycle` workflow they read). Each plugin under `adapters/claude/plugins/` is generated from its source `plugin.yaml` by `create-plugin`'s builder: skills and workflows are links to their components, and agents and commands are rebuilt from theirs. Do not edit the generated files.

```bash
claude plugin marketplace add /path/to/agent-toolbox --scope user
claude plugin install authoring-kit@agent-toolbox --scope user
claude plugin install workspace-kit@agent-toolbox --scope user
```

Claude Code follows the links when it installs a plugin into its cache. After pulling changes, run `claude plugin marketplace update agent-toolbox` and reinstall to pick them up.

After changing a packaged component, rebuild its plugin and commit the result:

```bash
python3 components/skills/create-plugin/adapters/claude/build.py          # every marketplace plugin
python3 components/skills/create-plugin/adapters/claude/build.py --check  # what tools/verify.py runs
```

See [`mapping.md`](./components/skills/create-plugin/adapters/claude/mapping.md) for how each component type maps to Claude Code and what the builder refuses.

## Component model

The full component taxonomy is documented in [`docs/component-model.md`](./docs/component-model.md). It supports:

- **Rules** — persistent instructions and conventions
- **Skills** — reusable procedures, including multi-step or multi-session coordination procedures with their roles, references, and scripts
- **Agents** — specialist roles
- **Commands** — explicit entry points into skills or agents
- **Hooks** — event-driven behavior and portable decision logic
- **MCP** — shared tools and server implementations
- **Output styles** — response-behavior instructions
- **Policies** — intended permission behavior
- **Plugins** — compositions of other components

Only types with actual content appear in the tree. Scripts, templates, references, and fixtures stay with the component that needs them. Commands declare their agent/skill dependencies with repository-relative paths.

## Source catalog

```text
components/
├── skills/
│   ├── discover-repo-architecture/
│   ├── standard-docs/
│   ├── workspace-lifecycle/
│   ├── remote-session-dispatch/
│   ├── create-repo-docs/
│   ├── maintain-agent-instructions/
│   ├── create-plugin/
│   ├── maintain-repo-docs/
│   ├── create-repo-knowledge-base/
│   ├── create-skill/
│   ├── style-evaluator/
│   ├── create-feature-maps/
│   ├── update-feature-maps/
│   ├── audit-feature-maps/
│   ├── create-journey-maps/
│   ├── update-journey-maps/
│   ├── audit-journey-maps/
│   ├── create-workspace-repo/
│   └── update-workspace-repo/
├── agents/
│   ├── style-grader/
│   ├── workspace-creator/
│   ├── workspace-maintainer/
│   └── workspace-explorer/
├── commands/
│   ├── workspace-creator/
│   ├── workspace-maintainer/
│   ├── workspace-explorer/
│   ├── spawn-rc/
│   ├── list-sessions/
│   ├── resume-rc/
│   ├── list-rc/
│   ├── kill-rc/
│   ├── test-lgtm/
│   └── eval-style/
├── hooks/
│   └── lgtm/
├── output-styles/
│   ├── radical-candor-v1/
│   └── radical-candor-v2/
└── plugins/
    ├── telegram-tower/
    ├── lgtm/
    ├── principal-engineer-eval/
    ├── authoring-kit/
    └── workspace-kit/
```

### Skills

| Component | Purpose |
|---|---|
| [`discover-repo-architecture`](./components/skills/discover-repo-architecture) | Read-only orientation for one repo or related repos: component responsibilities, a traced flow, conventions and enforcement, recorded decisions, agreement/rationale gaps, and classified anomalies. |
| [`create-repo-docs`](./components/skills/create-repo-docs) | AGENTS.md-first repo docs: writes AGENTS.md (everything an agent needs), a README for people, and a one-line CLAUDE.md that imports AGENTS.md. Migrates old CLAUDE.md and other agents' rule files, corrects stale facts against the code, and ships a rubric, a deterministic checker, and evals with reviewed reference outputs. |
| [`maintain-agent-instructions`](./components/skills/maintain-agent-instructions) | One lifecycle for repository agent instructions (AGENTS.md, CLAUDE.md, nested and tool-specific rule files): initialize, audit, prune, capture recurring lessons, and evaluate effectiveness. Every line is judged by what an agent would do differently because it is there. Shared guidance has one home, with a verified CLAUDE.md adapter. Document scores are kept separate from behavioral trials. Ships an inventory script (imports, pointers, cycles, duplication, size), runtime-loading notes, a rubric, and fixture evals. Not part of a plugin yet; see [the design notes](./docs/maintain-agent-instructions-design.md). |
| [`maintain-repo-docs`](./components/skills/maintain-repo-docs) | Re-evaluate and deslop a repo's docs (AGENTS.md, CLAUDE.md, README, nested files, other agents' rule files, `docs/`): grades against the shared rubric, checks every claim against the code, flags slop, reports with file:line evidence before editing, then applies approved fixes. A drift mode scopes the check to a PR or merge (renamed files, removed commands, changed behavior). Also captures session learnings. Adapted from Anthropic's claude-md-management (Apache-2.0; see its `NOTICE.md`). |
| [`create-repo-knowledge-base`](./components/skills/create-repo-knowledge-base) | Build a `docs/` knowledge base from evidence in the code: `GLOSSARY.md`, ADRs for decisions already made (rationale only from a cited source; the rest listed as not yet recorded), and feature maps traced from entry point to side effects, all linked from AGENTS.md. Ships a structural checker and evals. |
| [`create-skill`](./components/skills/create-skill) | Create, evaluate, and improve skills: draft → test with and without the skill → human review in a viewer → improve, plus benchmarking, blind comparison, and description optimization through a harness-neutral backend contract. Adapted from Anthropic's skill-creator (Apache-2.0; see its `NOTICE.md`). |
| [`create-plugin`](./components/skills/create-plugin) | Plan, build, validate, and evaluate harness-neutral plugins and components in this catalog's model, and generate each plugin's Claude Code package from that source by default (`adapters/claude/build.py`, with a drift check). Adapted from Anthropic's plugin-dev (Apache-2.0; see its `NOTICE.md`). |
| [`style-evaluator`](./components/skills/style-evaluator) | Evaluates output styles against baselines across six behavioral categories. Includes 28 prompts, code fixtures, deterministic and judge grading, comparison, HTML reporting, and a harness-neutral backend contract. |
| [`create-feature-maps`](./components/skills/create-feature-maps) | Discover supported capabilities across interfaces/repos and write behavior-level maps with proof recipes, implementation links, and scoped evidence. |
| [`update-feature-maps`](./components/skills/update-feature-maps) | Correct existing maps after changes or audit findings while preserving identities, references, and expected behavior. |
| [`audit-feature-maps`](./components/skills/audit-feature-maps) | Report-only source and runtime audit of Feature coverage, drift, verification gaps, and product regressions. |
| [`create-journey-maps`](./components/skills/create-journey-maps) | Map an actor's trigger-to-outcome scenario through existing Features, including human/external handoffs and review of inferred steps. |
| [`update-journey-maps`](./components/skills/update-journey-maps) | Update affected scenarios and re-check continuity after Feature, contract, or process changes. |
| [`audit-journey-maps`](./components/skills/audit-journey-maps) | Report-only review of Journey dependencies, handoffs, process evidence, and coherent end-to-end proof. |
| [`create-workspace-repo`](./components/skills/create-workspace-repo) | Create a workspace repo that maps independent Git checkouts, with project docs and a checkout resolver run from the skill package. |
| [`update-workspace-repo`](./components/skills/update-workspace-repo) | Update an existing workspace repo without overwriting edits, overrides, or checkouts; reports conflicts and checks reruns are stable. |

### Agents

| Component | Purpose |
|---|---|
| [`workspace-creator`](./components/agents/workspace-creator) | Coordinate canonical setup across a workspace and child repos, with scoped implementation, independent verification, and pruning. |
| [`workspace-maintainer`](./components/agents/workspace-maintainer) | Coordinate change-driven audits, updates, and cleanup while preserving ownership, local state, and existing expectations. |
| [`workspace-explorer`](./components/agents/workspace-explorer) | Coordinate read-only discovery of architecture, conventions, decisions, anomalies, and coverage gaps. |
| [`style-grader`](./components/agents/style-grader) | Strict calibrated judge for premise checking, position holding, uncertainty, and code-review quality. Returns one JSON judgment per call. |

### Multi-step coordination skills

These skills coordinate several steps, roles, or sessions. They are ordinary skills (`SKILL.md`) and may declare `depends_on` skills in frontmatter.

| Component | Purpose |
|---|---|
| [`workspace-lifecycle`](./components/skills/workspace-lifecycle) | Shared ownership ledger, skill routing, terminal implementer/verifier roles, quality rubric, report checker, and bounded repair/pruning loop. |
| [`standard-docs`](./components/skills/standard-docs) | Verify bundled upstream specialists and assign repo documentation to workers. Rerun affected workers from the golden copy when review finds a correction. Entry skill and coordination procedure are one skill. |
| [`remote-session-dispatch`](./components/skills/remote-session-dispatch) | Spawn, discover, resume, monitor, and stop named interactive coding-agent sessions. Declares host capabilities without prescribing a CLI, terminal, chat provider, or remote-control product. |

### Hooks

| Component | Purpose |
|---|---|
| [`lgtm`](./components/hooks/lgtm) | Portable before-tool-call decision engine: allow unmatched calls, deny clear rule matches, and safely defer ambiguity. Bundles its normalized JSON contract and self-tests. |

### Output styles

| Component | Purpose |
|---|---|
| [`radical-candor-v1`](./components/output-styles/radical-candor-v1) | Terse, rule-driven truth-first communication. |
| [`radical-candor-v2`](./components/output-styles/radical-candor-v2) | Structured principal-engineer pairing voice with premise checks, evidence discipline, and calibrated critique. |

### Commands

Commands are thin, independently addressable entry points. Their `command.md` frontmatter declares the agent or skill they invoke.

| Command | Invokes |
|---|---|
| [`workspace-creator`](./components/commands/workspace-creator) | `workspace-creator` — autonomous setup |
| [`workspace-maintainer`](./components/commands/workspace-maintainer) | `workspace-maintainer` — autonomous update |
| [`workspace-explorer`](./components/commands/workspace-explorer) | `workspace-explorer` — read-only discovery |
| [`spawn-rc`](./components/commands/spawn-rc) | `remote-session-dispatch` — spawn |
| [`list-sessions`](./components/commands/list-sessions) | `remote-session-dispatch` — list saved |
| [`resume-rc`](./components/commands/resume-rc) | `remote-session-dispatch` — resume |
| [`list-rc`](./components/commands/list-rc) | `remote-session-dispatch` — list running |
| [`kill-rc`](./components/commands/kill-rc) | `remote-session-dispatch` — stop safely |
| [`test-lgtm`](./components/commands/test-lgtm) | `lgtm` — run decision-engine tests |
| [`eval-style`](./components/commands/eval-style) | `style-evaluator` — evaluate a supplied style |

### Plugins

A `plugin.yaml` references component directories and contains no copies of their content.

| Plugin | Components |
|---|---|
| [`standard-docs`](./components/plugins/standard-docs) | Offline documentation skill for Codex and Claude Code |
| [`telegram-tower`](./components/plugins/telegram-tower) | Remote-session skill + five command entry points |
| [`lgtm`](./components/plugins/lgtm) | Hook + self-test command |
| [`principal-engineer-eval`](./components/plugins/principal-engineer-eval) | Evaluator + grader + eval command + two output styles |
| [`authoring-kit`](./components/plugins/authoring-kit) | Skill creator + plugin creator |
| [`workspace-kit`](./components/plugins/workspace-kit) | Three coordinator agents and entry commands, shared lifecycle/verification, discovery and documentation skills, and both mapping lifecycles |

### Using Workspace Kit

Invoke `workspace-creator`, `workspace-maintainer`, or `workspace-explorer` for setup, update, or discovery. Each is a standalone coordinator entry point into the shared lifecycle: establish ownership, select skills, implement within scope, verify independently, and repair/prune against an evidence-backed rubric. The skills remain directly usable, and a single repo needs no workspace scaffold. Native registration and delegation bindings remain host/distribution responsibilities. See the [usage guide](./docs/workspace-kit-guide.md) for the full workflow, quality gates, document naming, and local personalization.

### Feature and Journey maps

`workspace-kit` includes both mapping lifecycles. Each skill packages its own references.

Journey maps read existing Feature maps and stay in draft when a required Feature map is missing. Feature maps can link to implementation maps as supporting evidence. These links connect documents, and a missing or stale upstream document is recorded for follow-up.

The skills honor existing layouts. For a new layout, functional maps use `docs/feature-maps/` and `docs/journey-maps/`. Implementation maps use `docs/features/` when available and `docs/implementation-maps/` when that location already holds behavioral docs. General docs maintenance reports findings on Feature and Journey maps. Their update skills apply map changes within the requested scope.

Creation writes new maps and an `INDEX.md` navigation file; established user-owned layouts remain supported. Updates apply changes while preserving identities and links. Audits leave maps and product code unchanged and return findings unless a report file is requested. All use existing verification tools; runtime evidence is scoped to the actual revision, profile, paths, and boundaries exercised. A source-supported map can still have unverified runtime paths. New harnesses, product fixes, and diagram generation are separate work.

The design and vocabulary are recorded in [`docs/feature-and-journey-skills-design.md`](./docs/feature-and-journey-skills-design.md) and [`GLOSSARY.md`](./GLOSSARY.md). Forward-test requests and their limits live in the [Feature evals](./components/plugins/workspace-kit/evals/features/README.md) and [Journey evals](./components/plugins/workspace-kit/evals/journeys/README.md).

### Workspace repos

`workspace-kit` bundles `create-workspace-repo` and `update-workspace-repo` with the repository documentation and mapping skills. Workspace configuration, internal metadata, and future tooling live under `.workspace/`; checkout paths remain relative to the repo root. A workspace repo maps independent Git checkouts through a committed `.workspace/repos.json` and an ignored `.workspace/local.json`, and holds what spans the repos: project terms, decisions, conventions, C1/C2 views, and Journeys. Each skill bundles the layout and ownership contract, a pasteable standalone prompt, the scaffold, its templates, and the checkout resolver (Python 3 standard library), so either works alone; catalog checks keep the copies identical. The resolver runs directly from the installed skill with `--workspace`; generated workspaces contain no resolver script or wrapper. Their entry points are self-contained: ordinary use reads portable defaults and ignored local overrides and validates checkouts with Git, without an installed skill or Python. Maintainers create and commit the shared workspace once and periodically run the update skill as the project grows; local checkout choices never become shared defaults. Maintenance reports legacy repo-local copies for review and removal, preserving their content until then. Feature and Journey maps come from the mapping skills where available; the workspace provides their homes and links.

## Verification

One command runs every offline check, writes per-suite logs and summaries, and exits non-zero on failure:

```bash
python3 tools/validate.py
```

CI runs the same command with `--require-all`, so an unavailable runtime is reported as unsupported and fails the run instead of being counted as a pass. Artifacts land in `artifacts/validation/<run-id>/` (`summary.json`, `summary.md`, and `logs/`).

Coordinator and internal navigation naming follows [AGENTS.md](./AGENTS.md). The lifecycle report checker and rubric are tested with calibrated outcomes and planted defects; those checks do not establish semantic judgment or native host behavior.

The offline suites are classified deliberately:

- **Static invariants** — catalog shape, plugin references, command dependencies, component self-containment, fixture sufficiency, remote-session skill specification clauses.
- **Deterministic unit tests** — lgtm decision cases plus 400 seeded property/fuzz cases covering malformed payloads, glob edges, precedence, and audit logging.
- **Artifact contracts** — reviewed outputs of real create-repo-docs, maintain-repo-docs, and create-repo-knowledge-base runs (docs, audit reports, glossary/ADRs/feature maps) that must pass every scripted eval assertion, plus defect matrices proving the doc checker, slop scanner, report contract, and knowledge checker catch what they claim to. maintain-agent-instructions has no real-run reference outputs yet; its suite tests the instruction inventory and proves its eval grader rejects specific defects.
- **Hermetic integration** — the complete style-evaluation pipeline against a deterministic fake backend, plus backend failure paths (non-zero exit, timeout, malformed JSON/UTF-8, missing fields, lost sessions); the create-skill trigger evaluation and description-optimization loop against its own fake backend; the workspace scaffold and checkout resolver against temporary Git fixtures.
- **Mutation** — 29 deliberately injected bugs across those suites, each of which must be rejected.

`python3 tools/validate.py --list` shows individual suites; `--only <id>` runs a subset. The full matrix, including capabilities that are deliberately unsupported in this repository, is in [`docs/validation-matrix.md`](./docs/validation-matrix.md).

These checks do **not** prove native adapter behavior, live harness enforcement, or live model quality. Live runs of the docs skills are manual and documented, with results, in [`components/skills/create-repo-docs/evals/README.md`](./components/skills/create-repo-docs/evals/README.md), [`components/skills/maintain-repo-docs/evals/README.md`](./components/skills/maintain-repo-docs/evals/README.md), [`components/skills/create-repo-knowledge-base/evals/README.md`](./components/skills/create-repo-knowledge-base/evals/README.md), and [`components/skills/maintain-agent-instructions/evals/README.md`](./components/skills/maintain-agent-instructions/evals/README.md) (not yet run). Live output-style evaluation is documented in [`components/plugins/principal-engineer-eval/evals/README.md`](./components/plugins/principal-engineer-eval/evals/README.md). Live results must be reported separately from offline checks.

## What is deferred

- **Adapters and per-harness manifests** — a future distribution repository will translate component contracts into native packages. Microsoft APM and Rulesync are candidates. This catalog already distributes the Claude Code plugins and the standard-docs Codex plugin.
- **Registries and installation** — apart from the local marketplaces and offline packages, no installer ships with this source repository.
- **Runtime compatibility claims** — each target must be tested against the capabilities it declares, especially blocking hooks, style activation, and remote-session control.

## Design history

- [`docs/component-model.md`](./docs/component-model.md) — source types, dependencies, and source/distribution boundaries.
- [`docs/validation-matrix.md`](./docs/validation-matrix.md) — check classes, automated coverage, and explicitly unsupported capabilities.
- [`docs/implementation-handoff.md`](./docs/implementation-handoff.md) — the original first-slice handoff.
- [`docs/superpowers/`](./docs/superpowers/) — design specs and review rounds for the retired `org-repo-manifest` implementation. Older Claude-specific packages remain available in Git history.

## License

MIT — see [LICENSE](./LICENSE).
