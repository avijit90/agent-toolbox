# Feature map contract

## Meaning and boundaries

A Feature is a meaningful capability available to a person or another system, defined by observable behavior. One Feature may have UI, API, CLI, MCP, or other supported entry points across several repos. Repository boundaries and internal calls do not determine Feature boundaries. An API can be independently mapped when its consumers rely on a distinct supported contract.

Prefer the caller's vocabulary and granularity. Distinguish a capability from an area containing several capabilities and from a Journey sequencing them. Split when independently meaningful behavior or substantially different preconditions warrant it; consolidate duplicate entries that merely describe different interfaces to the same capability. Record ambiguous boundaries for review. Background work can be a Feature when a supported trigger and externally observable outcome establish its contract.

## Destination and identity

Follow existing documentation conventions, including index and link formats. Without conventions, use `docs/feature-maps/README.md` plus one Markdown file per selected Feature. Keep stable IDs such as `feature/remove-administrator`, scoped to the documented system. A rename does not change identity. Record the system and participating repos so relative links have an unambiguous base.

Implementation maps explain the code wiring and are optional evidence. Link to existing traces and use source and tests directly when a trace is missing. Creation and updates write functional Feature content, its index, and in-scope navigation links. Preserve implementation sections when a caller combines both views. Report implementation gaps and affected Journey references for follow-up without editing those documents.

## Required information, not a mandatory schema

Use the caller's format when it carries the following meaning. Otherwise use a title, a short summary, ID/scope/participating-repo metadata, and these sections:

| Section | Contents |
|---|---|
| Behavior | Consumer, capability, observable outcome, and important supported sub-behaviors/limits. |
| Entry points | Every known supported way to reach the mapped behavior, including relevant roles, flags, and modes. |
| Verification | Preconditions, exact existing tool invocation or human actions, expected observable result, side-effect/persistence check, and evidence result for each in-scope path. |
| Implementation links | Source paths and symbols, API contracts, tests, and implementation maps. Identify the repo for each link; link detailed wiring instead of embedding it. |
| Gotchas and gaps | State/auth prerequisites, unsupported variants, missing sources or runtime tools, and unresolved decisions. |

The index lists ID, title, purpose, and map location. It states discovery scope and outstanding candidates so a small initial set cannot be mistaken for a complete inventory. Index links and existing implementation links must resolve, or explicitly identify an unavailable repository/reference rather than pretending a missing file exists.

## Evidence and completion

Mapping accuracy and runtime coverage are separate:

- **Documented map:** its claimed behavior, boundaries, and references are source-, document-, or user-supported. A test's existence supports a claim about test coverage, not a claim that it passed.
- **Draft map:** capability boundaries or critical behavior still depend on inference or unresolved intent. Keep uncertainty attached to the affected claim.
- **Runtime result per path:** `passed`, `failed`, or `unverified`. Describe the attempted command/action and actual observable result; for unverified paths name the missing prerequisite or tool. A failure is evidence, not incomplete success.

For each runtime claim record the entry point and case, source revision (or identified dirty state), environment/profile, executed action, outcome, and inspectable evidence location. In a multi-repo run identify every participating revision. Aggregate runtime coverage is complete only when all paths in the stated scope were exercised; report partial coverage and exclusions otherwise. Never use old evidence as proof of a changed path.

Prefer the project's existing supported harness. Exercise real consumer entry points, not internal setters. Check side effects through an independent observation such as a read-back, reload, file, or subsequent request. State which boundaries mocks replace: a mock-profile UI test cannot prove backend persistence or integrated transport. A test run covers the behavior and profile it actually exercised.

Use disposable accounts/data/instances for mutations, health-check the actual instance and build, and clean only resources the run created. Keep evidence outside disposable state and confirm it survives cleanup. If the only available path would mutate shared or external state outside the task's authorization, leave it unverified and report the prerequisite. Missing startup, auth, data, or verification support is a concrete blocker; mapping work does not authorize building a new harness or fixing product code.

Audit reports account for source coverage and runtime coverage separately. A missing check, failed behavior, and documentation error require different next actions. Creation and updates may finish with documented/draft entries and partial runtime coverage, but the handoff must say so; they cannot claim the whole capability works.

## Design references

These are original Agent Toolbox procedures informed by the following inspectable practices, not a port of a native runner or a claim of equivalent verification coverage:

- Lauren Tan's [pstack creation workflow](https://github.com/cursor/plugins/blob/main/pstack/skills/create-verification-skill/SKILL.md): discover through supported consumer surfaces and make behavior reproducible with observable proof.
- [pstack maintenance workflow](https://github.com/cursor/plugins/blob/main/pstack/skills/maintain-verification-skill/SKILL.md): source and runtime coverage; distinguish documentation drift, harness gaps, and product failures.
- [Atlas feature map](https://github.com/poteto/verification-skill-example/blob/main/.cursor/skills/verify-atlas/references/features/README.md): behavior-level entries and explicit proof limits.

The deliberate scope difference: these skills document and exercise maps using existing tools. They do not generate a project verification skill or control CLI. Runtime blockers remain visible in the output.
