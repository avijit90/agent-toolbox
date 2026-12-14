# Slop in docs

"Slop" is text that costs reading time without adding facts: filler, padding, hype, and the verbal habits of generated prose. In agent docs it also costs context on every turn. `scripts/slop_scan.py` finds phrase-level candidates; this file says how to judge and fix them.

## The two moves

- **Delete** when the sentence carries no fact the reader needs. Most slop goes this way.
- **Rewrite** when a fact is buried in it: keep the fact, drop the wrapping.

Never "improve" slop into nicer-sounding slop.

## Categories

| Category | Looks like | Move |
|---|---|---|
| **Generic advice** | "Write clean code", "Follow best practices", "Handle errors appropriately", "Write tests for new features" | Delete. If a real project rule hides behind it, state the rule ("All handlers return `Result<T>`; never throw"). |
| **Invented sections** | "Common Development Tasks", "Tips for Development", "Support and Documentation" with nothing project-specific | Delete the section. |
| **Signposting** | "This section describes…", "Below you will find…", "In this document we will…", "It's worth noting that…", "Note that…" | Delete the signpost; keep what follows. |
| **Hype words** | robust, seamless, powerful, comprehensive, cutting-edge, blazing fast, effortless, elegant, world-class, state-of-the-art | Delete, or replace with a measurable fact ("p99 under 20 ms"). |
| **Generated-prose tells** | delve, leverage (as a verb for "use"), utilize, harness, unlock, empower, streamline, navigate the complexities, a testament to, in today's fast-paced | Use the plain word ("use"), or delete. |
| **Hedging and padding** | "simply", "just", "basically", "essentially", "in order to", "it is important to note", "please make sure to" | Delete the padding word; "in order to" → "to". |
| **Obvious code info** | "The `UserService` class handles user operations." | Delete; the name says it. |
| **Verbose explanations** | Three sentences explaining what JWT is | Compress to the project fact: "Auth: JWT (HS256) in `Authorization: Bearer`." |
| **One-off history** | "We fixed a bug in commit abc123 where…" | Delete, or turn into a gotcha if it can recur. |
| **Stale TODOs** | "TODO: document deploy" from long ago | Do it, or delete it and report the gap. |
| **Emoji and decoration** | Emoji bullets, bold on every other phrase, badges for things that don't exist | Remove decoration that isn't navigation. |
| **Duplication** | The same paragraph in README and AGENTS.md, or in two nested AGENTS.md files | Keep one home; link from the other. |

## Judging candidates

`slop_scan.py` matches phrases, so it has false positives. Keep a finding only if, in context, the phrase adds nothing. "Leverage" in a sentence about mechanical leverage, "robust" as the name of a statistics method, or "just" meaning "only" in a precise rule are fine.

## Examples

Before:
> ## Overview
> This section describes the architecture. Our robust, scalable API leverages Fastify to seamlessly handle requests. It's worth noting that all routes are validated.

After:
> ## Architecture
> Fastify app in `src/server.ts`; every route validates its body with a zod schema from `src/schemas/`.

Before:
> Please make sure to always run the tests before committing in order to ensure code quality.

After: *(deleted: the pre-commit hook runs them)*, or, if there is no hook:
> Run `pnpm test` before committing; CI blocks merges on failure.
