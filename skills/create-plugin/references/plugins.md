# Plugin manifests and layouts

## Standalone plugin

One plugin per repository. The manifest sits at `.claude-plugin/plugin.json`; component folders sit beside it at the root and are found by default.

```json
{
  "name": "release-kit",
  "version": "1.0.0",
  "description": "Draft release notes and guard protected branches during a release.",
  "author": { "name": "your-name" },
  "repository": "https://github.com/you/release-kit",
  "license": "MIT"
}
```

To make it installable with `/plugin marketplace add you/release-kit`, add `.claude-plugin/marketplace.json` with one entry whose `source` is `"./"`.

## Marketplace with a shared skills folder

Several plugins in one repository that share one `skills/` folder (the Agent Toolbox layout, also used by obra/superpowers and mattpocock/skills). There is no `plugin.json`; each entry in `.claude-plugin/marketplace.json` is the plugin's manifest:

```json
{
  "name": "release-kit",
  "source": "./",
  "strict": false,
  "version": "1.0.0",
  "description": "Draft release notes and guard protected branches during a release.",
  "skills": ["./skills/release-notes"],
  "agents": ["./plugins/release-kit/agents/release-notes-reviewer.md"],
  "commands": ["./plugins/release-kit/commands/release-notes.md"]
}
```

- `"strict": false` says the entry is the whole manifest.
- `skills` lists exactly the skills this plugin loads, so plugins can share one folder without loading each other's skills.
- Keep `agents/`, `commands/`, `output-styles/` and `hooks/` out of the repository root. Claude Code loads those default folders into every plugin whose source is the root, whatever the entry lists.

## Rules

- `name` is kebab-case and unique in the marketplace.
- `description` says what the plugin is for, in one sentence.
- `version` follows semantic versioning and is bumped on every release, because installed users are pinned to it.
- Every path in an entry starts with `./` and exists.
- Every skill a command or agent points at ships in the same plugin. A command without its skill is broken on install.

## Designing the composition

- **Group by job, not by type.** A plugin is what someone installs to get one job done. "Everything with hooks" is not a plugin.
- **Check overlap.** A skill may belong to several plugins by path. Prefer that over a second copy with small edits.
- **Keep it small.** Each extra component is something a user must understand and something that costs context. Leave out what the job doesn't need.

## Other installers

APM (`apm.yml` at the repository root) installs the same `skills/` folder into Claude Code and other agents by git tag. It deploys skills, not agents or commands, which is another reason to keep the behavior in skills.
