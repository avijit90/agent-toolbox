---
name: kill-rc
description: Stop a named running coding-agent session without killing the controller.
argument-hint: <control-name>
depends_on: components/workflows/remote-session-dispatch
---

Invoke the **Stop a session** operation in `components/workflows/remote-session-dispatch/workflow.md` using the supplied exact control name. Preserve all validation, ambiguity, and reserved-name safeguards.
