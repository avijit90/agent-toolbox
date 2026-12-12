---
name: workspace-explorer
description: Invoke the workspace-explorer coordinator for Workspace Kit discover.
depends_on: components/agents/workspace-explorer
---

Invoke `components/agents/workspace-explorer` with the full user request, selected workspace or repo roots, any supplied change range, and existing authorization. Read its agent entry point and declared workflow dependency. Preserve scope and authorization across handoffs; do not replace the coordinator with a generic prompt or require earlier modes to run.
