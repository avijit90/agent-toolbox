# Plugin manifests

A plugin is a named composition. Its `plugin.yaml` lists component directories by repository-relative path and contains no copies of their content.

```yaml
name: release-kit
description: Draft release notes and guard protected branches during a release.
components:
  - components/skills/release-notes
  - components/commands/release-notes
  - components/hooks/block-force-push
```

## Rules

- `name` matches the plugin directory name.
- `description` says what the composition is for, in one sentence.
- Every entry under `components` has exactly the shape `components/<type>/<name>`, points at a non-plugin type, and resolves to a directory containing that type's entry-point file.
- No entry-point files (`SKILL.md`, `agent.md`, `command.md`, `workflow.md`, `style.md`, `hook.yaml`) inside the plugin directory. A copy drifts from its source the first time either is edited.
- Plugin-wide evaluation assets may live in `components/plugins/<name>/evals/` when they exercise the composition rather than one component.

## Designing the composition

- **Group by job, not by type.** A plugin is what someone installs to get one job done. "Everything with hooks" is not a plugin.
- **Every command's dependency is in the plugin too.** A command without the skill or workflow it invokes is broken on install.
- **Check overlap.** A component may belong to several plugins. Prefer reuse over a second copy with small edits.
- **Keep it small.** Each extra component is something a user must understand. Leave out what the job doesn't need.

## What packaging adds

The native manifest for each harness, the install layout, path variables, marketplace metadata, and version pinning. None of it belongs in `plugin.yaml`. For Claude Code, this skill's `adapters/claude/build.py` generates all of it from `plugin.yaml` and the components (see `adapters/claude/mapping.md`); other targets still come from distribution.
