---
name: remote-session-dispatch
description: Orchestrate named interactive coding-agent sessions from a controller session or chat channel. Use to spawn, discover, resume, monitor, and stop sessions that a user can take over through a remote-control interface. Requires a host adapter for session storage, process control, terminal launching, and remote-control takeover.
---

# remote-session-dispatch (Codex entry point)

This is a thin Codex entry point. The skill itself lives in the canonical file `skills/remote-session-dispatch/SKILL.md` at the root of the Agent Toolbox plugin, three directories above this file's folder (`../../../skills/remote-session-dispatch/SKILL.md`).

1. Read that canonical `SKILL.md` in full before doing anything else.
2. Follow it exactly. Resolve every relative path it names (`references/`, `scripts/`, `assets/`, other skills) against the canonical skill's folder, `skills/remote-session-dispatch/`, not against this wrapper's folder.
3. If the canonical file cannot be read, say so and stop. Do not reconstruct the skill from the description above.
