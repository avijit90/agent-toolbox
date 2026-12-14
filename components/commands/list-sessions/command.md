---
name: list-sessions
description: List saved coding-agent sessions available to resume.
argument-hint: [optional-search-term]
depends_on: components/skills/remote-session-dispatch
---

Invoke the **List saved sessions** operation in `components/skills/remote-session-dispatch/SKILL.md`. Apply the optional search term to the resolved display name and return at most 10 results.
