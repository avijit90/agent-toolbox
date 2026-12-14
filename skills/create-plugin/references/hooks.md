# Authoring hooks

A hook runs a command on an event, deterministically, without the model deciding to run it. A plugin declares its hooks in `hooks/hooks.json` (or a `hooks` field in its manifest):

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          { "type": "command", "command": "${CLAUDE_PLUGIN_ROOT}/hooks/block-force-push.sh", "timeout": 10 }
        ]
      }
    ]
  }
}
```

## Events and decisions

- Common events: `PreToolUse` and `PostToolUse` (with a tool-name `matcher`), `UserPromptSubmit`, `SessionStart`, `Stop`, `SubagentStop`, `Notification`, `PreCompact`.
- The hook gets a JSON payload on stdin (session id, tool name, tool input, working directory).
- Exit 0 allows. Exit 2 blocks and shows stderr to the model. For finer control, print JSON on stdout, for example `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "..."}}`; `permissionDecision` can be `allow`, `deny` or `ask`.
- Keep the decision logic in a script you can test outside Claude Code, and keep the JSON wrapping thin.

## Safety

- **Fail safe on bad input.** Malformed or unexpected payloads should fall through to the normal permission flow (or deny, for security hooks), never silently allow.
- **Validate before use.** Check tool names and paths against expected formats; reject path traversal (`..`) and sensitive targets (`.env`, key files) when the hook guards writes.
- **Quote every variable** in shell scripts and avoid `eval`; the input is untrusted.
- **Set a timeout** and make the hook fast. Hooks on hot events run constantly.
- **Design for independence.** Several hooks on one event may run in parallel, in any order, without seeing each other's output.
- **Log decisions** when auditing matters, without logging secrets from the payload.

## Testing

Hooks are the easiest component to test well, so test them thoroughly:

- table-driven payloads for allow, deny and ask;
- malformed payloads, empty input, huge input, odd encodings;
- path and glob edge cases;
- a mutation check (deliberately break the decision and confirm a test fails) to prove the tests have teeth.
