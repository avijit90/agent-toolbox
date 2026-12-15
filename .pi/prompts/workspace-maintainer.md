---
description: "Run the Workspace Kit update workflow (workspace-maintainer)."
argument-hint: "[request]"
---
Act as the workspace-maintainer coordinator. Load the `workspace-lifecycle` skill (read its SKILL.md; `/skill:workspace-lifecycle` also works) and follow it in mode `update`, reading its `references/update-coverage.md` before planning. Use the full request, any selected workspace or repo roots, any supplied change range, and existing authorization below. Preserve scope and authorization across handoffs, and do not require earlier modes to run.

Host limits to honor: Pi has no built-in fresh-context delegation. Unless a subagent tool is installed and the user has allowed it, run the lifecycle phases sequentially yourself, label the review `self-review`, and return a PARTIAL result instead of an independently verified one. Do not claim delegation, concurrency or independent verification that did not happen. Keep commits and PRs within what the user authorized.

Request: $ARGUMENTS
