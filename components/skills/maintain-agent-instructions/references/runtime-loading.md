# Runtime loading

Which instruction files an agent actually sees decides where guidance must live and whether splitting it saves anything. Use the facts below for the runtimes they cover. For any other runtime, or a version newer than the one noted, check its documentation before relying on a behavior, and say in the handback what you verified and what you assumed.

Last verified 2026-12-12 against the sources named in each section.

## Claude Code

Source: Claude Code memory documentation (`code.claude.com/docs/en/memory`).

- **Files loaded at launch:** `CLAUDE.md` and `CLAUDE.local.md` in the working directory and every parent directory, concatenated from the broadest directory down to the working directory. Files add to each other; nothing overrides. User-level and managed-policy files load too, before project files.
- **Nested files:** a `CLAUDE.md` in a subdirectory below the working directory loads when the agent reads, writes, or edits a file in that subdirectory, not at launch.
- **AGENTS.md:** read natively (from v2.1.277) only when no `CLAUDE.md` or `CLAUDE.local.md` exists in the working directory or above, under the default "Project instructions" setting. A repository with both a `CLAUDE.md` that does not import `AGENTS.md` and an `AGENTS.md` therefore gives Claude Code only the `CLAUDE.md` content. Whether nested `AGENTS.md` files load on demand is not documented; treat it as unverified.
- **Adapter:** the documented pattern is a `CLAUDE.md` containing `@AGENTS.md`, with any Claude-specific instructions below the import.
- **`@path` imports:** expanded at launch alongside the importing file, so an import does **not** reduce context cost. Paths resolve relative to the importing file. At most four hops deep. Imports inside code spans and fenced code blocks are ignored, so backticks keep a mention literal. An import that resolves outside the working directory needs a one-time approval; if declined, it stays disabled.
- **Path-scoped rules:** rule files in the project's rules directory with `paths` frontmatter load when the agent reads or edits a matching file; rule files without `paths` load at launch.
- **Workspaces of sibling repositories:** loading walks parent directories without stopping at a Git root, and a sibling repository launched from the workspace is just a subdirectory. So a sibling's `CLAUDE.md` loads as soon as the agent reads, writes, or edits any file in that repository, and a sibling's `AGENTS.md` loads when the agent reads a file there and that repository has no `CLAUDE.md`. That is the runtime's own on-demand loading; the workspace file should not add to it with imports. The `claudeMdExcludes` setting (glob patterns matched against absolute paths, in any settings layer) can stop it. Recommend it only if the user wants sibling guides to load solely through the workspace map, and scope it so the guides still load when a session starts inside the repository.
- **Plain-path pointers** ("read `docs/billing.md` before changing billing") load nothing until the agent follows them. This is the deferral mechanism.
- **Enforcement:** instruction files are context, not enforced configuration. A hard boundary that must hold needs a hook or permission rule, not more emphatic prose.
- The documentation suggests keeping each file under 200 lines because longer files cost context and reduce adherence. Treat that as the runtime vendor's heuristic, not a limit this skill enforces.

## Codex

Source: OpenAI's Codex AGENTS.md guide (reached from `developers.openai.com/codex/guides/agents-md`; verified from a summary of the page, not its full text).

- **Files loaded at start:** the first non-empty global file in the Codex home directory, then one file per directory from the project root (usually the Git root) down to the working directory, concatenated root-first so closer files come later and override earlier guidance.
- **Per-directory precedence:** `AGENTS.override.md`, then `AGENTS.md`, then any names configured in `project_doc_fallback_filenames`. `CLAUDE.md` is not read unless configured as a fallback name.
- **Size limit:** loading stops once the combined size reaches `project_doc_max_bytes`, 32 KiB by default. Content past the limit is not seen.
- **Imports:** none. `@AGENTS.md` in a file is plain text to Codex.
- **Workspaces:** launched in a workspace that is not itself a Git repository, Codex checks only the working directory, so sibling repositories' guides are reached only through the workspace file's pointers.
- **Below the working directory:** loading a nested `AGENTS.md` when the agent later edits files there is not documented; treat it as unverified. A conditional pointer from the root ("when working in `packages/api`, read `packages/api/AGENTS.md`") is the reliable route.

## The AGENTS.md convention

Source: `agents.md`.

- Nested `AGENTS.md` files per subproject are the recommended monorepo layout; the file closest to the edited file takes precedence, and the user's explicit prompt overrides everything.
- `AGENTS.md` is plain Markdown with no required fields or import syntax.

## Consequences for placement

- **Shared guidance in `AGENTS.md`, `CLAUDE.md` as `@AGENTS.md` plus Claude-only lines** gives both runtimes the same body with one copy. Confirm the `CLAUDE.md` really imports it; a `CLAUDE.md` that restates or omits `AGENTS.md` content is a finding.
- **Splitting to save context** works through plain-path pointers or runtime-specific deferred loading (nested files in Claude Code, path-scoped rules). An `@` import of a split-out file saves nothing in Claude Code and is invisible to Codex.
- **Package guidance in a monorepo** reaches both runtimes reliably through a nested `AGENTS.md` plus a one-line conditional pointer at the root, until nested loading below the working directory is verified for the runtime in use.
- **Workspace maps** use plain-path pointers to each repository's guide. That is the only form that both runtimes honor without loading every guide at launch.
- **Large instruction sets** can be truncated by Codex's byte limit; `scripts/inventory.py` reports each file's expanded size so you can check the combined size of a root-to-package chain.
