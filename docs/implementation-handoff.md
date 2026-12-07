# Agent Toolbox implementation handoff

> **Status:** Completed. All four legacy plugins have since been migrated and the legacy marketplace and `plugins/` tree removed; `components/` is now the sole source layout.

Agent Toolbox is the source repository for reusable coding-agent components. A consumer should be able to select one component or a named plugin that groups several components. The source should describe their behavior without assuming one coding CLI.

Repository: https://github.com/avijit90/agent-toolbox

## Scope

Implement the source layout and migrate one representative workflow. Adapter generation, package manifests for specific harnesses, registries, and installation belong in a future distribution repository. Microsoft APM and Rulesync are candidates for that work. No installer or second repository is needed for this slice.

## Source layout

```text
components/
├── skills/
│   └── draft-repo-instructions/
│       ├── SKILL.md
│       └── references/
├── agents/
│   └── repo-instructions-auditor/
│       └── agent.md
└── plugins/
    └── repo-instructions/
        └── plugin.yaml
```

The plugin is a composition of independently addressable components. Use repository-relative directory paths for references. The plugin definition is a Toolbox source file. Future distribution tooling will produce the manifests expected by each target.

```yaml
name: repo-instructions
description: Draft and audit repository guidance for coding agents.
components:
  - components/skills/draft-repo-instructions
  - components/agents/repo-instructions-auditor
```

Add component types such as rules, hooks, and MCP when there is content to put in them. Keep a component's required references, templates, and scripts with it so they also work when the component is selected on its own. Keep plugin-wide evaluation fixtures with the plugin where useful.

## First implementation slice

1. Use the existing `org-repo-manifest` plugin as the starting point. Reuse its drafting workflow, stack detection guidance, and audit rubric.
2. Create a portable drafting skill that produces repo guidance in `AGENTS.md`. Replace Claude-specific command dispatch and tool names with instructions that work in a normal agent session. Bundle the template and other resources the skill needs. Preserve the preview before writing.
3. Create a separately usable auditor prompt. Give it its own access to the rubric and any required references. Preserve the read-only audit and include evidence in findings.
4. Define the `repo-instructions` plugin with references to both directories. Update the root README to describe the source catalog and show how to locate each individual component and the plugin. Existing Claude marketplace entries and their referenced directories should stay available during this migration.
5. Reuse an existing fixture to check that the draft and audit workflows have the resources they need. Verify that the plugin references resolve, each component can be used independently, and the legacy marketplace still points to valid packages. Report static checks separately from any live agent runs.

The existing `telegram-tower` requires Claude Remote Control and macOS. `lgtm` depends on Claude's permission behavior, and `principal-engineer-eval` has a Claude-specific runner. Leave their migration for later, when their portable and harness-specific parts can be evaluated separately.

## Done when

- A contributor can find and edit a skill, an auditor, and the plugin definition in the source layout.
- The plugin references existing component directories, with no copies of component content inside the plugin.
- The drafter and auditor have working references when selected on their own.
- The README distinguishes the new authoring layout from the existing Claude marketplace and explains what is deferred.
