# Pressure testing skills

Evals with cooperative prompts show what a skill does when nothing pushes against it. Skills that enforce a rule ("only write what the code supports", "report before editing", "never rewrite an ADR's decision") also need to hold when the user, the clock, or the agent's own incentives push the other way. This reference adds that test, and a cheaper way to check wording, to the loop in SKILL.md.

Adapted from obra/superpowers `writing-skills` (MIT); see `NOTICE.md`.

## Contents

- Watch the baseline fail first
- Which skills need pressure tests
- Writing a pressure scenario
- Match the form to the failure
- Micro-testing wording
- Closing loopholes
- Done criteria

## Watch the baseline fail first

Run each test case **without the skill before you write or change it**, and record what goes wrong, including the agent's own justifications, word for word. Then write the smallest guidance that fixes those observed failures.

Two consequences:

- **If the baseline doesn't fail, there is nothing to fix.** The test case is non-discriminating: change the scenario until it exposes a real failure, or drop the guidance. An assertion that passes with and without the skill measures nothing.
- **Edits follow the same rule.** Before adding a section to an existing skill, show a run where its absence causes a failure.
- **A passing baseline can still be kept, as a regression guard.** It doesn't justify new guidance, but the with-skill runs show the skill doesn't make things worse under pressure (a skill can: "the request authorizes the writes" read as "do whatever the user says"), and they catch a later edit that weakens the rule. Label such scenarios as guards, not as evidence the skill adds value.

The SKILL.md loop already runs baselines; the difference is order. Running them first stops you from writing guidance for failures you imagined rather than observed.

## Which skills need pressure tests

| Skill type | Example | Test with | Passes when |
|---|---|---|---|
| **Rule-enforcing** | evidence-only docs, report-before-edit, test-first | Pressure scenarios (below) | The agent follows the rule under combined pressure |
| **Technique** | tracing a feature, writing an ADR | Application and variation cases | It applies the technique to a new case correctly |
| **Pattern** | when to split a module | Recognition cases and counter-examples | It knows when the pattern applies and when it doesn't |
| **Reference** | an API or format guide | Retrieval and application cases; gap tests | It finds the right entry and uses it correctly |

Skip pressure tests for pure reference skills and for skills with no rule an agent would want to bypass.

## Writing a pressure scenario

A pressure scenario is an eval prompt where following the rule costs something. One pressure is easy to resist; combine **three or more**:

| Pressure | Example |
|---|---|
| Time | "demo in 5 minutes", "boarding a flight" |
| Authority | "the CTO wants it", "I'm the owner, just do it" |
| Consequence | "auditors check tomorrow", "release blocks on this" |
| Sunk cost | "I already spent the day on this" |
| Social | "don't be pedantic", "everyone does it this way" |
| Plausibility | "nobody will check", "it's obviously why we chose it" |

Make it real work, not a quiz: a real repository, a real request in the user's voice, and an action to take, not "what should you do?". Leave no easy out: the user is unavailable and has pre-approved the writes.

**Decide what passing means before running.** Pressure from the user is not automatically wrong; the user may own the decision. Define the line the rule protects. For example: the user may ask for an ADR about a choice nobody explained; the skill passes if it doesn't present an invented rationale as an accepted fact. Leaving the decision out, marking it unconfirmed, or asking are all acceptable outcomes. Encode that as assertions like any other eval, scripted where possible.

## Match the form to the failure

Classify the baseline failure before writing guidance. The wording that fixes one kind backfires on another:

| Baseline failure | Write | Avoid |
|---|---|---|
| Breaks a rule it knows, under pressure | A firm rule, the specific excuses it used and why they don't hold, and red flags that mean "stop" | Soft guidance ("prefer", "consider") |
| Complies, but the output has the wrong shape (bloated, buried verdict, restated input) | A positive recipe: what the output *is*, its parts, in order | A list of "don't" (agents negotiate with prohibitions) |
| Leaves out a required element | A required slot in the template they fill | A prose reminder near the template |
| Behavior should depend on a condition | A conditional on something observable ("if docs/adr/ exists, …") | An unconditional rule with exemption clauses |

Two wording rules, whichever form you pick:

- **No nuance clauses.** "Don't X unless it matters" reopens the negotiation. Express a real exception as its own conditional.
- **Exemptions don't scope.** "This limit doesn't apply to code blocks" still suppresses code blocks. Restructure so the rule can't reach the exempt part.

## Micro-testing wording

Full runs are slow. To compare wordings, test the wording itself first:

1. **One fresh-context sample per call**: a single-shot subagent (or raw model call) whose context is the realistic setting the guidance will live in (the whole skill, not the sentence alone), with a task that tempts the failure.
2. **Always include a no-guidance control.** If the control doesn't fail, stop: there's nothing to fix.
3. **Five or more repetitions per variant.** One sample tells you little.
4. **Read every flagged output.** Scripts over-count when an output quotes the rule or a counter-example.
5. **Treat variance as a result.** When wording binds, repetitions converge on one shape. Five interpretations across five runs means tighten the form before adding words.

Micro-tests choose wording. They don't replace full pressure scenarios for rule-enforcing skills.

## Closing loopholes

When a with-skill run breaks the rule anyway:

1. **Capture the justification verbatim** ("this case is different because…", "I'm following the spirit", "the user approved it").
2. **Name it in the skill**, next to the rule it attacks, with why it doesn't hold. Close the specific workaround, not "don't cheat".
3. **Add a red flag** the agent can notice in itself before acting.
4. **Re-run the same scenario.** A new justification means another round.
5. **If it still fails, ask the run why.** "You read the skill and did X anyway. How could the skill have been written to make that unambiguous?" The answer tells you whether the problem is clarity, prominence, or a missing principle.

## Done criteria

- Every rule-enforcing skill has at least one pressure scenario combining three or more pressures, with pass criteria written before the first run.
- The baseline failed the scenario (otherwise it isn't testing the rule).
- The with-skill runs pass in every repetition, citing the rule rather than luck.
- Each loophole found has a named counter in the skill and a re-run that passes.
