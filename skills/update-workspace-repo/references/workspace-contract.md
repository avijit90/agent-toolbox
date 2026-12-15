# Workspace repo contract

The layout and ownership rules for a workspace repo, and the formats its checkout resolver reads. This is the one home for these rules in the package; the generated `docs/conventions/workspace-ownership.md` applies them to one project.

## Terms

- **Workspace repo**: the starting checkout for cross-repo work. It connects independent Git repos and holds project-level decisions, conventions, architecture, and Journeys. It contains no copy of another repo's code or docs.
- **Participating repo**: an independent Git checkout the workspace maps. It keeps its own instructions, glossary, decisions, Features, and implementation views, and stays usable from a standalone clone.
- **IaC owner**: the repo that owns the infrastructure-as-code. It holds the deployment diagrams and the stack inventory. A dedicated infra repo takes this role when one already owns that work; otherwise an implementation repo does.
- **Feature**: a repo-owned behavior exposed through a supported interface, with its entry points and how to verify it.
- **Journey**: two or more Features connected from a trigger to an observable outcome, with steps, handoffs, links, and evidence.

## Layout

Use this layout for a new workspace. For an existing workspace, reuse equivalent paths where practical (for example `docs/decisions/` for ADRs or `docs/design/` for architecture). The tree describes documentation homes; populate them with grounded content as needed.

```text
PROJECT-ROOT/                             # Default local layout: checkouts are siblings
├── WORKSPACE-REPO/
│   ├── README.md                         # Onboarding and setup
│   ├── AGENTS.md                         # Agent entry point and repo map
│   ├── CLAUDE.md                         # Imports AGENTS.md when Claude is supported
│   ├── GLOSSARY.md                       # Project-wide terminology
│   ├── .gitignore                        # Ignores .workspace/local.json and nested checkouts
│   ├── .workspace/                       # Configuration, internal metadata, future workspace tooling
│   │   ├── repos.json                    # Committed checkout defaults
│   │   ├── local.json                    # Ignored machine-local overrides, when needed
│   │   └── scaffold.json                 # Record of generated files (see below)
│   └── docs/
│       ├── adr/                          # Project-level decisions
│       ├── conventions/                  # Project-wide working rules
│       │   └── workspace-ownership.md    # These rules applied to the project
│       ├── architecture/
│       │   ├── INDEX.md                  # Architecture index and deployment links
│       │   ├── c1-context.md             # Project system context
│       │   └── c2-containers.md          # Containers inside that system
│       └── journeys/
│           ├── INDEX.md
│           └── JOURNEY.md
│
├── IMPLEMENTATION-REPO/                  # One per participating repo
│   ├── EXISTING-INSTRUCTION-FILE         # AGENTS.md, CLAUDE.md, or whatever the repo uses
│   ├── GLOSSARY.md
│   └── docs/
│       ├── agents/                       # Local operating and tracker guidance
│       ├── adr/
│       ├── conventions/
│       ├── features/
│       │   └── FEATURE.md
│       └── architecture/
│           ├── c3/
│           └── c4/
│
└── IAC-OWNER-REPO/                       # Can also be an implementation repo
    ├── EXISTING-INSTRUCTION-FILE
    ├── GLOSSARY.md
    └── docs/
        ├── agents/
        ├── adr/
        ├── conventions/
        ├── features/
        ├── architecture/
        │   ├── c3/
        │   ├── c4/
        │   └── deployment/
        │       └── ENVIRONMENT.md
        └── inventory/
            └── INDEX.md                  # Stack or layer index and IaC links
```

## Where each doc belongs

| Doc | Home |
|---|---|
| Project-wide terms | workspace `GLOSSARY.md` |
| Terms used by one repo | that repo's `GLOSSARY.md` |
| Decisions that bind several repos | workspace `docs/adr/` |
| Decisions inside one repo | that repo's `docs/adr/` |
| Working rules for every repo | workspace `docs/conventions/` |
| A repo's operating and tracker guidance | that repo's `docs/agents/` |
| Feature | the owning repo's `docs/features/` |
| Journey | workspace `docs/journeys/` |
| System context (C1) and containers (C2) | workspace `docs/architecture/` |
| Components (C3) and selected code views (C4) | that repo's `docs/architecture/c3/` and `c4/` |
| Deployment diagram per environment | the IaC owner's `docs/architecture/deployment/` |
| Stack or layer inventory with IaC links | the IaC owner's `docs/inventory/INDEX.md` |

- Link an existing design or deployment doc in place when it already has a clear owner; do not copy it into the workspace.
- Distinguish a reusable reference from duplicated guidance. Keep repo-specific decisions in the repo, and keep enough local guidance for a standalone clone.
- When shared definitions disagree between repos, record the conflict for the owners to resolve rather than choosing one.
- Start each Feature or Journey as one Markdown file; give an entry a folder when it gains diagrams or other supporting material. Where the `create-feature-maps` and `create-journey-maps` skills are available, they write these maps; the workspace provides the homes and links.

## Architecture views

- Keep one canonical C1/C2 pair directly under the workspace architecture folder for the chosen system boundary: a project-wide pair when the project is treated as one software system. For several distinct system boundaries, use one clearly named pair per boundary in the same folder (`c1-ID-context.md`, `c2-ID-containers.md`).
- Repo-local C3 and selective C4 views describe implementation. They link to the shared diagrams rather than redrawing them, and keep focused diagrams where they explain a flow.
- Use dynamic or sequence diagrams for order and handoffs.

## Links

- Inside one repo: relative links.
- To another repo's published docs: forge default-branch URLs (the scaffold uses `HEAD` when the default branch is not recorded, which GitHub, GitLab, and Bitbucket resolve to it).
- For evidence tied to a revision: PR or commit-permalink URLs.
- Agents read another repo's local branch files through the resolver (`setup-workspace.py path ID`), not through published URLs.
- In the workspace home, point to each repo's real instruction files as paths in its resolved checkout; a published link may follow as a secondary reference. When child changes are in scope, add a short workspace backlink to each child's active instructions.
- Group repo navigation by area when the map gets large.
- Update links and maps in the same change that moves or renames what they point to, and use the project's document checks for link validation.

## Tracker

- When the project has a tracker, a coordinated outcome that spans repo owners gets a workspace issue, and the owners' issues or PRs link to it through the tracker's relationships (sub-issues, issue links, epics).
- Individual repos keep their local issue workflows.
- Follow the project's existing label vocabulary.

## Checkout resolution

Participating repos are ordinary independent Git checkouts: never submodules, never gitlinks, never subtrees. Siblings of the workspace are the default; existing checkouts and worktrees stay wherever the contributor keeps them.

### `.workspace/repos.json` (committed)

```json
{
  "schema": 1,
  "workspace": "orchard-workspace",
  "repos": [
    {
      "id": "orchard-api",
      "purpose": "Booking and shipment HTTP API",
      "clone_url": "git@github.com:orchard-freight/orchard-api.git",
      "path": "../orchard-api",
      "instructions": ["AGENTS.md", "CLAUDE.md"]
    },
    {
      "id": "orchard-tools",
      "purpose": "Local release tooling without a shared remote",
      "path": "../orchard-tools",
      "instructions": [],
      "root_commit": "3f2a9c1d4e5b"
    }
  ]
}
```

| Field | Required | Meaning |
|---|---|---|
| `schema` | yes | `1` |
| `workspace` | no | the workspace's own id |
| `repos[].id` | yes | stable id: letters, digits, `.`, `_`, `-`; unique |
| `repos[].purpose` | yes | one line |
| `repos[].clone_url` | when available | a remote URL in any form Git accepts, or a workspace-relative path; the identity a checkout's remotes must match. An absolute, `~`, or `file://` location works on one machine only: the resolver warns, and that checkout belongs in `.workspace/local.json` |
| `repos[].path` | yes | fallback checkout path, relative to the workspace root; never absolute or `~` |
| `repos[].instructions` | yes | the repo's actual instruction files, relative to its root (may be empty) |
| `repos[].root_commit` | no | hex prefix of a root commit; extra identity for a repo without a remote |

Other keys are allowed and ignored by the resolver.

### `.workspace/local.json` (ignored)

```json
{
  "schema": 1,
  "repos": {
    "orchard-api": {"path": "/home/dev/src/orchard api (hotfix worktree)"}
  }
}
```

Paths are absolute or relative to the workspace root; `~` expands. `override ID PATH` resolves a relative PATH from the current directory and records the absolute path, which is fine because the file is machine-local. Hand-written relative entries keep resolving from the workspace root. The resolver writes through a symlinked local file and keeps its file mode. The default layout needs no local file. The committed `.gitignore` lists `.workspace/local.json`.

### Metadata location and legacy migration

Keep workspace configuration, internal metadata, and future workspace tooling in `.workspace/`. Keep README, agent instructions, and project knowledge docs in their existing homes. Commit `.workspace/repos.json` and `.workspace/scaffold.json`; ignore only `.workspace/local.json`, not the whole directory. Checkout paths remain relative to the workspace repo root, one level above `.workspace/`.

Older workspaces used root-level `workspace.repos.json`, `workspace.local.json`, and `.workspace-scaffold.json`. Normal scaffold and resolver commands report these and stop instead of silently dropping a local override or creating competing metadata. Plan their migration with the packaged scaffold's `migrate --workspace WORKSPACE --json`, then use `--apply` for the reviewed moves. The command preserves manifest and local-file bytes and modes, updates file paths in the scaffold record, adds the new local ignore rule before moving personal data, and never overwrites a destination. Conflicting destinations, malformed JSON, and symlinked legacy files require reconciliation first. Filesystem errors can leave completed moves in place; the report says so, and a rerun handles remaining moves.

After migrating shared files and committing them, each other machine may still have its ignored root-level local file. Run the same migration there to move that file alone; its relative paths keep the same meaning. Existing custom docs are preserved and reviewed through the usual update process. Symlinked local files must be deliberately re-established at the new path with the intended target. A migrated local file stays untracked; never stage personal paths as part of the shared move.

### Workspace lifecycle

A maintainer runs `create-workspace-repo` once and commits the portable defaults, agent instructions, project docs, `.gitignore`, and scaffold record. Shared paths are workspace-relative; machine-specific checkout and tool paths never enter shared facts or generated docs.

Contributors use the committed workspace directly. A default layout needs no local file. When a contributor keeps a checkout or worktree elsewhere, they record only that exception in `.workspace/local.json`, which stays untracked and gitignored. An agent reads that local file only for the workspace checkout on its current machine. It never copies those paths into the manifest, shared docs, or scaffold facts.

Maintainers periodically run `update-workspace-repo` as repos and shared documentation grow, then review and commit shared changes. Updates preserve `.workspace/local.json` and participating checkouts. A machine's missing or relocated checkout is a local resolution issue, not evidence that the shared default path or repo membership should change.

### Optional packaged resolver

Generated `AGENTS.md` fully explains how to read the map, apply local overrides before defaults, validate Git roots and repo identity, and report missing or stale paths. It also documents the local-file format and how to personalize a machine without changing committed defaults. Ordinary use requires Git, not an installed skill or Python.

The resolver in `create-workspace-repo` or `update-workspace-repo` optionally automates the same rules and local-file edits. During setup or maintenance, locate the installed skill, set `SKILL_DIR` locally to its directory and `WORKSPACE` to the target workspace's absolute root, then run `python3 "$SKILL_DIR/scripts/setup-workspace.py" --workspace "$WORKSPACE" --json`. Keep scripts and wrappers in the skill package and installation paths out of committed files. Direct edits to the ignored local file are also supported when they preserve its schema and other entries and validate the selected checkout first.

### Resolution and identity

1. An override in `.workspace/local.json`, when recorded for the repo.
2. Otherwise the manifest's `path`, resolved from the workspace root.

The chosen path must be the root of a Git work tree; a linked `git worktree` counts. When `clone_url` is recorded, one of the checkout's remotes must match it after normalization: SSH, scp-style, HTTPS, and `git://` forms of one repo are equal. The user, `.git` suffix, trailing slash, query, fragment, and host case are ignored; path case is ignored only on GitHub, GitLab, Bitbucket, and Azure DevOps, which treat paths case-insensitively; a port is ignored across transports, but within one transport a non-default port must match; Azure DevOps SSH and HTTPS paths are mapped to each other. Each remote is compared in its configured form and with `insteadOf` rewrites applied. Local paths compare by real path. Remotes are tried as `origin`, `upstream`, then the rest, so a fork whose `upstream` matches is accepted and reported as a fork. A repo without `clone_url` is validated by its Git root at the explicitly recorded path, and by `root_commit` when recorded. In a shallow clone whose history stops before the root commit, `root_commit` cannot be checked: the repo resolves with a warning instead of a mismatch.

### Statuses and exit codes

| Status | Meaning | Exit |
|---|---|---|
| `resolved` | valid checkout at the chosen path | 0 |
| `missing` | no override, and nothing at the fallback path | 1 |
| `stale-override` | the override path is gone or not a checkout root; the default is **not** used silently | 3 |
| `identity-mismatch` | a checkout root whose remotes (or root commit) do not match | 3 |
| `not-a-checkout` | the fallback path exists but is not a checkout root | 3 |

The run's exit code is the worst status: 3 over 1 over 0. Exit 2 means a usage error or an invalid manifest or local file. Missing instruction files, a machine-specific `clone_url`, and an unchecked `root_commit` are warnings. `--json` prints the same report as a JSON object with `exit_code`, `summary`, per-repo entries (`status`, `source`, `path`, `branch`, `worktree`, `identity`, `instructions`, `detail`, `fix`), and `warnings`. Output is stable across reruns.

### Commands

| Command | Effect |
|---|---|
| `setup-workspace.py [status] [--repo ID]` | report; reads only |
| `setup-workspace.py path ID` | print one resolved path |
| `setup-workspace.py override ID PATH` | validate PATH, then record it as an absolute path, preserving every other override and key; refused (exit 3, nothing written) unless PATH resolves |
| `setup-workspace.py unset-override ID` | remove one override |
| `setup-workspace.py clone ID...` / `clone --missing` | clone missing repos into their fallback paths; never replaces a stale or mismatched checkout |

The commands above name the packaged script, not a workspace-relative path. Invoke them through `python3 "$SKILL_DIR/scripts/setup-workspace.py" --workspace "$WORKSPACE"`. All take `--workspace DIR` and `--json`; pass the workspace explicitly when running from the skill package or another directory. Without it, the current directory is used (a legacy copy still recognizes its containing workspace). The resolver never switches branches, never edits the committed manifest, and clones only on request. Clone a missing repo only when the task needs it and it is within the requested scope.

## Generated files and ownership

The scaffold records what it generated in the committed `.workspace/scaffold.json`: template version, resolved layout, the facts used, and a SHA-256 per generated file (line endings normalized). A later run compares three versions of each file (recorded, current, newly generated):

| Current vs record | New output vs record | Result |
|---|---|---|
| file missing, never generated | n/a | `create` |
| equal (untouched) | differs | `update`: refreshed |
| differs (customized) | equal | `customized`: kept, nothing to deliver |
| differs (customized) | differs | `conflict`: kept and reported, never overwritten |
| file exists, never generated | n/a | `preserve`: user-owned |
| generated, since deleted | n/a | `deleted`: not recreated unless asked |
| generated, no longer produced by the facts | n/a | `orphaned`: kept and reported; dropped from the record once removed |
| the path is a symlink (for example `CLAUDE.md` → `AGENTS.md`) | n/a | `preserve`: kept and never written through; `--overwrite PATH` replaces the link itself with a regular file and leaves its target untouched |

`.gitignore` and `.workspace/repos.json` are merged instead: missing lines or missing repo entries are appended and existing ones are kept. A conflict is settled explicitly: overwrite it with the generated version, mark it resolved after a hand merge (the new output becomes the base), or adopt the file as user-owned so it is no longer managed. The resolver is not generated. A legacy `scripts/setup-workspace.py` recorded by an older scaffold becomes `orphaned` and stays byte-identical; an unrecorded copy stays user-owned. Both are reported for review and removal after entry points and customizations are reconciled. Removed copies are dropped from the record and never recreated, even with `--include-deleted`. `.workspace/local.json` and the participating checkouts are never written by the scaffold.

## Navigation index naming

New folder navigation uses `INDEX.md`; the repo-root `README.md` remains onboarding. Definitions stay in `GLOSSARY.md`; `GLOSSARY-MAP.md` is reserved for linking multiple domain glossaries. Entries use descriptive slugs in their Feature or Journey collection, without requiring redundant prefixes.

An existing `README.md` navigation file remains canonical until explicitly migrated; the scaffold does not create a competing `INDEX.md`. `migrate-indexes --workspace WORKSPACE --json` previews renaming recorded, untouched ADR, convention, architecture, and Journey indexes. Add `--apply` for approved moves. A customized or unrecorded source or an occupied destination blocks the migration without writing. Existing facts and local overrides stay unchanged. Rerun `plan`/`apply` afterward to refresh generated entry-point links; reconcile customized links through the usual conflict process. Historical ADR bodies are never rewritten.

Local setup/update coordinator evidence belongs in ignored `.workspace/runs/`; discovery evidence uses external scratch so target worktrees remain unchanged. Shared metadata remains tracked.
