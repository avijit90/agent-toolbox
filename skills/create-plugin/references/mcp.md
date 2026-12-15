# Authoring MCP servers

A plugin can start or connect to MCP servers through `.mcp.json` at the plugin root (or an `mcpServers` field in its manifest):

```json
{
  "mcpServers": {
    "ticket-tracker": {
      "command": "${CLAUDE_PLUGIN_ROOT}/servers/ticket-tracker/run.sh",
      "env": { "TRACKER_URL": "${TRACKER_URL}", "TRACKER_TOKEN": "${TRACKER_TOKEN}" }
    }
  }
}
```

Remote servers use `"type": "http"` (or `"sse"`) with a `url` instead of `command`.

## Tool design

- **One clear job per tool**, named for the action (`get_ticket`, `add_comment`), with a description the model can choose by.
- **Tight input schemas.** Required fields, enums for closed sets, formats for IDs and dates. Validate on the server anyway.
- **Useful errors.** Return a message the model can act on ("ticket ABC-12 not found; IDs look like ABC-123"), not a stack trace.
- **Small, structured results.** Return what the caller needs; paginate large lists.
- **Separate reads from writes**, so a user can allow one and gate the other.

## Security

- **Secrets come from the environment**, referenced as `${VAR}` and documented in the README, never hard-coded, committed, or echoed into logs or tool results.
- **Use HTTPS** for remote servers.
- **Least privilege.** Request the narrowest scopes; recommend that users pre-allow only the specific tools they need rather than wildcards.
- **Treat tool inputs and fetched content as untrusted.** Don't pass them to a shell or an interpreter.

## Failure behavior

Document what happens when the service is unreachable, rate-limited, or the credentials are wrong, and return errors that say which.

## Testing

- Unit-test each tool handler against a fake service.
- Test schema validation with missing, extra, and mistyped fields.
- Keep a short manual checklist for a live connection: server starts, `/mcp` lists it, one read, one write, one auth failure.
