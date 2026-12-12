---
name: create-workspace-repo
description: Create a new multi-repo workspace repo, the starting checkout for cross-repo agent work that connects independent Git repos without submodules (not a package-manager workspace or monorepo). Discovers the repos, scaffolds the entry points, repo map, and project docs, using a packaged checkout resolver, then verifies resolution. Use when asked to set up a workspace, hub, or meta repo for several repos. To update an existing workspace, use update-workspace-repo.
---

# Create a workspace repo

Use `INDEX.md` for new internal navigation indexes; keep the repo-root `README.md` for onboarding. `GLOSSARY.md` contains definitions; use `GLOSSARY-MAP.md` only to link distinct domain glossaries. Feature and Journey entries keep descriptive slugs in their collections. Preserve established custom index names and offer an explicit migration instead of creating a duplicate canonical index.

A workspace repo is where cross-repo work starts. It maps independent Git checkouts and holds what spans them: project-wide terms, decisions, conventions, system context and container views, and Journeys. Each participating repo keeps its own instructions and implementation docs and stays usable alone. Create portable shared defaults once; contributors personalize only the ignored `.workspace/local.json`. Keep workspace configuration, internal metadata, and future workspace tooling under `.workspace/`; checkout paths still resolve from the workspace repo root. Generated instructions must work without an installed skill. Use `update-workspace-repo` for periodic shared updates as the project grows.

[references/workspace-contract.md](references/workspace-contract.md) is the single source for layout, ownership, link, tracker, and checkout-resolution rules. Read it before step 2. Paths under `scripts/`, `references/`, and `assets/` are relative to this skill's directory. Set `SKILL_DIR` locally to that installed directory and `WORKSPACE` to the target workspace's absolute root. Run the bundled scripts in place with `--workspace`; keep them in the skill package and keep installation paths out of committed files.

## 1. Discover

Use the current directory as the discovery scope unless the user names another. Skip generated dependency trees (`node_modules`, `vendor`, virtualenvs, build output).

- **Repos**: every Git repo in scope, with its remotes (`git -C REPO remote -v`), default branch, and the instruction files that actually exist (`AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`, `.cursor/rules/`, and the like). Read them; record filenames from the filesystem, not from convention.
- **Docs**: existing glossary, ADR, convention, Feature, Journey, architecture, deployment, and tracker docs, and who owns each.
- **Owners and infrastructure**: team owners (CODEOWNERS, READMEs), the repo that owns the IaC, and its environments.
- **Tracker**: where issues live, how cross-repo work is linked today, and the label vocabulary.
- **Claude support**: whether the user works with Claude or any repo already has a `CLAUDE.md`. This sets `claude_import`, which decides whether the workspace gets a `CLAUDE.md`.

A workspace already exists when a repo in scope has `.workspace/repos.json`, `.workspace/scaffold.json`, legacy root-level `workspace.repos.json` or `.workspace-scaffold.json`, or instructions that map the other repos. Then this is an update: switch to the `update-workspace-repo` skill.

Separate reusable references from duplicated guidance. Where shared definitions disagree between repos, record the conflict for the owners instead of choosing a side.

**Done when:** every participating repo has an id, purpose, remote (or a recorded absence), checkout path, and instruction filenames read from disk, and every fact you could not find is on an explicit unknowns list.

## 2. Agree the plan

Summarize before writing: repo membership, the workspace location (a sibling of the repos by default), the checkout layout, the files to generate, and any child-repo changes (backlinks, deployment docs). Use decisions the user already supplied. Ask only when membership, a consequential move, or authority for an external change (creating a hosted repo, publishing issues, pushing) is unclear.

**Done when:** the user has seen the summary, or their request already settled each point.

## 3. Write the facts

Write a facts JSON file outside the workspace, following [references/scaffold-facts.md](references/scaffold-facts.md). Every value comes from discovery or the user. Use sibling defaults (`../ID`) unless the project documents or the user chooses another shared relative layout. A checkout found elsewhere on this machine belongs in the ignored local override file; never derive shared paths from a personal checkout location or bake that location into the shared manifest, facts, or docs. Leave a key out when the fact is unknown, so the output carries a visible TODO; set it to `null` when the fact is known to be absent (no tracker, no IaC, no owner).

**Done when:** each repo's `instructions` list matches its checkout, and every unknown from step 1 is either filled or deliberately left out.

For Creator full setup, share one facts input with the designated workspace writer. Populate `glossary` with the shared definitions verified through the knowledge-base handoff, `systems` with the C1 and C2 boundaries and relationships that discovery supports, and `claude_import` for the required `CLAUDE.md` entry point. Use the scaffold for the workspace entry files and generated glossary and system diagrams. Keep the supporting citations in the run evidence.

## 4. Scaffold

```bash
git init "$WORKSPACE"
git -C "$WORKSPACE" symbolic-ref HEAD refs/heads/main
python3 "$SKILL_DIR/scripts/scaffold_workspace.py" create --workspace "$WORKSPACE" --facts FACTS.json
```

Exit 2 means invalid facts: fix them and rerun. Exit 3 means the target already has workspace content: use `update-workspace-repo`. A starter `README.md` or `LICENSE` is not workspace content: `create` keeps it and scaffolds the rest.

The report lists every TODO with its file and line. Resolve each by adding the fact and running `python3 "$SKILL_DIR/scripts/scaffold_workspace.py" apply --workspace "$WORKSPACE" --facts FACTS.json`; regenerating keeps the files refreshable. Write prose the facts do not model (ADR bodies, convention docs, detailed Journey narratives) as new files, or by editing a generated file once: an edited generated file becomes customized, and later refreshes report a conflict instead of overwriting it. Where the `create-feature-maps` and `create-journey-maps` skills are available, use them for Feature and Journey maps; the workspace provides their homes and links.

In Creator full setup, require substantive docs for the selected coverage, including shared ADRs, conventions, and Journeys. Use the allocated authoring skills for those entries and refresh scaffold navigation after they exist. Let the scaffold index Journey files authored by a mapping skill. For an existing generated Journey moving to that ownership, preserve the file through the documented adoption procedure and reconcile its recorded generation facts. Check a subsequent plan to verify that the reviewed content and user-owned material are preserved. Report any required coverage the evidence could not support.

**Done when:** `python3 "$SKILL_DIR/scripts/scaffold_workspace.py" plan --workspace "$WORKSPACE"` exits 0 with no TODOs, or each remaining TODO is on the list of open questions for the user.

## 5. Child repos

Only when child changes are in scope: add a short workspace backlink to each child's active instruction file, and put deployment diagrams and the stack inventory in the IaC owner. Keep each substantive child change in its own repository. When commit/PR work is authorized, use its own branch in that repo; otherwise preserve the caller's branch and index and return reviewable diffs. Child checkouts stay outside the workspace index: no submodules, no gitlinks, no copied code.

**Done when:** each in-scope child change is written and verified in its owning repo, each skipped one is reported, and staging or commits reflect only the caller's authorization. Unstaged reviewable changes satisfy a write-only request.

## 6. Verify

Run each check and record its result:

- From the workspace root, `python3 "$SKILL_DIR/scripts/setup-workspace.py" --workspace "$WORKSPACE" --json` reports every repo `resolved`, or `missing` and not needed for this task (list those in the report). For a checkout kept elsewhere or in a `git worktree`, record it with `python3 "$SKILL_DIR/scripts/setup-workspace.py" --workspace "$WORKSPACE" override ID PATH` and rerun.
- `git ls-files -s` in the workspace shows no `160000` entries, there is no `.gitmodules`, and `git check-ignore .workspace/local.json` succeeds.
- Walk one representative Journey from `AGENTS.md` to the owning Feature docs and the available architecture, deployment, and verification evidence. Use the target's existing tests and contracts. Label each part observed, documented, or inferred.
- Each child repo still works from a standalone clone: its instructions reference no workspace-only path, and its documented test command runs from its own root.
- Run the project's document checks for links, when it has them.

**Done when:** every check above has an observed result or a stated reason it could not run.

## 7. Report

Return the full workspace and participating-repo documentation tree, the artifact paths, what changed in each repo, what was verified (observed versus documented or inferred), and the open TODOs and questions. Create hosted repositories, publish issues, commit, or push only when the user authorized it.

## Bundled files

- [references/workspace-contract.md](references/workspace-contract.md): layout, ownership, links, tracker, manifest and override formats, resolver statuses, generated-file ownership
- [references/scaffold-facts.md](references/scaffold-facts.md): facts format, scaffold commands, flags, and exit codes
- [references/standalone-prompt.md](references/standalone-prompt.md): the original behavior contract and file formats as a prompt to paste into a session without this package
- `scripts/scaffold_workspace.py`: renders the workspace from facts; `create`, `plan`, `apply`, `inventory`
- `scripts/setup-workspace.py`: the checkout resolver, run directly from this skill with `--workspace "$WORKSPACE"`; never copied into the workspace (Python 3, standard library only)
- `assets/templates/`: the templates the scaffold renders
