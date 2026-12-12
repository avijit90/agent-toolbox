# Standalone workspace repo prompt

Paste everything below the line into an agent session that does not have this package installed. It is the original pasteable behavior contract plus the file formats the packaged resolver reads. [workspace-contract.md](workspace-contract.md) is authoritative: it adds the identity-normalization details and the generated-file rules, and wins where the two differ. Without the bundled scaffold or resolver, the agent writes the docs and map and validates checkouts using Git commands; it does not create a resolver script or wrapper in the workspace. With the package available, use the skill instead.

---

# Create or update a workspace repo

Create or update a reusable workspace repo for the project I point you at. A workspace repo is the starting checkout for cross-repo agent work. It connects independent Git repos and holds project-level decisions, conventions, and architecture. Use the current directory as the initial discovery scope unless I specify another. Infer repo identity, paths, Git host, instruction files, and deployment environments from the target project.

## 1. Discover the project

- Identify the workspace repo or the intended location for a new one. Inventory the participating Git repos, their remotes, their local instruction files, and the existing glossary, ADR, convention, Feature, Journey, architecture, deployment, and tracker docs. Keep discovery inside the supplied scope and skip generated dependency trees.
- Identify the current owners and distinguish reusable references from genuinely duplicated guidance. Preserve repo-specific decisions and keep standalone clones usable. If shared definitions disagree, record the conflict for the relevant owners to resolve.
- Summarize the repo membership, checkout layout, and changes before applying them. Use decisions already supplied by the user. Ask only when membership, a consequential move, or authority to make an external change is unclear.

## 2. Set up checkout resolution

- Use ordinary independent Git checkouts. Siblings are the default, and existing checkouts or worktrees can stay wherever the contributor keeps them.
- Commit `.workspace/repos.json` with a stable ID, purpose, clone URL when available, workspace-relative fallback path, and actual instruction filenames for each repo. Keep machine-specific exceptions in `.workspace/local.json`, ignored by the workspace's committed `.gitignore`. Keep all workspace configuration and future tooling in `.workspace/`. Put relative paths in the manifest and resolve them from the workspace repo root, not the metadata directory. The default layout works without a local override file.
- Write self-contained checkout instructions in `AGENTS.md`: read the map and local overrides, use `git -C PATH rev-parse --show-toplevel` and `git -C PATH remote -v` for each needed checkout, and report uncertain identity before proceeding. Include the ignored local-file format and explain that ordinary use needs no skill or Python. The packaged resolver is optional automation; keep it in the installed skill with `--workspace` pointing at the target. Do not copy scripts, create wrappers, or commit installation paths. Resolve explicit overrides first, then sibling defaults. Validate the checkout root and expected repo identity through Git, including worktrees. Treat equivalent SSH and HTTPS remotes as the same identity and accept a fork whose upstream matches. For a repo without a remote, use its explicitly recorded local checkout and validate its Git root.
- Report resolved and missing repos, stale overrides, and identity mismatches. Persist explicitly selected exceptions, preserving other overrides. Surface a stale override for correction so the agent works against the intended checkout. Repeated runs should leave a stable result and existing branches in place. Clone a missing repo only when it is needed and within the requested scope.

## Formats

Use these shapes so the files stay compatible with the packaged resolver:

- `.workspace/repos.json`: `{"schema": 1, "workspace": "ID", "repos": [{"id": "ID", "purpose": "...", "clone_url": "URL", "path": "../ID", "instructions": ["AGENTS.md"]}]}`. Omit `clone_url` for a repo without a remote. Paths are relative to the workspace root.
- `.workspace/local.json`: `{"schema": 1, "repos": {"ID": {"path": "/absolute/or/workspace-relative/path"}}}`.
- Setup command: the packaged `python3 "$SKILL_DIR/scripts/setup-workspace.py" --workspace "$WORKSPACE"` reports each repo as `resolved`, `missing`, `stale-override`, `identity-mismatch`, or `not-a-checkout`, with `--json` for machine-readable output. Exit 0 when all resolve, 1 when only missing repos remain, 3 when a checkout needs correction, 2 for invalid input. `override ID PATH` validates and records an override, `unset-override ID` removes one, and `clone ID` clones a missing repo on request.

## 3. Establish documentation ownership

Use this layout for a new workspace. For an existing workspace, reuse equivalent paths where practical. The tree describes documentation homes. Populate them with grounded content as needed.

```text
<project-root>/                           # Default local layout
├── <workspace-repo>/
│   ├── README.md                         # Onboarding and setup
│   ├── AGENTS.md                         # Agent entry point and repo-map pointer
│   ├── CLAUDE.md                         # Import AGENTS.md when Claude is supported
│   ├── GLOSSARY.md                       # Project-wide terminology
│   ├── .gitignore
│   ├── .workspace/                       # Workspace metadata and future tooling
│   │   ├── repos.json                    # Committed checkout defaults
│   │   └── local.json                    # Ignored overrides, when needed
│   └── docs/
│       ├── adr/                          # Project-level decisions
│       ├── conventions/                  # Project-wide working rules
│       ├── architecture/
│       │   ├── README.md                 # Architecture index and deployment links
│       │   ├── c1-context.md             # Project system context
│       │   └── c2-containers.md          # Containers inside that system
│       └── journeys/
│           ├── README.md
│           └── <journey>.md
│
├── <implementation-repo-a>/
│   ├── <existing-agent-instruction-file>
│   ├── GLOSSARY.md
│   └── docs/
│       ├── agents/                       # Local operating and tracker guidance
│       ├── adr/
│       ├── conventions/
│       ├── features/
│       │   └── <feature>.md
│       └── architecture/
│           ├── c3/
│           └── c4/
│
├── <implementation-repo-b>/
│   ├── <existing-agent-instruction-file>
│   ├── GLOSSARY.md
│   └── docs/
│       ├── agents/
│       ├── adr/
│       ├── conventions/
│       ├── features/
│       │   └── <feature>.md
│       └── architecture/
│           ├── c3/
│           └── c4/
│
└── <infrastructure-owner-repo>/          # Can also be an implementation repo
    ├── <existing-agent-instruction-file>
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
        │       └── <environment>.md
        └── inventory/
            └── README.md                 # Stack or layer index and IaC links
```

- In home, point to the real child instruction files. Add a short workspace backlink to each child's active instructions when child changes are in scope. Keep enough local guidance for a standalone clone. Use relative documentation links inside a repo, forge default-branch URLs for published cross-repo docs, and PR or commit-permalink URLs for evidence tied to a revision. Agents follow the self-contained checkout instructions for local branch files; packaged automation is optional. Group repo navigation by area when the map gets large.
- A **Feature** records a repo-owned behavior exposed through a supported interface, its entry points, and how to verify it. A **Journey** connects two or more Features from a trigger to an observable outcome, including steps, handoffs, links, and evidence. The workspace owns cross-repo Journey docs. Start with Markdown files and give an entry a folder when it has diagrams or other supporting material.
- Keep one canonical C1/C2 pair directly under workspace architecture docs for the chosen system boundary. Use a project-wide pair when the project is treated as one software system. If the target has several distinct system boundaries, use clearly named files in the same architecture folder. Repo-local C3 and selective C4 views describe implementation. Link to shared diagrams and keep focused diagrams where they explain the flow. Use dynamic or sequence diagrams for order and handoffs.
- Put deployment diagrams and a small stack or layer inventory with whoever owns the IaC, and link to them from home. Use a dedicated infra repo when one already owns that work. Link existing design and deploy docs in place when they have a clear owner.
- When the project has a tracker, put a coordinated outcome that spans repo owners in a workspace issue and link the owners' issues or PRs using the available tracker relationships. Individual repos retain their local issue workflows. Follow the project's existing label vocabulary. Update links and maps when changes affect them, and use the project's document checks for link validation.

## 4. Apply and verify

For a new workspace, scaffold the entry points, repo map, setup tooling, and project docs in the agreed location. For an update, reconcile the current workspace with the contract and preserve existing user content, overrides, and history. Keep substantive child changes in their own repositories. Create hosted repositories, publish issues, or push changes when that action is authorized.

Walk a real representative Journey from home to the owning Feature docs and the available architecture, deployment, and verification evidence. Use the target's existing tests and contracts. State which parts were observed and which remain documented or inferred. Verify checkout resolution for defaults and overrides and check that a child repo remains usable on its own. Return the **full workspace and participating-repo documentation tree**, the artifact paths, what changed, and what was verified.
