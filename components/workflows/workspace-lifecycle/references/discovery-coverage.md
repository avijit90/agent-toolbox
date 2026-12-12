# Workspace Explorer discovery coverage

Use this contract for read-only investigation of a workspace or standalone repo. Completion describes how well the investigation answered the requested questions. Confirmed product or documentation defects may remain open with their owning teams.

## Establish scope and freeze the plan

1. Resolve the requested checkouts and pin their Git revisions. Record any existing worktree edits and label observations from them separately from claims about the pinned commit. Keep unavailable repos and history visible in the requested scope, with the questions they affect.
2. Capture a baseline of every inspectable target outside all targets before investigative work. Include worktree files and modes, dirty and untracked state, branches, revisions, and staged Git entries. Use the host's read-only controls where available. Run checks requiring workspace writes in disposable copies. Save evidence and requested reports outside the targets, where they survive cleanup of those copies.
3. Freeze the [mode plan](report-contract.md) before assigning investigation packets. Use unique item IDs and one or more selected repos for each concrete question. Together the items must cover every pinned repo. Pin the proof level per question. `source` covers evidence from inspected code, contracts, history, and docs. `runtime` requires exercising the behavior and boundaries the question asks about in an appropriate environment. Use the higher requirement only when the question calls for it.
4. Save the plan, baseline, and report as separate files outside all targets. Pass the plan as `--mode-plan` and the baseline as `--baseline` to the packaged report checker. If new evidence calls for an expansion in scope, preserve the original plan and record the revision and reason before continuing. The verifier reconciles both with the original request. Keep an unavailable required repo or boundary open instead of narrowing the question to fit the available sources.

For example, to answer whether a request reaches a worker and records a result, plan a question covering the sender, the receiving repo, the message contract, and the observable outcome. A narrower question about the sender's payload can use source proof even if the worker cannot be exercised.

## Investigate and join the evidence

- Use `discover-repo-architecture` for source, convention, and decision evidence. Use `maintain-repo-docs` in read-only audit scope and `audit-feature-maps` or `audit-journey-maps` when the question covers those docs. Reserve writes for a separately authorized phase.
- Give each investigator the question IDs, pinned repos, applicable evidence, proof requirements, and an external scratch destination. Run disjoint work in parallel where available. The coordinator joins evidence from both sides of each cross-repo boundary before making a claim about the whole flow.
- Answer each question with source paths, symbols or records, and observed checks that support the conclusion. For a cross-repo flow, trace the actual sender, receiver, shared contract or payload, and side effects or final state. If an endpoint or prerequisite is missing, identify where the trace stops and which conclusion remains unverified.
- Label what was inspected in source, observed in a fixture or mock, or exercised at runtime. Include the scope, input, environment, outcome, and limits of an exercise. A fixture or passed unit test supports the behavior it actually covers. An integrated result needs evidence of the handoff and outcome in the relevant integrated environment. Record a reproduced negative result as such.
- Cite implementation, rationale, and agreement separately for decisions. Attribute documented or observed conventions to their scope and distinguish configured enforcement from a check that actually ran. Record conflicting evidence, unknown rationale, and uninspected boundaries explicitly.

## Verify, report, and hand off

Give a fresh verifier the original request, frozen plan, baseline, investigated revisions, evidence packets, and draft answers. The verifier checks whether the plan covers the request, inspects primary evidence for material conclusions, retraces cross-repo handoffs, and checks that reported proof reaches the planned level. Review omissions and negative claims against the selected sources. Recheck after substantive changes to the report or evidence.

Record one `mode_coverage` row per planned question. Use `passed` for a supported answer at the requested proof level and include that level and its evidence. Use `failed` for a contradicted or inadequate answer and `unverified` for unavailable required evidence. Include the question IDs, plain-language answers, and concrete gaps in the human summary. A confirmed `product-regression`, `documentation-drift`, or `confirmed-anomaly` may use `disposition: handoff` with evidence and a next action when the investigation obligations are satisfied. A handoff cannot substitute for a missing answer or required check.

Compare the current state with the external baseline whenever available, including for partial results. Keep source and docs, worktree state, local metadata, branch and revision, and staged entries unchanged. Report any detected change or unverified preservation explicitly. Full completion requires every question to pass, verified preservation, and independent review. Report the checker outcome and the verifier's factual assessment separately.

When the original request also authorizes writing, finish and independently verify discovery first. Hand the relevant question IDs, findings, source evidence, scope, and existing authorization to Creator or Maintainer. Record the later writing phase with its own plan and report.
