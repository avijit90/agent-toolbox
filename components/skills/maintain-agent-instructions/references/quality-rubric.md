# Quality rubric

This rubric scores the instruction files themselves. It is a diagnostic proxy: a high score does not show that agents work better with the file. Behavioral evidence comes only from trials (`evaluation.md`).

## Blockers

Check these first. Any one blocks readiness regardless of the total, until corrected:

- a material contradiction between instructions, or between an instruction and current intent;
- a mandatory command that is wrong (does not exist, wrong runner, wrong directory, missing a required prerequisite);
- a consequential policy with no supporting source;
- a broken pointer to an essential instruction.

## Dimensions

Score each dimension 0–4 with a concrete evidence note (file and line, and the source checked). Use 1 and 3 for states between the anchors.

| Dimension | 0 | 2 | 4 |
|---|---|---|---|
| Correctness and currency | Material guidance contradicts current intent or repository behavior | Useful guidance with meaningful stale or unresolved details | Material claims match evidence; discrepancies and verification limits are explicit |
| Decision value and coverage | Important recurring decisions lack guidance, or content is mostly filler | Some useful decisions supported; consequential gaps remain | Observed high-value decisions are covered without an unnecessary fact inventory |
| Actionability | Conditions, actions, or completion are unclear | Most instructions usable; some require guessing | Trigger, action, prerequisites, and completion are clear where needed |
| Scope and consistency | Conflicting or mis-scoped requirements | Mostly coherent, with ambiguous exceptions or ownership | Guidance applies at the right scope, with clear ownership and resolved conflicts |
| Retrieval and organization | Needed guidance is hidden, broken, or buried | Generally reachable, with some weak pointers or excess detail | Important guidance is available when needed; references are selective and verified |
| Economy and maintainability | Heavy duplication, generic filler, or fragile copied detail | Mostly useful, with avoidable repetition or upkeep | Content earns its cost; authoritative sources are clear; edits stay localized |

Maximum: 24. Starting interpretation, not a calibrated standard: **20–24** is a candidate for behavioral evaluation, **14–19** needs targeted improvement, **0–13** needs substantial work.

## Scoring rules

- Score only what you assessed. If evidence for a dimension is unavailable (a command you could not inspect or run, a runtime whose loading you could not verify), mark it **unverified**, report the assessed points out of the assessed maximum (for example 15/16, two dimensions unverified), and give no overall readiness band. Unverified is neither a pass nor evidence of poor quality.
- Award nothing for headings, file count, word count, or listing every command. A missing template section is not a gap unless a real decision goes unsupported.
- A clean, useful file should score well and produce no findings. Do not invent improvements to justify the audit.
- With blockers present, report the total but state that readiness is blocked.

## Report shape

```markdown
## Blockers
<none, or one line each with evidence>

## Scores
| Dimension | Score | Evidence |
|---|---|---|
| Correctness and currency | 3 | AGENTS.md:12 says `npm test`; pnpm-lock.yaml and CI use pnpm |
...
**Total:** 19/24 (or assessed points with unverified dimensions named)

## Findings
1. <file:line> — <what is wrong> — <evidence> — <proposed disposition and change>

## Verification
<commands executed, inspected only, blocked; runtime loading verified or assumed>
```

Rename or merge sections when the audit is small; keep blockers first and evidence on every score.
