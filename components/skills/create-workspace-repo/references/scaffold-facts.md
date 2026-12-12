# Scaffold facts and commands

`scripts/scaffold_workspace.py` renders the workspace files from `assets/templates/` and a facts JSON file that you write from discovery. Every name, remote, owner, environment, link, and diagram element in the output comes from these facts; nothing is filled in from examples.

## Unknown versus absent

- **Leave a key out** when you could not find the fact. The output marks the gap with `TODO(workspace-repo): ...`, and every report lists each TODO with its file and line.
- **Set it to `null`** when the fact is known to be absent: no tracker (`"tracker": null`), no IaC (`"infrastructure": null`), no owner (`"owner": null`). The output then omits the section or says so plainly.
- **Write only the keys below.** An unlisted key is rejected (exit 2) so a typo or a stray machine path never reaches the committed record. A value that still holds `TODO(workspace-repo): ...` (the `inventory` skeleton marks gaps that way) is rejected too: replace it with the fact, or remove the key when the fact is unknown.

Resolve a TODO by adding the fact and rerunning `apply`. A generated file you edit by hand becomes customized: it is kept, and a later change to its generated content is reported as a conflict instead of being applied.

## Facts format

```json
{
  "schema": 1,
  "project": {"name": "Orchard Freight", "summary": "Books and tracks refrigerated fruit shipments."},
  "workspace": {"id": "orchard-workspace", "clone_url": "git@github.com:orchard-freight/orchard-workspace.git"},
  "repos": [
    {
      "id": "orchard-api",
      "purpose": "Booking and shipment HTTP API",
      "instructions": ["AGENTS.md", "CLAUDE.md"],
      "clone_url": "git@github.com:orchard-freight/orchard-api.git",
      "path": "../orchard-api",
      "owner": "Cold Chain team",
      "area": "Backend",
      "default_branch": "main",
      "docs": {"architecture": "docs/architecture/c3/"}
    }
  ],
  "infrastructure": {
    "repo": "orchard-infra",
    "environments": [{"name": "Production", "doc": "docs/architecture/deployment/production.md"}],
    "inventory": "docs/inventory/INDEX.md"
  },
  "tracker": {
    "name": "GitHub Issues",
    "workspace_issues": "https://github.com/orchard-freight/orchard-workspace/issues",
    "relationships": "sub-issues",
    "labels": ["cross-repo"]
  },
  "systems": [
    {
      "id": "booking",
      "name": "Orchard Freight",
      "description": "Lets growers book refrigerated shipments.",
      "actors": [{"name": "Grower", "description": "Books shipments"}],
      "external_systems": [{"name": "ReeferTrack", "description": "Truck telematics"}],
      "containers": [{"name": "Booking API", "repo": "orchard-api", "technology": "Go", "description": "Books shipments"}],
      "relationships": [{"from": "Grower", "to": "Booking API", "description": "Books a shipment"}]
    }
  ],
  "journeys": [
    {
      "id": "book-a-reefer",
      "title": "Book a refrigerated shipment",
      "summary": "A grower books a truck and sees it confirmed.",
      "trigger": "A grower submits the booking form",
      "outcome": "The booking shows as confirmed",
      "features": [
        {"repo": "orchard-web", "doc": "docs/features/booking-form.md", "name": "Booking form"},
        {"repo": "orchard-api", "doc": "docs/features/bookings.md", "name": "Bookings API"}
      ],
      "steps": ["The portal validates the form", "The API reserves a truck"],
      "evidence": ["[PR 214](https://github.com/orchard-freight/orchard-api/pull/214)"]
    }
  ],
  "glossary": [{"term": "Reefer", "definition": "A refrigerated truck booked for one shipment."}],
  "layout": {"adr": "docs/decisions"},
  "docs_check": "make docs-links",
  "claude_import": true
}
```

| Key | Required | Notes |
|---|---|---|
| `project.name` | yes | |
| `project.summary` | no | TODO when absent |
| `workspace.id` | no | defaults to the project name as a slug plus `-workspace` |
| `workspace.clone_url` | no | shown in the README setup steps; a remote URL, never a local path |
| `forge` | no | `github`, `gitlab`, or `bitbucket` for every repo; otherwise inferred per repo from its host |
| `repos[].id`, `purpose`, `instructions` | yes | `instructions` lists the files that exist in the repo, read from the filesystem (may be `[]`) |
| `repos[].path` | no | workspace-relative fallback; default `../ID`. A path inside the workspace is added to `.gitignore` |
| `repos[].clone_url` | no | written to the manifest; also the source of published doc links. A remote URL or a workspace-relative path: an absolute, `~`, or `file://` location is rejected, so leave it out and record that checkout with the packaged resolver (`override ID PATH`) instead |
| `repos[].owner` | no | TODO when absent, "unassigned" when `null` |
| `repos[].area` | no | groups the repo map by area |
| `repos[].default_branch` | no | used in doc links; `HEAD` when absent |
| `repos[].web_url`, `docs_base_url`, `forge` | no | override link derivation; `docs_base_url` is the prefix a repo-relative path is appended to, for forges other than GitHub, GitLab, and Bitbucket |
| `repos[].root_commit` | no | written to the manifest for identity checks |
| `repos[].docs` | no | existing docs to link: `architecture`, `features`, `adr`, `glossary` (repo-relative paths). Only listed docs are linked |
| `infrastructure` | no | `repo` (an id), `environments` (`name`, optional `doc`: TODO when absent), `inventory` (default `docs/inventory/INDEX.md`) |
| `tracker` | no | `name` required; `workspace_issues` (URL or text), `relationships`, `labels` optional |
| `systems` | no | one entry: `c1-context.md` / `c2-containers.md`; several: `c1-ID-context.md` / `c2-ID-containers.md`. Relationship endpoints name the system, an actor, an external system, or a container; containers collapse into the system in the C1 diagram |
| `journeys` | no | `title` required; `features[].repo` must be a repo id; summary, steps, and evidence are TODO when absent |
| `glossary` | no | project-wide terms only |
| `layout` | no | `glossary`, `adr`, `conventions`, `architecture`, `journeys` paths inside the workspace |
| `docs_check` | no | the project's link-check command, cited in the ownership doc |
| `claude_import` | no | generate `CLAUDE.md` containing `@AGENTS.md`. Set it from discovery: `true` when the user works with Claude or a repo already has a `CLAUDE.md`, `false` otherwise. Default `true` |

Invalid facts (an unknown repo reference, an absolute path, a layout escaping the workspace, a missing required key) exit 2 before anything is written.

## Commands

Workspace metadata lives in `.workspace/`: `repos.json` and `scaffold.json` are shared, while `local.json` is ignored. All checkout paths still resolve from the workspace repo root. Keep future workspace tooling under `.workspace/`; the current tools stay in this skill package.

Locate this installed skill through the agent's available skills. Set `SKILL_DIR` locally to its directory and `WORKSPACE` to the workspace's absolute root. Run from anywhere; other relative arguments are relative to the current directory. Keep these machine-specific values out of committed files.

```bash
python3 "$SKILL_DIR/scripts/scaffold_workspace.py" create    --workspace "$WORKSPACE" --facts FACTS.json [--json]
python3 "$SKILL_DIR/scripts/scaffold_workspace.py" plan      --workspace "$WORKSPACE" [--facts FACTS.json] [--json] [--diff]
python3 "$SKILL_DIR/scripts/scaffold_workspace.py" apply     --workspace "$WORKSPACE" [--facts FACTS.json] [--json]
python3 "$SKILL_DIR/scripts/scaffold_workspace.py" inventory --workspace "$WORKSPACE" [--json]
```

- `create` scaffolds a new workspace (creating the directory when it writes the first file). It refuses with exit 3, writing nothing, when the target already has the workspace's files or a scaffold record. A starter repo is still new: an existing `.gitignore` is merged, and an existing `README.md` (or `LICENSE`, never generated) is kept as user-owned.
- `plan` is a dry run of `apply`: the per-file actions, conflicts, advisories, and TODOs.
- `apply` writes every create, update, and merge, records the result, and leaves conflicts untouched. A `merge` of `.workspace/repos.json` rewrites the whole file as canonical two-space JSON: entries keep their content, not their formatting.
- Generated `INDEX.md` navigation files (ADRs, conventions, architecture, Journeys) list the hand-written docs in their folder, so a doc added since the last run updates an index nobody touched.
- The resolver runs from the skill package with `--workspace`; it is never generated in the workspace. A recorded legacy `scripts/setup-workspace.py` is `orphaned`, kept byte-identical until removed or adopted. An unrecorded copy stays user-owned. The report flags both for review; removed copies are never recreated, including with `--include-deleted`.
- `plan` and `apply` reuse the recorded facts when `--facts` is omitted. A new `--facts` replaces the recorded ones on apply.
- `migrate --workspace WORKSPACE [--json]` plans moving legacy root-level metadata into `.workspace/`; add `--apply` to perform reviewed moves. It preserves manifest/local content and file modes, remaps recorded file paths, and adds the new local ignore rule before moving local data. Duplicate targets or malformed/symlinked sources block all moves; no destination is overwritten. A later machine can migrate just its legacy local file after pulling shared changes. See the contract for partial filesystem-error handling.
- `inventory` classifies an existing workspace without facts: each contract file as `generated`, `customized`, `user-owned`, `adopted`, `deleted`, or `missing`; the detected layout; manifest repos; whether `.gitignore` ignores the local file; and a facts skeleton built from the record, or from the manifest (its repos and `workspace` id) plus the detected layout. A manifest-built skeleton marks the project name and summary with TODO values: replace or remove them before `plan`.

Conflict and restore flags for `plan` and `apply` (repeatable, paths relative to the workspace):

| Flag | Effect |
|---|---|
| `--overwrite PATH` | replace the file with the generated version |
| `--resolve PATH` | keep the file (after a hand merge); the new generated version becomes the base |
| `--adopt PATH` | keep the file and stop managing it (also settles an `orphaned` file) |
| `--include-deleted` | recreate generated files that were deleted |
| `--diff` | include unified diffs for updates, merges, and conflicts |

A path given to `--overwrite`, `--resolve`, or `--adopt` that the scaffold neither generates nor recorded is a usage error (exit 2), so a typo never passes silently.

The layout of an existing workspace resolves per slot as: `layout` in the facts, then the recorded layout, then an existing default path, then a detected equivalent (`docs/decisions/`, `docs/design/`, `docs/glossary.md`, ...), then the default.

| Exit | Meaning |
|---|---|
| 0 | done, or nothing blocking |
| 1 | conflicts remain; nothing was overwritten for them (apply still wrote every other change) |
| 2 | usage error, invalid facts, unreadable or invalid record, or a write that failed (the `failed` action names it; the record covers what was written, so a rerun retries it) |
| 3 | `create` refused: existing workspace content |

`--json` prints the report as an object with `actions` (`path`, `kind`, `action`, `reason`, optional `diff`), `conflicts`, `advisories`, `todos` (`path`, `line`, `text`), `layout`, and `summary`. Advisories flag legacy resolver copies and user-owned entry points that lack self-contained checkout instructions or a repo, a user-owned glossary missing a term from the facts, manifest entries that differ from the facts, Journeys that link fewer than two Features, and linked repo docs (`repos[].docs`, environment docs, the inventory, Journey Feature docs) missing from the repo's checkout. A path the scaffold would write through a file where a folder belongs, or through a symlink leading out of the workspace, is a `conflict`. A path that is itself a symlink is `preserve`d and never written through, so a `CLAUDE.md` linked to `AGENTS.md` needs no `--adopt`; `--overwrite PATH` replaces the link, not its target. A `CLAUDE.md` that resolves to `AGENTS.md` counts as importing it.

`migrate-indexes --workspace WORKSPACE [--json]` previews ownership-safe internal `README.md` to `INDEX.md` moves; add `--apply` to execute. Customized/unrecorded indexes and existing destinations are conflicts, not overwrite targets. Existing legacy names remain selected until migrated, so a refresh creates no duplicate navigation. Rerun normal plan/apply to update generated links after the moves.
