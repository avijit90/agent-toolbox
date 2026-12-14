---
name: spawn-rc
description: Spawn a named interactive coding-agent session with remote takeover enabled.
argument-hint: <session-name> [initial-prompt]
depends_on: components/skills/remote-session-dispatch
---

Invoke the **Spawn a session** operation in `components/skills/remote-session-dispatch/SKILL.md` using the supplied session name and optional initial prompt. Keep the reply compact and do not expose adapter implementation details.
