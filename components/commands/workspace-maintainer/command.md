---
name: workspace-maintainer
description: Invoke the workspace-maintainer coordinator for Workspace Kit update.
depends_on: components/agents/workspace-maintainer
---

Invoke `components/agents/workspace-maintainer` with the full user request, selected workspace or repo roots, any supplied change range, and existing authorization. Read its agent entry point and declared workflow dependency. Preserve scope and authorization across handoffs; do not replace the coordinator with a generic prompt or require earlier modes to run.
