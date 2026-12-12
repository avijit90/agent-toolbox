# Authoring hooks

A hook is behavior that runs on an event, deterministically, without the agent deciding to run it. The portable part is the event's meaning, the decision logic, and its tests. Native event names, envelopes, configuration files, and output fields belong to distribution adapters.

```yaml
name: block-force-push
description: Deny force-pushes to protected branches before the command runs.
event: before-tool-call
blocking: true            # requires a target whose before-tool event can block
entrypoint: scripts/evaluate.js
contract: references/contract.md
tests: scripts/run-tests.js
```

## Define a normalized contract

Write `references/contract.md` describing the input the decision logic receives (tool name, arguments, working directory) and the output it returns, independent of any harness. A common shape:

- **allow**: the call proceeds;
- **deny** with a reason: the call is blocked and the reason is shown;
- **defer**: the hook has no opinion; the harness's normal permission flow decides.

Adapters translate each harness's envelope into this input and the decision back into native output. The decision code never sees native fields.

## Required capabilities

State what the target must support, and what happens on a weaker target:

- a **blocking** before-tool event (warn-only targets do not satisfy a deny contract);
- which events are needed (before tool call, after tool call, session start, stop);
- whether it needs to see command arguments, file paths, or file contents.

## Safety

- **Fail safe on bad input.** Malformed or unexpected payloads should defer (or deny, for security hooks), never silently allow.
- **Validate before use.** Check tool names and paths against expected formats; reject path traversal (`..`) and sensitive targets (`.env`, key files) when the hook guards writes.
- **Quote every variable** in shell entrypoints and avoid `eval`; the input is untrusted.
- **Set a timeout** and make the hook fast. Hooks on hot events run constantly.
- **Design for independence.** Several hooks on one event may run in parallel, in any order, without seeing each other's output.
- **Log decisions** when auditing matters, without logging secrets from the payload.

## Testing

Hooks are the easiest component to test well, so test them thoroughly:

- table-driven cases for allow, deny, and defer;
- malformed payloads, empty input, huge input, odd encodings;
- path and glob edge cases;
- property or fuzz cases with a fixed seed, so failures reproduce.

A mutation check (deliberately break the decision and confirm a test fails) proves the tests have teeth.
