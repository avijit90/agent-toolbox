# Reaching a live agent from a script

Some skills bundle scripts that must reach a live agent: an evaluator that runs prompts, an optimizer that probes whether a skill triggers, a skill that spawns sessions. Don't hard-wire one CLI into the script. Define a small contract and let a backend fulfill it, so the pipeline can be tested offline and pointed at another agent later.

## Shape of a good contract

- **An executable command**, configured by flag or environment variable, split shell-style (not run through a shell).
- **One JSON request on stdin, one JSON object on stdout.** Include a `kind` field when there is more than one operation.
- **Minimal fields.** Only what the component needs (`prompt`, `model`, `session_id`), and nothing about how the harness does it.
- **A documented error channel.** Non-zero exit with a reason on stderr. The caller treats a non-zero exit, a timeout, non-JSON or non-UTF-8 output, and a missing or mistyped field as a backend error.

## Backend failure is not a result

This is the rule most often broken. A crashed adapter must never be scored as a behavior outcome: not as "the skill didn't trigger", not as "the style failed", not as "the check passed". Count failures separately, exclude them from rates, and stop (or exit non-zero) when a measurement has no successful sample.

## Ship a fake

Bundle a deterministic fake adapter in `tests/`. It documents the shapes by example, makes the pipeline testable offline, and lets tests exercise every failure mode (crash, timeout, bad JSON, missing field).

## Examples in this repository

- `skills/style-evaluator/scripts/agent_backend.py`: multi-turn prompts with style activation.
- `skills/create-skill/scripts/agent_backend.py`: text completion plus a skill-trigger probe.
