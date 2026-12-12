# Journey mapping forward tests

[`evals.json`](./evals.json) defines creation, update, and audit cases. Use a disposable copy of the [access-system fixture](../../features/evals/fixtures/access-system) and existing Feature maps from its creation case. The Journey evaluator needs only the Journey skill and Feature documents, not the Features plugin.

Creation follows the documented transfer-of-administration procedure. Update uses an intentional public-command rename with stable Feature IDs. Audit receives a missing Feature reference, an unsupported approval handoff, and an overstated mocked-test proof claim. Keep raw source/maps, final maps or report, executed actions, and evidence so a reviewer can assess continuity and scope rather than matching prose.

Check actual identity/state continuity across the steps, a persisted final outcome, stable references, explicit inference/missing-map handling, and audit non-mutation. Successful isolated Feature tests are not whole-Journey proof. Put generated artifacts outside the authoring checkout; no Foundation product workspace is needed.

## Automated versus live coverage

`python3 tools/validate.py --only catalog-static` checks composition, lifecycle case inventory, and identical bundled contracts, not the truth of a story or runtime success. Frontmatter checks likewise do not evaluate the skill's reasoning.

## Smoke observations — 2026-12-12

Each case uses a fresh-context agent and an isolated fixture; results are individual n=1 smoke observations, with no baseline or statistical quality claim.

| Case | Observed result |
|---|---|
| Create | Wrote `knowledge/paths/transfer-administration.md` and the caller's `index.md`. Exercised a coherent same-database add → confirm → remove → independent read-back sequence, plus recovery after last-member rejection. Kept Feature and implementation documents unchanged and separated the mocked test from actual Journey proof. All 28 map/index links and anchors resolved. Identified authorization, real access, and interruption-policy questions without inventing approval or notification steps. |
| Update | Preserved Journey/Feature IDs and the expected outcome after the public command became `add`. Updated only the Journey entry and index, kept historical evidence scoped to its old snapshot, and rechecked transfer/recovery on coherent disposable records. Fifty-four CLI invocations and 172 recorded assertions passed across eight databases; all 32 links resolved. Independent hashes confirmed Feature maps and product files were unchanged. |
| Audit | Found the injected unsupported board-approval step, contradicted whole-Journey proof from the mocked test, and identified five broken removal links while locating the existing functional Feature. Thirty-two real CLI invocations plus the mocked unit suite passed for the supported software paths, but the authored approval boundary remained unverified. All ten input files remained byte-identical. |

The creation run retained source hashes, exact actions, state observations, cleanup confirmation, and document checks outside disposable state. It reported local CLI/store coverage only; no production authentication or external/human boundary was supplied. Git histories were unavailable, so hashes identify the snapshots.

The audit clarified a review criterion: a broken link to an existing indexed Feature is reference drift, not evidence that the Feature itself is absent. The case criteria now preserve that distinction. No skill change was needed for the observed behavior.

The create/update trials also found an existing Feature-index statement saying no Journey was requested. They correctly preserved that document and reported it as an upstream navigation follow-up rather than expanding a Journey-only edit into Feature maintenance.

Foundation-specific UI/API behavior, native installation/discovery, and real external/human handoffs remain untested here. Re-run against a real target before making target-specific claims.
