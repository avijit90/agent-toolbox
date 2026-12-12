---
name: update-workspace-repo
description: Update an existing multi-repo workspace repo (not a package-manager workspace or monorepo) without overwriting edits, local overrides, or checkouts. Use when asked to update, reconcile, or refresh a workspace, hub, or meta repo, add or remove one of its repos, or bring a hand-written one under the scaffold. To create a new workspace, use create-workspace-repo.
---

# Update workspace repo

Use `INDEX.md` for new internal navigation indexes; keep the repo-root `README.md` for onboarding. `GLOSSARY.md` contains definitions; use `GLOSSARY-MAP.md` only to link distinct domain glossaries. Feature and Journey entries keep descriptive slugs in their collections. Preserve established custom index names and offer an explicit migration instead of creating a duplicate canonical index.

Reconcile an existing workspace repo with the contract while keeping everything its users own. [references/workspace-contract.md](references/workspace-contract.md) is the single source for layout, ownership, link, tracker, and checkout-resolution rules, including the per-file decisions the scaffold makes on a rerun. Read it before step 2. [references/scaffold-facts.md](references/scaffold-facts.md) has the facts format, every command and flag, and the exit codes.

In the commands below, `SKILL_DIR` is this skill's directory and `WORKSPACE` is the workspace repo root. Locate this installed skill through the agent's available skills and set those paths locally. Run both scripts directly from the package with `--workspace`; keep scripts, wrappers, and machine-specific installation paths out of the workspace.

User-owned means: hand-written files, generated files someone edited, `.workspace/local.json`, the participating checkouts (their branches and working trees), and the workspace's Git history. The scaffold never writes the last three; you keep it that way. This skill refreshes the shared workspace as the project grows; ordinary agent work uses its self-contained instructions without loading this skill. A machine's local checkout layout never becomes a shared default or a membership change. Keep configuration, internal metadata, and future workspace tooling under `.workspace/`, while preserving checkout path semantics relative to the repo root.

## 1. Inventory

Work from the workspace the user named, or find it in scope: a repo with `.workspace/repos.json`, `.workspace/scaffold.json`, or instructions that map other repos. No workspace exists yet: switch to `create-workspace-repo`. Recognize legacy root-level `workspace.repos.json` and `.workspace-scaffold.json` as existing workspaces too. If any legacy root metadata remains, first run `python3 "$SKILL_DIR/scripts/scaffold_workspace.py" migrate --workspace "$WORKSPACE" --json`. Report the moves and conflicts; apply reviewed moves with `--apply` when the requested update includes the layout migration. This also handles a machine's old ignored local file after it pulls migrated shared files. Normal commands stop on legacy metadata so overrides are never silently ignored. See the contract for conflicts, symlinks, and partial filesystem errors.

```bash
git -C "$WORKSPACE" status --porcelain
python3 "$SKILL_DIR/scripts/scaffold_workspace.py" inventory --workspace "$WORKSPACE" --json
python3 "$SKILL_DIR/scripts/setup-workspace.py" --workspace "$WORKSPACE" --json
```

- **Uncommitted changes**: note them for the report. Keep them as they are; the plan treats them as the current content.
- **Scaffolded or not**: `scaffolded` says whether a record exists. Without one, every existing file is `user-owned` and stays so unless the user asks otherwise; the inventory's `layout` shows which nonstandard paths (`docs/decisions/`, `docs/design/`, ...) were detected.
- **Entry points**: read `AGENTS.md`, `README.md`, and any other hand-written instructions. Note what they already say about each repo and the setup command.
- **Repos**: the package resolver reads the manifest and the local file and changes nothing. Record each repo's status and `fix`. For every repo that resolves, compare the manifest's `instructions` with the instruction files on disk, and look for repos in scope that the manifest misses. With no manifest at all, collect each repo's id, purpose, remotes (`git -C REPO remote -v`), checkout path, and instruction files read from the filesystem.
- **Local file**: `git -C "$WORKSPACE" ls-files .workspace/local.json` printing the name means the machine-local file is committed; list it for step 3.
- **Claude support**: whether the user works with Claude or any repo has a `CLAUDE.md`. This sets `claude_import` in the facts.

**Done when:** every contract file has an inventory status, every layout slot has a path, every manifest repo has a resolver status, and every instruction-file or membership difference is listed.

If inventory reports legacy internal `README.md` navigation indexes, use the packaged scaffold's `migrate-indexes --workspace "$WORKSPACE" --json` to show a rename plan. Apply approved moves with `--apply`, then refresh links through the normal plan/apply cycle. Customized or user-owned indexes remain in place until explicitly reconciled; do not create parallel `INDEX.md` navigation.

## 2. Write the facts

Write a facts file outside the workspace, following [references/scaffold-facts.md](references/scaffold-facts.md).

- **Scaffolded workspace**: start from `facts_skeleton` (the recorded shared facts); preserve portable defaults regardless of local overrides, and change only shared facts that discovery or the user changed: a repo joining or leaving, renamed instruction files, new owners, environments, Journeys.
- **Hand-written workspace**: start from `facts_skeleton` (manifest repos and workspace id, plus detected layout). Replace each `TODO(workspace-repo):` value with the fact from the existing docs and the repos, or remove the key; `plan` refuses facts that still hold one. Keep `layout` pinned to the paths already in use so generated indexes land beside the existing docs. Leave a key out when the fact is unknown; set it to `null` when it is known to be absent.

The scaffold appends missing manifest entries and keeps existing ones; when an existing entry is wrong, that correction is a hand edit for step 3.

**Done when:** `python3 "$SKILL_DIR/scripts/scaffold_workspace.py" plan --workspace "$WORKSPACE" --facts FACTS.json --json` exits 0 or 1 (exit 2 means the facts are invalid: fix them).

## 3. Report the plan

```bash
python3 "$SKILL_DIR/scripts/scaffold_workspace.py" plan --workspace "$WORKSPACE" --facts FACTS.json --diff --json
```

`plan` writes nothing. Report, grouped by action: files to create, untouched generated files to refresh, merges, conflicts with their diffs, files kept as user-owned or customized, deleted and orphaned files, advisories, and TODOs. Call out these, because they surprise people:

- A `merge` of `.workspace/repos.json` reformats the file, and a new hand-written doc updates its generated folder index ([references/scaffold-facts.md](references/scaffold-facts.md), "Commands").
- A legacy workspace copy at `scripts/setup-workspace.py` is no longer generated or refreshed. A recorded copy is `orphaned`; an unrecorded copy stays user-owned. Both are kept and reported. Review customizations and make entry points self-contained before proposing removal; deleting a copy never causes it to be recreated.
- A first apply on a workspace without a record starts managing the files it creates; existing files stay user-owned.

Also propose, as separate items: hand edits to user-owned files the advisories point at (a missing repo or self-contained checkout instructions in a hand-written `AGENTS.md`, a wrong manifest entry, the entry of a repo that left), untracking a committed `.workspace/local.json` (`git rm --cached`, then the merged `.gitignore` covers it), and any child-repo changes.

Wait for the user's approval before a consequential change: settling a conflict, `--overwrite`, `--adopt`, `--include-deleted`, removing an orphaned file, the first apply without a record, rewriting a hand-formatted manifest, any hand edit to a user-owned file, override changes, clones, child-repo changes, and anything external (push, hosted repos, issues). Refreshing untouched generated files and creating missing ones in a scaffolded workspace needs no extra approval once the user asked for an update.

When Creator invokes this skill for full setup, carry the authorized setup plan into reconciliation. Apply the initial record, necessary generated files, and evidence-backed edits to assigned workspace and child docs when those writes are already in scope. Preserve the substance of hand-written material. If a conflict can be resolved by merging the verified changes with the author's edits, report the resolution and continue. Ask only when the resolution needs a decision the user has yet to make or an action outside the granted scope.

**Done when:** the user has seen the report, and each consequential item is approved, declined, or settled by their request.

## 4. Apply

```bash
python3 "$SKILL_DIR/scripts/scaffold_workspace.py" apply --workspace "$WORKSPACE" --facts FACTS.json --json
```

`apply` writes every create, update, and merge and leaves each conflict untouched (exit 1 while one remains). Settle each conflict the way the user chose, rerunning `apply` with the flag:

- `--resolve PATH` after merging the generated changes into the file by hand (the plan's diff shows them);
- `--overwrite PATH` to take the generated version and drop the local edits;
- `--adopt PATH` to keep the file as is and stop managing it.

An `orphaned` file (generated earlier, no longer produced by the facts) stays until the user decides: remove it by hand, or `--adopt` it.

For a legacy `scripts/setup-workspace.py`, review local customizations against the packaged resolver and report any behavior that would be lost. Propose moving reusable fixes into the skill package, making user-owned checkout instructions self-contained, and removing the old copy once those changes are settled. Preserve the copy until removal is in scope; do not replace it with another repo-local script or wrapper.

Make the approved hand edits to user-owned files as targeted edits that keep the rest of each file. Preserve `.workspace/local.json` throughout shared updates. When the user also requests local personalization, validate their selected checkout and edit only that override, preferably through the packaged resolver (`override ID PATH`, `unset-override ID`). A direct schema-preserving edit is also supported; keep the file gitignored and untracked, and keep personal values out of shared facts and docs.

**Done when:** `apply` exits 0, or every remaining conflict is on the open-questions list.

## 5. Check checkout resolution

```bash
python3 "$SKILL_DIR/scripts/setup-workspace.py" --workspace "$WORKSPACE" --json
git -C "$WORKSPACE" ls-files -s | grep '^160000'
git -C "$WORKSPACE" check-ignore .workspace/local.json
```

Run the packaged resolver against the target workspace. For each repo that does not resolve, report the status and its `fix`:

- `stale-override`: ask which checkout is intended, then `override ID PATH` or `unset-override ID`. The resolver does not fall back to the default path silently, and neither do you.
- `identity-mismatch` or `not-a-checkout`: report what is at the path; leave the checkout and the manifest identity as they are until the user says which is wrong.
- `missing`: clone (`clone ID`) only when the task needs that repo and it is within the requested scope.

The `grep` prints nothing (no gitlinks), and `check-ignore` prints the file name.

**Done when:** every repo resolves, or each remaining status has its fix in front of the user.

## 6. Child repos

Keep substantive changes to a participating repo in that repo: a workspace backlink in its active instructions, deployment docs and the stack inventory in the IaC owner, a renamed instruction file. When commit/PR work is authorized, use its own branch; otherwise preserve the caller's branch and index and return reviewable diffs. The workspace changes only its map and links to match. Check each touched child still works from a standalone clone: its instructions reference no workspace-only path, and its documented test command runs from its own root.

**Done when:** each approved child change is written and verified in its owning repo, each skipped one is reported, and staging or commits reflect only the caller's authorization. Unstaged reviewable changes satisfy a write-only request.

## 7. Rerun for a stable result

```bash
python3 "$SKILL_DIR/scripts/scaffold_workspace.py" plan --workspace "$WORKSPACE" --json
git -C "$WORKSPACE" status --porcelain
```

The plan reuses the recorded facts. It must list no `create`, `update`, `merge`, `overwrite`, `resolve`, or `adopt`: only `unchanged`, `preserve`, `customized`, the `deleted` and `orphaned` files already reported, and the conflicts the user left open. A rerun that proposes changes has a cause (usually a doc written after the apply, which an index now lists): apply again and recheck. A second `apply` leaves `git status` exactly as the first left it.

**Done when:** the rerun plan proposes no writes, and a second apply changes no bytes.

## 8. Verify and report

Walk one representative Journey from `AGENTS.md` to the owning Feature docs and the available architecture, deployment, and verification evidence, using the target's existing tests and contracts. Run the project's document checks for links, when it has them. Label each part observed, documented, or inferred.

Return:

- the full workspace and participating-repo documentation tree;
- what changed in each repo, file by file, with the action and why, and what was kept as user-owned;
- what was verified, each check marked observed or documented/inferred, with the resolver result per repo;
- open conflicts, TODOs, advisories, and questions.

Commit, push, create hosted repositories, or publish issues only when the user authorized it.

**Done when:** every item above is in the report, and every check has an observed result or a stated reason it could not run.

## Bundled files

- [references/workspace-contract.md](references/workspace-contract.md): layout, ownership, links, tracker, manifest and override formats, resolver statuses, generated-file ownership
- [references/scaffold-facts.md](references/scaffold-facts.md): facts format, scaffold commands, flags, and exit codes
- [references/standalone-prompt.md](references/standalone-prompt.md): the original behavior contract and file formats as a prompt to paste into a session without this package
- `scripts/scaffold_workspace.py`: renders and reconciles the workspace; `inventory`, `plan`, `apply`, `create`
- `scripts/setup-workspace.py`: the checkout resolver, run directly from this skill with `--workspace WORKSPACE`; never copied into the workspace (Python 3, standard library only)
- `assets/templates/`: the templates the scaffold renders

These files are identical to the ones bundled with `create-workspace-repo`, so either skill works alone.
