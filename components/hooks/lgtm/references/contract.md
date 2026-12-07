# lgtm hook contract

The lgtm component is a portable **before-tool-call** policy check. It approves calls that match no deny rule, denies clear matches, and defers ambiguous input to the host's normal permission engine.

A distribution adapter must translate the native event into this normalized input, invoke `scripts/evaluate.js`, then translate the decision back to the host. The source component deliberately knows nothing about native settings paths, event envelopes, or hook registration.

## Input

Send one JSON object on stdin:

```json
{
  "tool": {
    "name": "Bash",
    "input": { "command": "git status" }
  },
  "denyRules": ["Bash(git push:*)", "Read(**/.env)"],
  "context": { "cwd": "/work/example" }
}
```

| Field | Required | Meaning |
|---|---|---|
| `tool.name` | yes | Native tool name. MCP-qualified names are supported. |
| `tool.input` | no | Tool arguments as an object. |
| `denyRules` | yes | Fully resolved deny-rule strings from the host's user/project policy. |
| `context.cwd` | no | Working directory for audit logging. |

The adapter must merge deny rules according to the host's policy semantics before invocation. Missing or malformed input produces `defer`, never a silent allow.

## Output

Stdout is one JSON object:

```json
{
  "decision": "allow | deny | defer",
  "reason": "Human-readable explanation"
}
```

- **allow** — no deny rule matched.
- **deny** — a supported deny rule clearly matched.
- **defer** — a rule or payload could not be evaluated safely; the host's ordinary permission behavior must decide.

A target that cannot represent all three decisions does not fully satisfy this hook contract. In particular, converting `defer` to `allow` is unsafe.

## Supported deny rules

| Pattern | Behavior |
|---|---|
| `Tool` | Match any invocation of that tool. |
| `Bash(git push)` | Exact command match. |
| `Bash(git push:*)` | Command-prefix match. |
| `WebFetch(domain:example.com)` | Host equals the domain or is its subdomain. |
| `Read(.env)` / `Read(**/.env)` | Glob on `file_path`, `path`, or `notebook_path`. `**/X` matches at any depth including root; `X/**` matches beneath `X/`; bare basenames match anywhere. |
| `mcp__github` | Match every tool qualified under that MCP server prefix. |
| `mcp__github__create_issue` | Exact MCP-qualified tool name. |

Unsupported rule syntax yields `defer`. The evaluator fails closed with respect to unrecognized policy rather than guessing.

## Audit log

Decisions are appended as JSON lines to `${LGTM_LOG_FILE}`. If unset, the default is `~/.agent-toolbox/logs/lgtm.jsonl`. Set `LGTM_LOG_FILE=""` to disable logging. Long string inputs are truncated in log entries, and logging failures never change a decision.

## Self-test

From a source checkout:

```bash
node components/hooks/lgtm/scripts/run-tests.js
```

Add `--verbose` to print normalized decisions. The suite covers safe calls, exact and prefix commands, file globs, domains, MCP-qualified tools, ambiguous rules, and malformed input. These are real local tests of the decision engine, not live harness integration tests.
