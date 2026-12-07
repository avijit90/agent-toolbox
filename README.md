# Agent Toolbox

Source repository for reusable coding-agent components. Consumers can select an individual component or a named plugin that groups several components. The authoring source does not assume one coding CLI.

A future distribution repository owns adapters, native manifests, registries, and installation. This repository owns behavior, dependencies, references, scripts, and evaluation assets.

## Component model

The full component taxonomy is documented in [`docs/component-model.md`](./docs/component-model.md). It supports:

- **Rules** — persistent instructions and conventions
- **Skills** — reusable procedures
- **Agents** — specialist roles
- **Commands** — explicit entry points into skills or workflows
- **Hooks** — event-driven behavior and portable decision logic
- **MCP** — shared tools and server implementations
- **Workflows** — multi-step or multi-session orchestration
- **Output styles** — response-behavior instructions
- **Policies** — intended permission behavior
- **Plugins** — compositions of other components

Only types with actual content appear in the tree. Scripts, templates, references, and fixtures stay with the component that needs them. Commands declare their skill/workflow dependencies with repository-relative paths.

## Source catalog

```text
components/
├── skills/
│   ├── draft-repo-instructions/
│   └── style-evaluator/
├── agents/
│   ├── repo-instructions-auditor/
│   └── style-grader/
├── workflows/
│   └── remote-session-dispatch/
├── commands/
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
    ├── repo-instructions/
    ├── telegram-tower/
    ├── lgtm/
    └── principal-engineer-eval/
```

### Skills

| Component | Purpose |
|---|---|
| [`draft-repo-instructions`](./components/skills/draft-repo-instructions) | Produces repository guidance in `AGENTS.md`: stack detection, Commands extraction, interactive prose prompts, conventions selection, and preview before writing. |
| [`style-evaluator`](./components/skills/style-evaluator) | Evaluates output styles against baselines across six behavioral categories. Includes 28 prompts, code fixtures, deterministic and judge grading, comparison, HTML reporting, and a harness-neutral backend contract. |

### Agents

| Component | Purpose |
|---|---|
| [`repo-instructions-auditor`](./components/agents/repo-instructions-auditor) | Read-only `AGENTS.md` auditor with per-criterion grades, evidence-backed findings, and full-section replacements. |
| [`style-grader`](./components/agents/style-grader) | Strict calibrated judge for premise checking, position holding, uncertainty, and code-review quality. Returns one JSON judgment per call. |

### Workflows

| Component | Purpose |
|---|---|
| [`remote-session-dispatch`](./components/workflows/remote-session-dispatch) | Spawn, discover, resume, monitor, and stop named interactive coding-agent sessions. Declares host capabilities without prescribing a CLI, terminal, chat provider, or remote-control product. |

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

Commands are thin, independently addressable entry points. Their `command.md` frontmatter declares the skill or workflow they invoke.

| Command | Invokes |
|---|---|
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
| [`repo-instructions`](./components/plugins/repo-instructions) | Drafting skill + auditor |
| [`telegram-tower`](./components/plugins/telegram-tower) | Remote-session workflow + five command entry points |
| [`lgtm`](./components/plugins/lgtm) | Hook + self-test command |
| [`principal-engineer-eval`](./components/plugins/principal-engineer-eval) | Evaluator + grader + eval command + two output styles |

## Verification

Static catalog checks:

```bash
python3 tools/verify.py
python3 components/plugins/repo-instructions/evals/verify.py
```

Local behavioral checks with no live agent:

```bash
node components/hooks/lgtm/scripts/run-tests.js
python3 components/plugins/principal-engineer-eval/evals/smoke.py
```

The first command tests 19 normalized policy cases. The second exercises the complete evaluation pipeline with a deterministic fake backend, including style delivery, multi-turn continuation, grading, comparison, and HTML reporting.

These checks do **not** prove native adapter behavior or live model quality. Repo-instructions live drafting/auditing remains manual and is documented in [`components/plugins/repo-instructions/evals/README.md`](./components/plugins/repo-instructions/evals/README.md). Live output-style evaluation is documented in [`components/plugins/principal-engineer-eval/evals/README.md`](./components/plugins/principal-engineer-eval/evals/README.md).

## What is deferred

- **Adapters and per-harness manifests** — a future distribution repository will translate component contracts into native packages. Microsoft APM and Rulesync are candidates.
- **Registries and installation** — no installer ships with this source repository.
- **Runtime compatibility claims** — each target must be tested against the capabilities it declares, especially blocking hooks, style activation, and remote-session control.

## Design history

- [`docs/component-model.md`](./docs/component-model.md) — source types, dependencies, and source/distribution boundaries.
- [`docs/implementation-handoff.md`](./docs/implementation-handoff.md) — the original first-slice handoff.
- [`docs/superpowers/`](./docs/superpowers/) — design specs and review rounds for the retired `org-repo-manifest` implementation. Older Claude-specific packages remain available in Git history.

## License

MIT — see [LICENSE](./LICENSE).
