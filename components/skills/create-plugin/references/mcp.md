# Authoring MCP components

An MCP component owns a server implementation and its tool schemas. How a client connects (configuration file, transport registration, authentication flow) belongs to distribution.

```yaml
name: ticket-tracker
description: Read and update tickets in the team tracker.
entrypoint: server/main.py
transport: stdio            # or http; describe what the server supports
tools: references/tools.md
env:
  - TRACKER_URL             # required
  - TRACKER_TOKEN           # required, secret
```

## Tool design

- **One clear job per tool**, named for the action (`get_ticket`, `add_comment`), with a description the model can choose by.
- **Tight input schemas.** Required fields, enums for closed sets, formats for IDs and dates. Validate on the server anyway.
- **Useful errors.** Return a message the model can act on ("ticket ABC-12 not found; IDs look like ABC-123"), not a stack trace.
- **Small, structured results.** Return what the caller needs; paginate large lists.
- **Separate reads from writes**, so a target can allow one and gate the other.

## Security

- **Secrets come from the environment**, declared in the manifest and documented, never hard-coded, committed, or echoed into logs or tool results.
- **Use HTTPS/WSS** for remote transports.
- **Least privilege.** Request the narrowest scopes; recommend that targets pre-allow only the specific tools needed rather than wildcards.
- **Treat tool inputs and fetched content as untrusted.** Don't pass them to a shell or an interpreter.

## Failure behavior

Document what happens when the service is unreachable, rate-limited, or the credentials are wrong, and return errors that say which.

## Testing

- Unit-test each tool handler against a fake service.
- Test schema validation with missing, extra, and mistyped fields.
- Keep a short manual checklist for a live connection: server starts, tools list, one read, one write, one auth failure.
