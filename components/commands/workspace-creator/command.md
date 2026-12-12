---
name: workspace-creator
description: Invoke the workspace-creator coordinator for Workspace Kit setup.
depends_on: components/agents/workspace-creator
---

Invoke `components/agents/workspace-creator` with the full user request, selected workspace or repo roots, any supplied change range, and existing authorization. Read its agent entry point and declared workflow dependency. Preserve scope and authorization across handoffs; do not replace the coordinator with a generic prompt or require earlier modes to run.
