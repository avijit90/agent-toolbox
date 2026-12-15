---
description: "Evaluate an output style against a baseline using the style-evaluator skill."
---

Load the `style-evaluator` skill with the `skill` tool and follow it for the style path supplied below. If no path was supplied, ask where the style lives. The package registers two OpenCode approximations of the Claude output styles, the `radical-candor-v1` and `radical-candor-v2` agents (sources: `plugins/principal-engineer-eval/output-styles/` in the repository), and the grading prompt as the `style-grader` agent. Follow the skill's backend-contract requirements, repeat runs, grading, comparison, interpretation, and reporting guidance, and explain meaningful category movements instead of dumping result JSON. This package ships no OpenCode backend adapter for the skill; report that gap instead of improvising one.

## Request

$ARGUMENTS
