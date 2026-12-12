# Workspace lifecycle report contract

This is the report contract for `workspace-creator`, `workspace-maintainer`, and `workspace-explorer`. The coordinator assembles it, and the independent verifier assesses evidence using the [rubric](rubric.md). Source artifacts stay in their canonical owning repositories. Keep frozen plans and baselines outside every target. Keep other run evidence in external scratch, or in an explicitly ignored location if authorized for setup.

## Report fields

Use a JSON object with `schema: 1` and the following fields. All paths inside artifacts and references are slash-separated, owning-repo-relative paths without `..`, absolute paths, `~`, or drive prefixes. `scope[].path` is the local checkout root used for this run and is deliberately machine-local.

| Field | Shape and meaning |
|---|---|
| `mode` | `setup`, `update`, or `discover`. Creator uses setup, maintainer uses update. An internal verifier reviewing a creator/maintainer packet retains that target mode; direct explorer orientation uses discover. |
| `outcome` | `complete`, `partial`, or `blocked` for the requested work. Inspect the outcome even when the report checker passes. |
| `scope` | Nonempty array of `{repo, revision, path}` strings. Repo ids are unique. Record the inspected HEAD revision and actual local checkout root. Setup uses `unborn` for an initialized Git root with no first commit. Describe dirty-state limits in evidence. |
| `artifacts` | Array of artifact objects below. It may be empty for discovery or a verified no-op update. List preserved or observed documents when their validation supports the result. |
| `setup_coverage` | For setup, array of `{repo, kind, status, evidence}` keyed by the same `(repo, kind)` as the separate setup plan. Status is `passed`, `failed`, or `unverified`. Evidence is a nonempty array of independent review findings or concrete gaps. Omit in other modes. |
| `mode_coverage` | For update and discovery, array of `{id, status, evidence, proof?}` keyed by the independent plan's item IDs. Status is `passed`, `failed`, or `unverified`. Evidence identifies independently reviewed results or concrete gaps. Passed rows include `proof` at the required level. |
| `checks` | Array of `{id, repo, status, required, evidence}`. Ids are unique within a repo; status is `passed`, `failed`, or `unverified`; required is a boolean; evidence is a nonempty array of strings. For an unverified check, name the unmet prerequisite. |
| `findings` | Array of `{severity, category, evidence, action, resolved, disposition?}`. Severity is `blocker`, `major`, or `minor`. Evidence cites expected and observed behavior. An independently confirmed finding that belongs to another task can use the `handoff` disposition as described below. |
| `rubric` | Exactly six dimensions: `evidence`, `ownership`, `navigation`, `verification`, `portability`, and `maintainability`. Each is `{score, evidence}` with an integer score 0–4 and nonempty evidence array. No implicit N/A or average substitutes for a failed dimension. |
| `review` | `{independence, reviewer, implementation_author, evidence, independence_required?}`. Independence is `independent`, `self-review`, or `unavailable`. Identify actual execution contexts and cite the review evidence or missing host capability. Every `complete` outcome requires independent review. |

### Artifact objects

Required fields are `{repo, owner, path, kind, action, evidence}`. `repo` and `owner` must name the same scoped repository: the physical location is the canonical owner. A shared concern belongs in the workspace, and a repo-specific concern belongs in its child; the verifier establishes that semantic assignment from sources. A reference to a fact does not make its reader another owner.

- `kind`: `entry`, `index`, `glossary`, `adr`, `convention`, `architecture`, `implementation`, `feature`, `journey`, or `metadata`. Use `architecture` for C1–C4 view documents and `metadata` for workspace JSON, ignore rules, and related configuration.
- `action`: `created`, `updated`, `renamed`, `preserved`, `observed`, `retired`, or `proposed`. A proposed artifact need not exist yet; a retired artifact must no longer exist at that path.
- `evidence`: a nonempty array of source/revision, decision, or check references. Nonempty text is a structural requirement, not proof that the reference supports the claim.
- Optional `canonical_id`: stable id for the owned fact. It may appear on only one non-proposed/non-retired artifact. Other locations link to its owner rather than repeating canonical content.
- Optional `references`: array of `{repo, path}` pointing to canonical files in scoped owner repos. These do not transfer ownership. Use published links in documents across repository boundaries, so a child clone does not require a workspace-relative filesystem link.
- For `kind: adr`, require `decision: {agreement, rationale, evidence?}`. Agreement is `accepted`, `proposed`, `rejected`, `deprecated`, `superseded`, `user-supplied`, or `unknown`; rationale is `known`, `unknown`, or `inferred`. Accepted agreement requires nonempty decision evidence citing actual status and authority. For preserved, observed, or renamed historical ADRs, rationale may honestly remain unknown or labeled inferred; let the rubric and findings determine whether that gap prevents completion. Creating or rewriting an accepted ADR still requires supported known rationale. Never change an old record's status or invent a reason just to satisfy a checker. A user statement, implementation, or plausible explanation never silently becomes accepted team agreement. The verifier checks the cited record's content and supersession status.

New or renamed navigation indexes use `INDEX.md`. A preserved historical user-owned README index is not a naming failure by itself. Report its established layout honestly and migrate only within authorized scope. Two declared canonical indexes in one directory are a conflict; a retired index is excluded from that count. Repo onboarding README files are `entry`, not `index`.

A discover report never claims created, updated, renamed, or retired artifacts. A combined discover-and-document request may authorize a separate setup/update writing phase and report, without asking for an approval the user already supplied. Keep the read-only phase and its snapshots distinct.

## Setup coverage plan

After read-only discovery and ownership decisions, the coordinator stores the separate plan before dispatching writers. Keep it outside every target repo and use it to assess the same scope after writing. The format is `{"schema":1,"workspace":repo_id_or_null,"requirements":[{"repo":repo_id,"kind":family,"paths":[repo_relative_path]}]}`. Pass the file via `--setup-plan`. The checker verifies the report against this input. The review evidence establishes when and how the plan was fixed.

| Repo role | Required families |
|---|---|
| Every selected repo | `readme`, `agents`, `claude`, `glossary`, `adr`, `conventions` |
| Each child or standalone repo | `c3`, `c4`, `features` |
| The workspace repo, when selected | `c1`, `c2`, `journeys`, `metadata` |

Use `workspace: null` for a single standalone repo. A complete run with a named workspace requires at least one scoped child. Include exactly one row per required family in each scoped repo and list the intended normalized repo-relative artifact paths. Preserve established locations. Entry families require root `README.md`, `AGENTS.md`, and `CLAUDE.md` under `entry` artifacts. `CLAUDE.md` imports `@AGENTS.md` or is a pre-existing symlink resolving to the root `AGENTS.md`. The `metadata` row includes `.workspace/repos.json` and `.workspace/scaffold.json`, both schema-1 JSON objects. The repo map lists every selected child under its scoped repo id. An existing map can retain additional members.

For passed rows, every planned path must be declared as an actual artifact of a matching kind and exist with content. An ADR, convention, Feature, Journey, or architecture row may include its collection index and needs a substantive document beyond that index. Architecture rows accept Markdown and established text diagram formats. Whitespace, heading-only Markdown, and known scaffold placeholders fail. For partial or blocked setup, still account for every planned family. A `failed` or `unverified` row can list an absent artifact or an empty `paths` array if discovery leaves its destination unresolved. When the plan itself is unavailable, a partial or blocked report can omit `setup_coverage` or list unresolved rows with supporting evidence. A passed row requires a plan.

## Mode coverage plans

Store the coordinator's frozen update or discovery plan outside the targets, separately from the report and snapshot. The outer object is `{"schema":1,"mode":"update"|"discover","repos":{"repo-id":"revision"},"items":[...]}`. `repos` fixes the selected repo IDs and their inspected revisions. Cover each selected repo with at least one plan item. Pass the plan via `--mode-plan`.

| Mode | Item | What the reviewer checks |
|---|---|---|
| Update | `{id, repo, subject, basis, paths, proof}` | `basis` identifies the change range, audit scope, or supplied finding. `paths` lists exact allowed owning-repo-relative artifact paths. Use an empty list for a review item that has no authorized writes. Check each impact disposition against source and the actual delta. |
| Discovery | `{id, repos, question, proof}` | `repos` lists the selected repos needed to answer the question. Check the question, source references, and any material boundary or observation that the requested proof needs. |

Use unique item IDs and `proof: "source"` or `"runtime"`. Runtime evidence must exercise the requested path or outcome in the stated environment. Source evidence or an unrelated runtime test cannot satisfy required runtime proof. List every item in `mode_coverage`, with the evidence and proof obtained for a passed result or the concrete unmet requirement for a failed or unverified result. A partial or blocked run can disclose an unavailable plan or baseline. The checker still compares available preservation evidence.

In update, each actual file change must be on a planned path and reported with its matching artifact action. A rename records both the retired old path and the renamed destination. A verified no-op can pass with an empty delta. Preserve the pre-run branch, revision, logical index, and all out-of-scope content, including prior dirty or untracked files and local overrides. Run these checks before any authorized commit or publication. In discovery, preserve the entire snapshotted worktree and Git state.

A confirmed finding can remain open with `resolved: false` and `disposition: "handoff"` if its action belongs to another task and no required proof or deliverable is blocked. Update accepts this disposition for `product-regression`. Discovery accepts `product-regression`, `documentation-drift`, and `confirmed-anomaly`. Cite the observed evidence and owner action. A missing answer, unauthorized edit, or unverified required check still prevents completion.

## Completion gates

A complete report requires:

1. Every rubric dimension independently scores at least 3, with evidence.
2. Resolve any blocker or major finding that affects the requested work. Independently confirmed external findings may remain open under the handoff rule above.
3. Every required check passed, and each scoped repo has at least one required check. Missing tools or runtime prerequisites are unverified, never passed.
4. Fresh independent review in an execution context different from all authors of the reviewed work. If the host cannot isolate review, record the limitation and return partial or blocked.
5. A supplied filesystem root for every scoped repo when using the checker to validate complete claims. Its Git root and HEAD must match the report's scope.
6. For complete update or discovery, the pre-run snapshot covers exactly the scoped checkouts and the mode plan matches that scope. Each planned item passes with its required proof. Verify the authorized delta for update and unchanged state for discovery.
7. For complete setup, the separate plan accounts for every required family across the repository scope. Every planned family appears in `setup_coverage` with `passed`, passes the structural artifact checks, and has independent semantic evidence.

These are minimum structural gates. The verifier must also examine canonical placement, evidence validity, test relevance, standalone child usability, authorization, and pruning quality. The script does not generate scores, validate remote pages, prove citations are true, detect all semantic duplication, or establish reviewer identity.

For parallel runs, cite the task ledger, all implementation/review execution identities, concurrency limit, joins and integration review in `review.evidence` and relevant checks. `implementation_author` identifies the coordinating implementation context; the evidence must include every worker author. The independent lead reviewer must have authored none of the output it approves. Shard passes are inputs to the final assessment, not independent claims that the whole scope completed. See [scheduling](scheduling.md).

## Checker interface

Run the bundled script in place; never copy it into a consumer repository. Set `WORKFLOW_DIR` locally to this installed workflow's directory; keep that installation path out of project files:

```bash
python3 "$WORKFLOW_DIR/scripts/verify_report.py" snapshot --repo-root workspace=/local/workspace --repo-root api=/local/api > /outside-targets/before.json
python3 "$WORKFLOW_DIR/scripts/verify_report.py" check /outside-targets/report.json --repo-root workspace=/local/workspace --repo-root api=/local/api --baseline /outside-targets/before.json --mode-plan /outside-targets/mode-plan.json --json
python3 "$WORKFLOW_DIR/scripts/verify_report.py" check /outside-targets/setup-report.json --repo-root workspace=/local/workspace --repo-root api=/local/api --setup-plan /outside-targets/setup-plan.json --json
```

Use `--baseline` and `--mode-plan` for update and discovery, and `--setup-plan` for setup. Snapshots contain relative paths, file and symlink digests, modes, branch/revision/status, and a digest of staged entries and index flags. Git internals, file contents, and remote URLs are excluded. This comparison measures state before and after the run. Use read-only access and external scratch to constrain discovery during execution.

`check` exits 0 for a structurally valid report whose requested filesystem checks pass, including an honest `partial` or `blocked` report. Inspect `outcome` as well as exit status. It exits 1 for invalid input, inconsistent/unsafe completion claims, or failed filesystem checks. Its JSON result includes `valid`, `outcome`, `coverage`, `errors`, `warnings`, and `limitations`.

With no repo roots, partial/blocked reports receive `report-only` validation. With roots, the checker validates declared artifact existence, root membership, local Markdown path links, reference targets, exact cross-repo content duplication, metadata portability, and `.workspace/local.json` ignore/untracked status when workspace metadata exists. It checks that shared metadata is not ignored and rejects agreement claims that contradict a recognizable explicit ADR Status line. Required remote links, fragment anchors, reference-style Markdown links, and behavior need separate checks. `filesystem+snapshot` also records an update or discovery baseline comparison. Factual accuracy and review independence come from the evidence and actual execution contexts.

Malformed JSON, duplicate JSON keys, non-finite JSON numbers, booleans used as scores, duplicate ids, missing evidence, unsafe paths, root/revision mismatch, and fabricated complete claims are failures, not successful evaluations. Filesystem errors produce findings rather than a false pass.
