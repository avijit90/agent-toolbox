# Authoring skills

A skill is a directory with `SKILL.md` (frontmatter + instructions) and optional bundled resources. For the full draft → test → review → improve loop, including evals and description optimization, use the `create-skill` skill. This file covers structure and review.

```
skill-name/
├── SKILL.md          name + description frontmatter, then instructions
├── references/       docs loaded only when a step needs them
├── scripts/          deterministic code the agent runs instead of rewriting
├── assets/           files used in the output (templates, examples)
└── evals/            evals.json and fixtures
```

## The description decides when the skill runs

The description is the only part always in context, and it is what the agent matches against a request. Write it to trigger:

- **Say what it does and when to use it**, in user terms: the requests, phrasings, and situations that should load it.
- **Name the near-misses it should win** ("even if they don't say X") and, if confusion is likely, what it is *not* for.
- **Be specific.** "Provides guidance for working with hooks" triggers on nothing in particular. "Use when the user wants to block, allow, or audit tool calls before they run…" does.
- **Stay short.** Every word is paid for on every turn by every session that has the skill installed. Aim for one to three sentences; hard ceiling around 1,024 characters.

## Progressive disclosure keeps the entry file legible

Three levels load at different times: the description (always), the `SKILL.md` body (when triggered), and bundled resources (when a step points at them). Use that:

- Put in `SKILL.md` what every run needs: the steps, in order, each with a clear completion criterion.
- Move what only some branches need into `references/`, behind a pointer that says *when* to read it ("Read `references/aws.md` if the target is AWS").
- Move repeated mechanical work into `scripts/`, so no run reinvents it.
- Keep `SKILL.md` well under 500 lines; add a table of contents to any reference over 300 lines.

## Writing style

- **Imperative instructions** ("Read the manifest", not "You should read the manifest").
- **Explain why** when a step matters. A reason generalizes to cases the rule didn't anticipate; an all-caps MUST does not.
- **Completion criteria on every step.** "Every modified file accounted for" drives thorough work; "produce a list" invites stopping early.
- **One home per fact.** Don't restate a rule in three places; point to it.
- **Works on every host.** The skill runs on Claude Code, Codex, OpenCode and Pi, so name capabilities ("ask the user", "search the files", "start a fresh-context helper") rather than one host's tool names. Host bindings belong in each host's agent or command entry point (see `hosts.md`).

## Common mistakes

| Mistake | Fix |
|---|---|
| Vague description with no trigger phrases | Rewrite around concrete user requests and near-misses |
| Everything in `SKILL.md` | Move branch-specific detail into `references/` with conditional pointers |
| References nothing points to | Add a pointer with a trigger condition, or delete the file |
| A rule stated in three places | Keep one home and link to it |
| Steps without a done condition | Add a checkable completion criterion |
| No evals for an output that can be checked | Add `evals/evals.json` with objective assertions |
