# Where the facts hide

Collect evidence before writing. Each command and convention in AGENTS.md should trace to one of these sources.

## Commands

| Ecosystem | Read | Notes |
|---|---|---|
| Node | `package.json` `scripts`, `packageManager`, lockfile | The lockfile (`pnpm-lock.yaml`, `yarn.lock`, `bun.lockb`, `package-lock.json`) or `packageManager` decides the runner. Use that runner in every command. |
| Python | `pyproject.toml` (`[project.scripts]`, `[tool.*]`, dependency groups), `uv.lock`, `poetry.lock`, `tox.ini`, `noxfile.py` | `uv.lock` → `uv run …`; `poetry.lock` → `poetry run …`. |
| Go | `go.mod`, build tags in `*_test.go` | Integration tests are often behind `-tags=integration`. |
| Rust | `Cargo.toml` (workspace members, features), `rust-toolchain.toml` | |
| JVM | `mvnw`/`gradlew` wrappers, `pom.xml`, `build.gradle(.kts)` | Prefer the wrapper when present. |
| Ruby | `Gemfile`, `Rakefile`, `bin/` | |
| Any | `Makefile`, `justfile`, `Taskfile.yml`, `scripts/`, `bin/` | A task runner usually wraps the real commands; document the task runner's names. |
| Any | CI config: `.github/workflows/`, `.gitlab-ci.yml`, `.circleci/` | CI shows the commands that actually gate merges, and their order. |

**Single test** is the command agents need most and docs most often omit. Find the runner (pytest `-k` / path::test, `vitest run <file> -t <name>`, `go test -run`, `cargo test <name>`, `mvn -Dtest=`) and write the exact form.

## Conventions

- Linter and formatter config (`.eslintrc*`, `eslint.config.*`, `biome.json`, `ruff.toml`/`[tool.ruff]`, `.golangci.yml`, `rustfmt.toml`, `.editorconfig`, `.prettierrc*`).
- Other agents' rule files (`.cursorrules`, `.cursor/rules/`, `.github/copilot-instructions.md`, `.windsurfrules`, `.clinerules`, `GEMINI.md`): carry forward what is still true.
- Patterns visible in the code that a newcomer would break: one module owning all database access, a schema-validation layer, money as integers, generated code directories.
- Commit and PR conventions from `CONTRIBUTING.md`, PR templates, commitlint config, or the git log.

Write only conventions that differ from the language's defaults or that the tooling doesn't already enforce. "Run the formatter" adds nothing if a pre-commit hook does it; the command to run it might.

## Gotchas

- `.env.example`, `docker-compose.yml`, `devcontainer.json`: required env vars and services.
- Comments containing "deliberately", "on purpose", "do not", "must", "hack", "workaround".
- Test setup files and CI steps that do something before tests (migrate, seed, start a service).
- Existing docs and rule files: the gotchas people already wrote down.

## When evidence conflicts

The code and its configuration win over prose. If CLAUDE.md says `core.py` but the module is `transform.py`, write `transform.py` and report the correction. If two sources disagree and neither is code (README vs a rule file), ask the user or leave the fact out.

## Documented but unverifiable

An existing doc may state an instruction the repo can't confirm (a `docker compose` step with no compose file, a script that doesn't exist yet). Keep the underlying fact if it is plausible ("integration tests need Postgres"), drop the unverifiable command, and name the gap in the summary so the user can supply it. Don't silently delete it and don't keep a command that would fail.
