# Canonical ownership

Choose the home before writing. Reuse a grounded existing owner unless the request changes it. A document's audience and fact ownership determine placement; file size and the convenience of the current checkout do not.

For ordinary-repo discovery with no selected workspace, report existing authoritative homes and ownership uncertainties within the question's scope. Choosing or creating a future shared home is not a discovery prerequisite. A required publication owner that remains ambiguous blocks that writing action; an out-of-scope governance question does not require creating a workspace or forcing a new owner.

| Knowledge | Canonical home | References elsewhere |
|---|---|---|
| Portable repo membership and default checkout layout | Workspace `.workspace/repos.json` | Entry instructions link to the map |
| Personal checkout/worktree or tool path | Ignored `.workspace/local.json` or local run state | Never copy into shared facts, docs, or generation records |
| Terms with the same project-wide meaning across repos | Workspace `GLOSSARY.md` | Child glossaries link to shared definitions |
| Terms specific to one domain/repo, including distinct meanings of one word | Owning repo/context `GLOSSARY.md` | Use `GLOSSARY-MAP.md` only to navigate distinct glossaries; do not force one definition |
| A decision binding multiple repos or a cross-repo protocol | Workspace ADR collection | Child docs link to that record and their local implementation |
| A decision about one repo's internals | That repo's ADR collection | Workspace index may surface a link; do not duplicate the ADR |
| A convention genuinely shared across repos, supported by evidence and authority | Workspace conventions | Child instructions link to the rule and document local exceptions |
| Repo-specific conventions, commands, or gotchas | Owning repo's instructions/conventions | Workspace navigation points to the child |
| C1/C2 system views, cross-feature Journeys | Workspace or selected shared documentation repo | Link to repo-owned implementation and Feature proof |
| C3/C4 implementation detail, local interfaces, side effects, tests | Implementing repo | Workspace maps link to these details |
| Deployment diagrams, environments, stack inventory | Repo owning the IaC | Workspace architecture index links to them |
| A behavior spanning repos | One selected Feature home with stable identity | Link all owning endpoints and avoid per-repo duplicates of the same Feature |

## Evidence and agreement

Record implementation, rationale, and agreement separately. Status such as accepted/proposed/superseded belongs to its cited record and scope. A merged implementation or recurring pattern alone does not establish architectural agreement. User-supplied explanations remain attributed to the user; missing rationale or conflicting authority becomes an explicit gap. Never convert an anomaly or proposed policy into an accepted ADR or enforced convention to make documentation look complete.

## Alignment and navigation

Align workspace and child instructions around ownership, correct commands, and links. Child repos must remain usable from a standalone checkout. No child may require a machine-specific workspace path merely to run its own tests or find its own instructions. Published cross-repo links are appropriate where available; unavailable shared context remains a recorded limitation.

Use root `README.md` for actual onboarding, `INDEX.md` for collection navigation, `GLOSSARY.md` for definitions, and `GLOSSARY-MAP.md` for navigation across distinct domain vocabularies. Use descriptive document slugs within Feature/Journey collections; a redundant prefix is unnecessary. Honor an established layout and migrate navigation names deliberately, repairing inbound links. A preserved custom README index is not permission to generate a second canonical INDEX beside it.

## Pruning

Keep one substantive home per fact. Replace duplicates with links, shorten instructions that merely restate discoverable defaults, and remove unsupported or unused material introduced by the run. Each removal needs a reason and must preserve useful constraints and stable navigation. Historical ADR status/provenance and user-owned content survive cleanup; an explicit retirement or supersession is not a silent deletion. Missing or ambiguous ownership blocks writing that fact, not unrelated work.
