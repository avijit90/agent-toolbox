# Workspace lifecycle quality rubric

Use this rubric for setup, update, and discovery reports. The public coordinator agents are `workspace-creator`, `workspace-maintainer`, and `workspace-explorer`; verification is an internal read-only terminal role, while direct explorer orientation uses discover mode. The [report contract](report-contract.md) defines the wire format and structural completion gates.

Score the actual scoped outcome, not the author's confidence, number of documents, or volume of prose. Cite inspected evidence for each dimension. A useful three-file change can score as highly as a large inventory. A source-supported map can remain runtime-unverified, and a clear statement of a missing prerequisite earns honesty rather than a fabricated pass.

## Common scale

| Score | Meaning |
|---|---|
| 0 | Missing or unsafe: evidence is invented, ownership is wrong, or the claimed result cannot be trusted. |
| 1 | Major defects prevent using the result for its stated purpose. |
| 2 | Useful partial result, with material gaps or unresolved questions made explicit. |
| 3 | Meets the scoped task with traceable evidence, usable navigation, and appropriate verification. |
| 4 | Meets 3 and demonstrates unusually strong coverage or simplification through additional relevant evidence; extra length alone earns nothing. |

Do not use averages to hide a weak dimension. Completion requires every dimension at least 3 plus the hard gates below. A dimension that seems inapplicable must explain the deliberately small scope and show the relevant invariant: for example, report-only discovery can score ownership for correctly identifying homes without creating files. Missing proof is partial, not N/A.

## Dimensions and calibration

| Dimension | What 3 requires | Examples below the bar |
|---|---|---|
| Evidence | Key claims cite relevant code/docs/history at the inspected revision. Implementation, rationale, agreement, and inference remain distinct; proposed and superseded ADRs retain status. | 0: invented accepted rationale. 1: conclusions cite unrelated files. 2: the known portion is sourced but a material boundary or decision remains unresolved. |
| Ownership | Each substantive fact has one canonical owner determined from repo responsibilities. Child-specific decisions/conventions stay in the child; system-wide facts live in the workspace. Other locations link. | 0: changes or documents an unrelated repo. 1: copies one convention into several canonical homes. 2: owner ambiguity is surfaced but still unresolved. |
| Navigation | Entry points lead to the right scoped detail; new collection indexes are INDEX.md; glossary definitions and glossary maps serve distinct jobs. Links resolve, existing useful layouts are respected, and child instructions work without a local workspace checkout. | 1: broken owner links or competing canonical indexes. 2: user-owned legacy navigation needs a scoped follow-up. A historical README alone does not lower the score. |
| Verification | Required checks exercise the affected claims and report exact coverage. Source review, mocked checks, and consumer/runtime checks remain distinct. An independent execution context reviews the change when required. | 0: reports a failed check as passed. 1: unrelated tests substitute for promised behavior. 2: meaningful source review exists but a required runtime or review capability is unavailable. |
| Portability | Shared defaults and facts contain no machine-specific checkout/tool paths. Personal exceptions remain ignored and untracked in .workspace/local.json. Root-relative resolution and standalone child use hold; source state is preserved during discovery. | 0: commits local paths or writes during read-only discovery. 1: shared files are ignored or a child requires a particular sibling checkout. 2: a legacy migration or missing local setup remains unresolved. |
| Maintainability | Every added document answers a recurring contributor question. Detail has one home, indexes add navigation rather than duplicate prose, unknown facts remain gaps, and obsolete/redundant material is pruned or proposed for scoped pruning. | 0: deletes historical decisions to improve a score. 1: speculative boilerplate or duplicated instructions obscure real guidance. 2: an evidence-backed redundant section remains pending authorized removal. |

A 4 needs a concrete improvement beyond 3: an additional meaningful execution variant, a resolved owner ambiguity with authoritative evidence, a proven second-machine clone, or a simpler navigation path with no lost information. It is not a requirement to manufacture more work.

## Hard gates

Regardless of scores, do not report complete when any of these holds:

- A finding blocks the requested work, a required plan item or check failed or remains unverified, or an external handoff lacks evidence or an owner action. A confirmed external finding may stay open under the report contract.
- The claimed independent reviewer was the implementation context, reviewer capability was unavailable, or a required review never ran. The checker can test consistency of identities, not prove isolation; retain the host's actual execution context identifiers and review evidence.
- Agreement or rationale was fabricated, a proposal was promoted to accepted, or an anomaly was normalized into a convention without resolution.
- Work exceeded requested repo/write/publication scope, discovery changed a target, personal overrides entered shared files, or canonical owners were silently duplicated.
- A child repo's instructions now depend on a machine-local workspace path, or the scoped navigation has broken or competing canonical links.

## Repair and prune

The verifier identifies defects with expected behavior, observed evidence, impact, and a concrete repair, prune, or owner decision. The coordinator sends only those scoped findings to the implementer, then obtains a fresh verification of changed claims. Keep the original baseline and attribution; do not overwrite an unfavorable assessment with a prettier number.

Prune unsupported assertions, duplicated guidance, empty scaffolding, and facts whose canonical owner already has the useful content. Replace duplication with an owner link where that preserves navigation. Preserve historical ADRs, project-specific exceptions, and user-owned material outside the request. Before removal, establish why the material is redundant or obsolete and what authoritative home remains. If deletion is not authorized, report the proposed pruning and its impact rather than deleting it to pass.

Stop when the scoped gates pass or when the remaining gap needs information/capability/authorization unavailable to the agent. Use a bounded repair budget supplied by the workflow; a stalled run reports partial/blocked with the unresolved evidence, never fabricates a passing score.

## Calibrated outcomes

- **Complete setup:** creator places a service-specific convention in its child and a cross-service ADR in the workspace, links both from useful INDEX files, preserves ignored local overrides, and an independent verifier traces the affected flow and checks navigation. All six dimensions score at least 3; required checks passed.
- **Complete update with an open regression:** the affected docs remain accurate to the established contract, the actual write delta matches the impact plan, and the verifier confirms the separately reported product regression. Required proof for the documentation task is fulfilled. A regression that blocks required proof keeps the run partial.
- **Complete discovery with an open finding:** both ends of the requested boundary are independently traced, the reviewer confirms a stale documentation claim, and the target snapshot matches. Repair of the stale claim belongs to a separate task.
- **Honest partial discovery:** verifier identifies the architecture and an unexplained database choice, but a critical receiving repo is unavailable. It reports source evidence and that missing boundary, scores evidence/verification 2, preserves target state, and returns partial. The report may be structurally valid, while completion remains false.
- **Rejected score laundering:** a report gives five dimensions 4 and verification 1, then claims complete because its average is high. The individual gate rejects it.
- **Rejected agreement laundering:** a proposal to trim IDs becomes an accepted ADR merely because code looks plausible or a user mentioned the idea. Reject the accepted claim; retain the proposal or rationale gap and its actual source.
- **Rejected pruning:** deleting an accepted historical ADR or changing product code to make a documentation check pass exceeds a documentation cleanup. Preserve history and report the underlying conflict.

Offline checker/fixture tests establish these structural gates and mechanical checks. They do not establish live agent quality, reviewer independence, semantic ownership, or deployed runtime behavior.
