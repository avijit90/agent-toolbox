# Journey map contract

## Meaning and scope

A Journey follows an actor from a trigger through an ordered use of Features to an outcome, including handoffs and the condition that establishes completion. A Feature is an observable capability, not a repository or implementation call. The same Feature may participate in several Journeys, and a Journey may stay within one repo or cross software and organizational boundaries.

Apply the caller's vocabulary first. Without an established convention, this toolkit proposes at least two distinct Features per Journey; the count is a local modeling default, not a rule from pstack or Domain Storytelling. Do not split a Feature artificially to reach that count. If the available scenario does not satisfy the chosen convention, report the mismatch and propose the appropriate scope.

Existing Feature map documents are inputs; no Feature-authoring plugin is required to read them. For a missing Feature, name the candidate capability and supporting contract/source, record the missing-map prerequisite, and retain draft status. Do not create or edit Feature entries implicitly. A referenced implementation map alone does not establish a behavior-level Feature contract.

## Discover a concrete story

Use Domain Storytelling as a conversation technique: a particular actor does something with a work object or piece of information and passes it to someone or something else. Trace the common case first, then isolate material alternative/recovery scenarios. Ask about only the steps and decisions the available sources cannot establish. Retell the ordered scenario for review when human confirmation is needed; agreement is not assumed when the user is unavailable.

Include necessary offline and external steps. Identify their actor, input, output, and basis: observed, documented, user-confirmed, or inferred. An inference remains a review question. A documented manual approval is not runtime proof that approval happened in this test. Keep current operation separate from a proposed future process; a proposed story cannot be reported as discovered implementation.

## Destination, identity, and entry contents

Follow the caller's documentation layout. Without one, use `docs/journey-maps/README.md` and one Markdown entry per scenario in the selected documentation repo. Use stable IDs such as `journey/transfer-administration`; preserve them across renames. Record system scope and participating repositories/services. Keep an index with ID, title, actor/outcome, map location, and unresolved candidates or prerequisites.

Use the caller's format when it preserves the following information; otherwise use a title, ID/scope metadata, and these sections:

| Section | Contents |
|---|---|
| Actor, trigger, and outcome | Whose need starts the scenario, why it starts, and the observable condition that establishes completion. |
| Preconditions | Roles, initial data/state, prerequisites, external actors, and Feature availability. |
| Sequence and handoffs | Ordered actor actions, linked Feature IDs, input/work object, output or state passed onward, recipient, and evidence/confirmation basis. Explicitly identify manual or inferred steps. |
| Alternatives and recovery | Supported failure, cancellation, retry, recovery, and permission scenarios; separate substantial alternative stories rather than hiding conditions. |
| Verification | Existing Feature recipes by link; Journey-specific ordering, waits, identity continuity, final checks, runtime results, and evidence. |
| References and gaps | Feature entries, API contracts, relevant tests/source/implementation maps, unanswered questions, missing references, and unavailable boundaries. |

Keep Feature-specific selectors and commands in Feature entries when possible; a Journey owns the sequence and cross-step checks. Check IDs and links within available repos; state unavailable targets explicitly rather than inventing files. A removed or split entry needs updated in-scope references and a retirement/migration note for unavailable consumers.

## Evidence and completion

Keep story confidence separate from runtime coverage:

- **Documented map:** the actor-to-outcome story and Feature references are supported by source, documentation, observation, or explicit user confirmation.
- **Draft map:** critical steps are inferred, the chosen Journey convention is unresolved, or required Feature references are missing. Attach each question to its affected step.
- **Runtime result per sequence/boundary:** `passed`, `failed`, or `unverified`, with the action attempted and the concrete missing prerequisite when blocked.

For runtime evidence record the scenario and cases, participating source revisions (including dirty state), environment/profile, commands or human actions actually performed, input/record identity carried between steps, observed handoff and final result, and inspectable artifact locations. A final screen alone does not prove persistence or an external side effect. Verify through a read-back, reload, actual contract response, or other independent observation appropriate to the outcome.

Passing each Feature on unrelated records or setups does not prove the Journey. Carry actual identity/state across the whole sequence, using existing supported verification tools. Describe any mocked boundary; mock-profile UI coverage cannot establish backend persistence or cross-service transport. Unknown or unexercised manual steps prevent a whole-Journey runtime claim even if the software portion passed.

Use disposable accounts/data/instances for mutations. Health-check the instance and build, clean only resources the run created, and confirm evidence survives cleanup outside scratch state. Leave actions outside the task's authorization unverified. Existing runtime, auth, data, or harness gaps remain blockers rather than an implicit task to fix product code or generate verification infrastructure.

Report map completion separately from sequence coverage. Creation and updates can produce documented/draft entries with partial runtime coverage, but cannot claim integrated success for unexercised boundaries. A full audit is clean only with complete source/process and runtime coverage and no findings. An observed regression stays an expected-outcome failure, not a reason to rewrite the map to match the bug.

## Design references

These are original Agent Toolbox procedures informed by:

- Lauren Tan's [Atlas multi-surface Journeys](https://github.com/poteto/verification-skill-example/blob/main/.cursor/skills/verify-atlas/references/features/multi-surface-journeys.md): compose Feature instructions and check cross-surface outcomes.
- [pstack maintenance](https://github.com/cursor/plugins/blob/main/pstack/skills/maintain-verification-skill/SKILL.md): source and runtime coverage with distinct drift and regression findings.
- [Domain Storytelling quick-start](https://domainstorytelling.org/quick-start-guide): actor activities, exchanged work objects, concrete scenarios, and retelling for expert review. This workflow uses that conversation method in text; it does not generate diagrams.
- [GOV.UK whole-problem mapping](https://www.gov.uk/service-manual/design/map-a-users-whole-problem): follow the actor across online/offline and service boundaries.

These sources do not establish the toolkit's two-Feature default or any repository-based Feature boundary. New verification infrastructure remains a separate task.
