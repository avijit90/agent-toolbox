# Agent Toolbox

Source repository for reusable coding-agent components. Components describe behavior for any coding agent — the source assumes no particular coding CLI. Consumers select one component or a named plugin that groups several components.

## Source catalog

Everything under `components/` is the authoring layout: self-contained, install-independent, referenced by repository-relative paths.

```
components/
├── skills/
│   └── draft-repo-instructions/    # drafting skill
│       ├── SKILL.md
│       └── references/             # template, conventions, section guides, heuristics, exemplar
├── agents/
│   └── repo-instructions-auditor/  # read-only auditor
│       ├── agent.md
│       └── references/             # rubric, canonical conventions
└── plugins/
    └── repo-instructions/          # plugin definition (composition, no copies)
        ├── plugin.yaml
        └── evals/
```

Component types in the catalog so far: **skills**, **agents**, **plugins**. Rules, hooks, and MCP servers join the catalog when there is content to put in them.

### Skills

| Component | Purpose |
|---|---|
| [`draft-repo-instructions`](./components/skills/draft-repo-instructions) | Produces repository guidance in `AGENTS.md` for coding agents: detects the build stack, auto-fills Commands, then interactively prompts for Purpose, Features, Architecture, Gotchas, and Conventions selection. Previews before writing; bundled template, canonical conventions, section guides, and heuristics. |

### Agents

| Component | Purpose |
|---|---|
| [`repo-instructions-auditor`](./components/agents/repo-instructions-auditor) | Read-only auditor for `AGENTS.md`. Scores against a 7-criterion rubric (A–F per criterion), returns findings **with evidence**, and proposes full-section replacements. Carries its own rubric and canonical-conventions reference, so it works when selected on its own. |

### Plugins

| Plugin | Description | Components (repo-relative) |
|---|---|---|
| [`repo-instructions`](./components/plugins/repo-instructions) | Draft and audit repository guidance for coding agents. | [`components/skills/draft-repo-instructions`](./components/skills/draft-repo-instructions), [`components/agents/repo-instructions-auditor`](./components/agents/repo-instructions-auditor) |

A plugin is a composition of independently addressable components. The `plugin.yaml` definition is a Toolbox source file: it references component directories and contains no copies of their content. Distribution tooling — not this repository — will produce the manifests each target harness expects. Eval fixtures for the plugin's workflows live with the plugin (`evals/`), including a static verifier:

```
python3 components/plugins/repo-instructions/evals/verify.py
```

Static checks cover the plugin references, component self-containment, fixture completeness, and legacy-marketplace validity. Live agent runs of the drafting/audit workflows are separate, manual, and documented in [`components/plugins/repo-instructions/evals/README.md`](./components/plugins/repo-instructions/evals/README.md).

## Legacy Claude marketplace

During the migration to the source catalog above, this repo also remains the `avi-claude-forge` Claude Code marketplace. Existing entries and the directories they reference stay valid.

| Plugin | Purpose |
|---|---|
| [`org-repo-manifest`](./plugins/org-repo-manifest) | Draft and audit CLAUDE.md files against an org rubric. The `repo-instructions` source components are the portable migration of this workflow. |
| [`telegram-tower`](./plugins/telegram-tower) | Spawn, list, resume, and kill Claude Code sessions with Remote Control enabled. Telegram-driven dispatcher pattern. |
| [`lgtm`](./plugins/lgtm) | PreToolUse hook that stamps "LGTM" on tool calls unless they match deny rules; bundled self-test and decision log. |
| [`principal-engineer-eval`](./plugins/principal-engineer-eval) | Radical-candor output styles plus a quantitative evaluation harness for style behavior. |

### Install

```
/plugin marketplace add avijit90/agent-toolbox
/plugin install org-repo-manifest@avi-claude-forge
```

After install, run `/reload-plugins` to activate.

### Update

```
/plugin marketplace update avi-claude-forge
```

## What is deferred

- **Adapter generation and per-harness manifests** — turning `plugin.yaml` into the packages each harness consumes belongs in a future distribution repository. Microsoft APM and Rulesync are candidates for that work.
- **Registries and installation** — no installer ships with this slice.
- **Migration of the remaining marketplace plugins** — `telegram-tower` (needs Claude Remote Control and macOS), `lgtm` (depends on Claude's permission behavior), and `principal-engineer-eval` (Claude-specific runner) stay in place until their portable and harness-specific parts can be evaluated separately.

## Design history

- [`docs/implementation-handoff.md`](./docs/implementation-handoff.md) — the handoff defining this source-layout slice.
- [`docs/superpowers/`](./docs/superpowers/) — design specs and review rounds for the legacy `org-repo-manifest` plugin.

## License

MIT — see [LICENSE](./LICENSE).
