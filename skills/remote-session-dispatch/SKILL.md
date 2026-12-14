---
name: remote-session-dispatch
description: Orchestrate named interactive coding-agent sessions from a controller session or chat channel. Use to spawn, discover, resume, monitor, and stop sessions that a user can take over through a remote-control interface. Requires a host adapter for session storage, process control, terminal launching, and remote-control takeover.
---

# Remote session dispatch

Coordinate long-lived interactive coding-agent sessions from a controller. The user may be driving through a chat client and cannot answer prompts on the host, so every operation must be non-interactive and replies must be compact.

This is the portable skill. It does not prescribe a CLI command, transcript location, terminal emulator, chat provider, or remote-control product. A distribution adapter supplies those integrations and must report unsupported capabilities rather than silently dropping them.

## Required host capabilities

| Capability | Required behavior |
|---|---|
| Named sessions | Assign a stable control name containing only letters, digits, and hyphens. |
| Session discovery | Return session ID, display name, project path, modification time, and approximate turn count. |
| Interactive launch | Start an independent session without leaking controller environment markers into the child. |
| Resume | Resume by display name or full session ID without starting a duplicate. |
| Remote control | Mark spawned or resumed sessions as available for remote takeover. |
| Process control | List exact running sessions and stop only the requested one. |
| Non-interactive working directory | Launch in a pre-trusted directory chosen by the host configuration; never wait for a trust prompt. |

The original deployment used a fixed `~/Projects` directory, macOS Terminal, Claude Remote Control, and Telegram. Those are adapter choices, not part of this portable contract.

## Names and identity

Keep two identifiers distinct:

- **Control name** — identifies the running process for monitoring and stopping. Restricted to `[A-Za-z0-9-]+`.
- **Display name** — identifies saved sessions for discovery and resume. It may contain spaces and other characters.

When spawning, set both to the same requested name where the host supports it. If a user later renames a session, monitoring shows `control-name → display-name`; stopping still uses the control name.

## Adapter operations

The host adapter implements these logical operations. Their wire format and native commands are distribution concerns.

| Operation | Input | Result |
|---|---|---|
| `spawn` | control name, optional prompt, configured working directory, remote takeover enabled | control name, session ID when available |
| `list_saved` | optional display-name query, limit | saved sessions, newest first |
| `resume` | display name or session ID, control name, working directory, remote takeover enabled | resumed control name and original display name |
| `list_running` | none | control name, PID, working directory, optional display name |
| `stop` | exact control name | stopped, force-stopped, not found, ambiguous, or failed |

## Spawn a session

Entry point: `plugins/telegram-tower/commands/spawn-rc.md`.

1. Parse the first argument as the control name and the remainder as the optional initial prompt.
2. Reject missing names or characters outside `[A-Za-z0-9-]` with: `Invalid name '<input>'. Use only letters, digits, and hyphens.`
3. Ask the adapter to set the display name to the control name before sending the user's initial prompt. Do not assume a particular in-session rename command.
4. Launch an independent interactive session in the configured pre-trusted working directory with remote takeover enabled.
5. Ensure controller-only environment variables and credentials are not inherited by the child unless explicitly required by the adapter.
6. Reply: `Spawned '<name>' in <working-directory> — open your remote-control client to take over.` On failure, return the adapter's error without exposing intermediate shell commands.

## List saved sessions

Entry point: `plugins/telegram-tower/commands/list-sessions.md`.

For each saved session, derive the display name in this order:

1. Explicit custom session name.
2. Host-generated conversation summary.
3. First user prompt, truncated to 60 characters.

Match an optional search term case-insensitively against that display name. Sort newest first and return at most 10 results:

```text
Recent sessions:
1. <display-name> · <project-path> · <relative-time> · <turns> turns · id: <8-char-id>

Use resume-rc <name-or-id> to resume.
```

If the host index is incomplete, the adapter must fall back to available transcript metadata. Reply `No sessions found.` or `No sessions matching '<term>'.` when appropriate.

## Resume a session

Entry point: `plugins/telegram-tower/commands/resume-rc.md`.

1. Resolve the identifier in this order: exact case-insensitive display-name match; unique session-ID prefix of at least 8 hexadecimal characters; unique display-name substring.
2. If several substring matches remain, list their full IDs and ask the user to disambiguate. Do not resume one arbitrarily.
3. If none match, reply: `No session matches '<input>'. Use list-sessions to see what's available.`
4. Default the new control name to the resolved display name when valid; otherwise use `resumed-<8-char-id>`. An optional second argument overrides it.
5. Resume in the configured pre-trusted working directory with remote takeover enabled.
6. Reply: `Resumed '<control-name>' (was: <original-display-name>) — open your remote-control client to take over.` Omit the parenthetical when the names match.

## List running sessions

Entry point: `plugins/telegram-tower/commands/list-rc.md`.

List only sessions spawned or resumed through this skill. Exclude the controller itself. For each, show control name, PID, working directory, and display name when it differs:

```text
Running sessions:
1. <control-name> [→ <display-name>] (pid <pid>, <working-directory>)

Use kill-rc <control-name> to stop one.
```

Reply `No spawned sessions running.` when empty.

## Stop a session

Entry point: `plugins/telegram-tower/commands/kill-rc.md`.

1. Validate `[A-Za-z0-9-]+`. Reject names containing or equal to the reserved controller terms `dispatcher`, `channels`, `telegram`, or `tower`, case-insensitively, with: `Refusing to kill — '<name>' is reserved.`
2. Match the complete control name, never an unbounded substring.
3. Zero matches: `No session running with control name '<name>'. Use list-rc to see what's running.`
4. Multiple matches: list PIDs and adapter details; do not stop anything.
5. Exactly one: request graceful termination, verify exit, then request forced termination only if still alive. Report `Killed`, `Force-killed`, or a precise failure. Never kill the controller or an unrelated process.
