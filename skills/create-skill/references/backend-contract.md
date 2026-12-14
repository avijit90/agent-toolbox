# Agent backend contract

Description optimization (`scripts/run_eval.py`, `scripts/improve_description.py`, `scripts/run_loop.py`) needs a live agent. This skill does not know how any particular harness lists skills, detects that one was chosen, or authenticates. An **adapter** does: an executable that reads one JSON request on stdin and writes one JSON object on stdout.

Configure it with `--backend-command "<command>"` or the `SKILL_EVAL_COMMAND` environment variable. The command string is split shell-style; it is not run through a shell.

## Requests

Every request has a `kind`.

### `complete`: text completion

```json
{"kind": "complete", "prompt": "<full prompt text>", "model": "<model-id or null>"}
```

Response:

```json
{"response": "<model output text>"}
```

### `trigger`: does the agent choose this skill?

```json
{
  "kind": "trigger",
  "query": "<a realistic user message>",
  "skill": {"name": "<skill-name>", "description": "<candidate description>"},
  "model": "<model-id or null>"
}
```

Response:

```json
{"triggered": true}
```

The adapter must:

1. Make a skill with exactly this name and description visible to the agent the way the harness normally lists skills, alongside whatever skills the user normally has (competition matters).
2. Send `query` as the user's first message in a fresh session.
3. Report `true` only if the agent's first action selects that skill (invokes it, or reads its entry file). Any other first action, or a final answer with no tool use, is `false`.
4. Remove the temporary skill afterwards, on every exit path, including timeouts.
5. Be safe to run concurrently: the scripts issue many probes in parallel, so temporary skill names must not collide.

## Errors

Exit non-zero, print a reason on stderr, and write nothing on stdout. The scripts treat these as **backend failures, not trigger misses**:

- non-zero exit, timeout, non-JSON or non-UTF-8 output, or a missing/mistyped field raises `SkillBackendError`;
- `run_eval.py` excludes failed probes from the trigger rate and marks a query with no successful probe as `errored`, then exits with status 3;
- `run_loop.py` stops before proposing a new description if any query errored.

Fix the adapter rather than optimizing against its failures.

## Testing an adapter

`tests/fake_backend.py` is a deterministic adapter used by the offline tests. It shows the expected shapes and the failure modes. Before trusting a live optimization run, check your adapter by hand: one `complete` request, one `trigger` request that should clearly fire, and one that clearly should not.
