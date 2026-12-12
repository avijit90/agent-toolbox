# Workspace lifecycle report contract

This is the single report contract for `workspace-creator`, `workspace-maintainer`, and `workspace-explorer`. The coordinator assembles it; the internal terminal verifier independently assesses evidence using the [rubric](rubric.md). Source artifacts stay in their canonical owning repositories. Review packets, local checkout paths, and snapshots are run evidence, not portable project knowledge: keep them outside consumer repositories unless an authorized local-only location is explicitly ignored. Discovery snapshots and outputs stay outside every inspected target.

## Report fields

Use a JSON object with `schema: 1` and the following fields. All paths inside artifacts and references are slash-separated, owning-repo-relative paths without `..`, absolute paths, `~`, or drive prefixes. `scope[].path` is the local checkout root used for this run and is deliberately machine-local.

| Field | Shape and meaning |
|---|---|
| `mode` | `setup`, `update`, or `discover`. Creator uses setup, maintainer uses update. An internal verifier reviewing a creator/maintainer packet retains that target mode; direct explorer orientation uses discover. |
| `outcome` | `complete`, `partial`, or `blocked`. An honest partial report is valid; a passing report check alone does not mean the task completed. |
| `scope` | Nonempty array of `{repo, revision, path}` strings. Repo ids are unique. Record the inspected HEAD revision and actual local checkout root. Setup uses `unborn` for an initialized Git root with no first commit. Describe dirty-state limits in evidence. |
| `artifacts` | Array of artifact objects below; may be empty for discovery. List preserved/observed documents when their validation contributes to the claim. |
| `setup_coverage` | For setup, array of `{repo, kind, status, evidence}` keyed by the same `(repo, kind)` as the separate setup plan. Status is `passed`, `failed`, or `unverified`. Evidence is a nonempty array of independent review findings or concrete gaps. Omit in other modes. |
| `checks` | Array of `{id, repo, status, required, evidence}`. Ids are unique within a repo; status is `passed`, `failed`, or `unverified`; required is a boolean; evidence is a nonempty array of strings. For an unverified check, name the unmet prerequisite. |
| `findings` | Array of `{severity, category, evidence, action, resolved}`. Severity is `blocker`, `major`, or `minor`; category/action are nonempty strings; resolved is a boolean. Evidence cites expected and observed behavior. |
| `rubric` | Exactly six dimensions: `evidence`, `ownership`, `navigation`, `verification`, `portability`, and `maintainability`. Each is `{score, evidence}` with an integer score 0–4 and nonempty evidence array. No implicit N/A or average substitutes for a failed dimension. |
| `review` | `{independence, reviewer, implementation_author, evidence, independence_required?}`. Independence is `independent`, `self-review`, or `unavailable`. Identities identify actual execution contexts, not role names. Evidence cites the review packet/result or missing host capability. `independence_required` defaults to true; false requires an explicit authorized downgrade described in evidence. |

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

## Completion gates

A complete report requires:

1. Every rubric dimension independently scores at least 3, with evidence.
2. No unresolved blocker or major finding.
3. Every required check passed, and each scoped repo has at least one required check. Missing tools or runtime prerequisites are unverified, never passed.
4. An available review. Setup requires independent review. In other modes, it is the default unless the user explicitly authorized a downgrade. An independent reviewer's execution context must differ from the implementer's. If the host cannot isolate a required review, keep the outcome partial or blocked and name the limitation. Role labels alone do not establish independence.
5. A supplied filesystem root for every scoped repo when using the checker to validate complete claims. Its Git root and HEAD must match the report's scope.
6. For complete discovery, a baseline snapshot covering exactly the targets, stored outside them, with identical final content, modes, Git branch/revision/status, and dirty/untracked state.
7. For complete setup, the separate plan accounts for every required family across the repository scope. Every planned family appears in `setup_coverage` with `passed`, passes the structural artifact checks, and has independent semantic evidence.

These are minimum structural gates. The verifier must also examine canonical placement, evidence validity, test relevance, standalone child usability, authorization, and pruning quality. The script does not generate scores, validate remote pages, prove citations are true, detect all semantic duplication, or establish reviewer identity.

For parallel runs, cite the task ledger, all implementation/review execution identities, concurrency limit, joins and integration review in `review.evidence` and relevant checks. `implementation_author` identifies the coordinating implementation context; the evidence must include every worker author. The independent lead reviewer must have authored none of the output it approves. Shard passes are inputs to the final assessment, not independent claims that the whole scope completed. See [scheduling](scheduling.md).

## Checker interface

Run the bundled script in place; never copy it into a consumer repository. Set `WORKFLOW_DIR` locally to this installed workflow's directory; keep that installation path out of project files:

```bash
python3 "$WORKFLOW_DIR/scripts/verify_report.py" snapshot --repo-root workspace=/local/workspace --repo-root api=/local/api > /outside-targets/before.json
python3 "$WORKFLOW_DIR/scripts/verify_report.py" check /outside-targets/report.json --repo-root workspace=/local/workspace --repo-root api=/local/api --baseline /outside-targets/before.json --json
python3 "$WORKFLOW_DIR/scripts/verify_report.py" check /outside-targets/setup-report.json --repo-root workspace=/local/workspace --repo-root api=/local/api --setup-plan /outside-targets/setup-plan.json --json
```

`--baseline` applies to discovery and `--setup-plan` to setup. Snapshot stdout contains relative file/directory names, hashes for file and symlink contents, modes, branch/revision, and Git status, with `.git` excluded. It contains no file contents or remote URLs. Symlink targets are hashed rather than printed. Snapshots inspect symlink metadata without following directory symlinks. Redirect to an outside-target file to preserve the target state in the snapshot.

`check` exits 0 for a structurally valid report whose requested filesystem checks pass, including an honest `partial` or `blocked` report. Inspect `outcome` as well as exit status. It exits 1 for invalid input, inconsistent/unsafe completion claims, or failed filesystem checks. Its JSON result includes `valid`, `outcome`, `coverage`, `errors`, `warnings`, and `limitations`.

With no repo roots, partial/blocked reports receive only `report-only` validation. With roots, the checker validates declared artifact existence, root membership, local Markdown path links, reference targets, exact cross-repo content duplication, metadata portability, and `.workspace/local.json` ignore/untracked status when workspace metadata exists. It checks that shared metadata is not ignored and rejects agreement claims that contradict a recognizable explicit ADR Status line. Remote availability, fragment anchors, reference-style Markdown links, and behavior/runtime correctness need explicit separate checks. `filesystem+snapshot` additionally describes a discovery baseline comparison; it is not a claim of semantic or independent verification.

Malformed JSON, duplicate JSON keys, non-finite JSON numbers, booleans used as scores, duplicate ids, missing evidence, unsafe paths, root/revision mismatch, and fabricated complete claims are failures, not successful evaluations. Filesystem errors produce findings rather than a false pass.
