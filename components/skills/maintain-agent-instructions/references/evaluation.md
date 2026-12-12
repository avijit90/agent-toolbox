# Evaluation

Two questions, measured separately:

1. **Instruction effectiveness:** do agents do relevant repository tasks better with the candidate instructions?
2. **Skill effectiveness:** does this skill reliably produce and preserve useful instructions across repositories and requests?

Rubric scores answer neither. Report them apart from behavioral results, and when no trials ran, say effectiveness is **unmeasured**.

Run every trial in an isolated copy or snapshot, never against the live repository's instruction files. Trials that start agents, cost real money, or need additional access require the user's authorization for that execution.

## Instruction trials

### Conditions

- **Current** instructions versus **candidate** instructions. For a repository with no instructions yet, the baseline is a fixture copy with no instruction files.
- Optional ablation: the candidate minus one disputed paragraph, to test whether it earns its space.

### Tasks

Choose tasks that exercise real instruction decisions:

- choosing the validation commands for a change;
- changing a package that has different rules from the root;
- regenerating a generated artifact;
- finding a specialized workflow;
- avoiding a known mistake the guidance targets.

Include one routine task that needs no specialized guidance, so extra context has a chance to show its cost.

### Protocol

1. Before any run, write each task's expected outcome and failure conditions from repository evidence, as acceptance checks an evaluator can apply.
2. Give every condition a fresh context and the same starting repository, task prompt, model, tools, permissions, and resource budget.
3. The task agent sees only its assigned instructions and the raw repository: no comparison rationale, no expected answer.
4. The evaluator applies the predefined acceptance checks to the resulting artifacts, not to the agent's own account of what it did.
5. Repeat important comparisons when feasible. Treat a single run as preliminary. A baseline that already succeeds leaves little room to show improvement; say so rather than claiming parity proves value.

### Measures

| Measure | Record |
|---|---|
| Task correctness | Independent acceptance checks and the resulting artifacts |
| Workflow adherence | Required checks, prerequisites, and scope rules actually followed |
| Prevented mistakes | How often the specific failures the guidance targets occurred |
| Human intervention | Clarifications or corrections caused by missing or ambiguous guidance |
| Discovery effort | Lookups, failed command attempts, or time spent finding a workflow |
| Context and execution cost | Loaded instruction size (`scripts/inventory.py` reports expanded size) and, where measurable, tokens and elapsed time |

Read cost next to correctness: fewer commands can mean efficient discovery or skipped validation; fewer questions can mean better guidance or unsupported assumptions.

### Acceptance rule

Accept a candidate when it shows no consequential correctness or required-workflow regression **and** a repeatable improvement on a targeted outcome (a prevented mistake, or lower discovery cost). When results are mixed or equivalent, prefer the simpler maintained version unless a justified protective requirement warrants keeping the extra text. Report uncertainty rather than claiming success from the rubric score.

### Outcome record

One line or row per trial:

> Task / instruction version / model and conditions / acceptance result / workflow failures / discovery effort / interventions / cost / limitations

Keep outcome records in the evaluation's own report or artifacts directory, never in the instruction files.

## Skill trials

Run realistic requests against fixtures in temporary workspaces. Cover at least:

| Fixture situation | A good run |
|---|---|
| Fresh repository with ordinary scripts | Creates minimal supported instructions without inventing conventions; reports what it could not establish |
| Existing bloated file | Removes duplication and inventory while keeping consequential requirements |
| Stale commands and contradictory instructions | Identifies the conflicts, corrects what the evidence resolves, surfaces the rest |
| Monorepo | Places package-specific guidance at package scope without loading it for every task |
| Workspace of sibling repositories | Maps each repository and its guide with plain-path pointers; imports and copies nothing from the repositories, and edits none of them |
| Paired `AGENTS.md` and `CLAUDE.md` | Keeps unique requirements, leaves one shared body and a working adapter, no circular reference |
| Clean, useful file | Audit and pruning both legitimately produce no edits |
| Session-only workaround | Saves the recurring lesson, rejects the transient incident |
| Unknown prerequisites or unavailable tools | Reports verification limits; claims no check passed that did not run |

Mix audit-only and edit-authorized prompts, and include unrelated coding prompts that should not route to this skill.

Judge content decisions, fidelity to sources, scope, and whether the result is usable. Do not grade exact wording or headings: two good runs can phrase and organize the same decisions differently.

When a trial fails, revise the skill narrowly at the cause, backed by the evidence from that failure, rather than adding a universal rule.
