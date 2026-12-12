# Feature and Journey mapping skills

Status: implemented and locally validated. Both mapping lifecycles are packaged in `workspace-kit`.

## Agreed direction

- Provide independent create, update, and audit skills for both Feature and Journey maps. The Foundation workspace is a prospective trial for the six skills.
- Use the functional vocabulary in [GLOSSARY.md](../GLOSSARY.md). Repository boundaries describe where implementation lives; they do not automatically divide Features.
- Link functional descriptions to the technical implementation and evidence that supports them. Keep behavior descriptions distinct from implementation detail.
- A Journey composes at least two Features in the model agreed during this interview. The reusable skills must respect the caller's established vocabulary and conventions rather than impose this convention on every project.
- Follow the caller's documentation conventions and output destination. The Foundation's home-repository design remains a separate discussion.
- Diagram generation is outside the requested scope, following the user's withdrawal of that requirement.
- Reuse existing tests, app controls, or API tools to check behavior. Creating new verification infrastructure is a separate task. Record concrete runtime evidence and identify unverified paths explicitly; source citations alone do not establish runtime success.
- Keep implementation maps in create-repo-knowledge-base and functional maps in the new skills, linked to one another without duplicating their contents.
- Maintenance distinguishes documentation drift, missing verification support, and product regressions. A failing behavior does not silently become a rewritten expectation.

## Reference practices

- [pstack creation skill](https://github.com/cursor/plugins/blob/main/pstack/skills/create-verification-skill/SKILL.md): behavior-level maps with entry points, concrete driving instructions, and observable proof; generated verification instructions are exercised before handoff.
- [pstack maintenance skill](https://github.com/cursor/plugins/blob/main/pstack/skills/maintain-verification-skill/SKILL.md): source review and live coverage; distinguish documentation drift from product regressions.
- [Atlas Journey example](https://github.com/poteto/verification-skill-example/blob/main/.cursor/skills/verify-atlas/references/features/multi-surface-journeys.md): compose the instructions in Feature entries into broader behavioral sequences.
- The original handoff also proposes Domain Storytelling for actor steps and handoffs that code alone cannot establish. Its exact role remains to be designed.

## Existing overlap

[create-repo-knowledge-base](../components/skills/create-repo-knowledge-base/SKILL.md) already creates implementation-oriented Feature maps: entry points, flow, key files, data, tests, and gotchas. It retains that responsibility. Functional maps link to those implementation maps where available. Journeys read the functional Feature maps. Missing or stale upstream material is a finding or draft prerequisite for a separate task. Documentation links do not schedule edits or invoke skills.

## Implementation choices

- `workspace-kit` includes `create-feature-maps`, `update-feature-maps`, and `audit-feature-maps`, plus the corresponding Journey skills.
- Each skill bundles its own map contract and requires no other skill installation. Catalog validation keeps the three contract copies per map type identical. Journey skills read existing Feature documents and report missing Feature prerequisites without implicitly creating them.
- Creation writes maps and an index. Updates apply evidenced corrections and preserve identities; inferred intent or product regressions are reported without weakening established outcomes. Audits leave maps and product code unchanged and return a report unless a report file was requested.
- Caller layout and terminology take precedence. Fallback destinations are `docs/feature-maps/` and `docs/journey-maps/`, each with a `README.md` index, so implementation maps retain their own purpose. Implementation maps default to `docs/features/` when available and use `docs/implementation-maps/` when `docs/features/` already has another role.
- A named request maps that scope. An unbounded request inventories source-backed candidates before selecting an initial set with the caller. Partial discovery never claims exhaustive coverage. Capabilities can span interfaces and repos; ambiguous splits are surfaced for review.
- Journey discovery uses concrete actor scenarios and Domain Storytelling questions in text. Steps identify their basis as observed, documented, user-confirmed, or inferred. Critical inferences and missing Feature references keep a Journey in draft status. Manual/external boundaries stay visible.
- Map confidence and runtime coverage are separate. A documented map can be source-/document-/user-supported while runtime paths remain unverified. Proof records the executed path, actual outcome, source revisions/dirty state, environment/profile, and evidence artifacts. Independent Feature passes do not prove Journey continuity.
- Updates preserve stable IDs and repair in-scope links, with migration notes or follow-ups for unavailable consumers. Missing repos, auth, runtime tools, and external prerequisites limit claims rather than prompting fabricated references or product changes.
- Audit outcomes are `clean`, `findings`, or `incomplete`. Clean requires complete source/process and runtime coverage with no findings; source-only or mock-only coverage cannot qualify.

## Validation

The [Feature evals](../components/plugins/workspace-kit/evals/features/evals.json) and [Journey evals](../components/plugins/workspace-kit/evals/journeys/evals.json) publish creation, update, and audit requests. The Feature fixture provides a two-directory CLI/store example, a mocked CLI test, and existing implementation documentation; the Journey cases compose its existing Feature documents. Catalog checks validate composition, lifecycle case coverage, and bundled-contract synchronization. Model smoke trials and their practical limits are recorded separately in each plugin's eval README; offline checks do not run models.

All six skills passed the create-skill format validator and were exercised in one fresh-context smoke trial each. Trials checked custom documentation layouts, cross-directory capabilities, intentional command renames, preserved map identities, real persistence/continuity evidence, missing references and unsupported process steps, regression classification, and audit non-mutation. The complete offline suite passed 12/12 with no skips. The initial sandboxed run blocked Node child processes with `EPERM`; the same validation passed outside that restriction, without changing the existing hook code. These results do not establish native installation or Foundation-specific behavior.

The earlier mapping-only recommendation was replaced by the agreement to check behavior with existing tools and report verification gaps explicitly.
