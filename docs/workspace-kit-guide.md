# Using Workspace Kit

Workspace Kit helps a contributor find the owner of behavior, understand how it works, recover recorded reasons for important choices, and find evidence that a change works. It is a bundle of standalone skills. Its [manifest](../components/plugins/workspace-kit/plugin.yaml) contains skills; it has no workflow component, automatic dispatcher, or mandatory sequence.

## Start with the question you have

| Your question or task | Skill | Result |
|---|---|---|
| How is this unfamiliar system built? What conventions and decisions shape it? | `discover-repo-architecture` | Read-only report with a representative flow, source links, enforcement evidence, rationale gaps, and coverage limits |
| Where should cross-repo work start? | `create-workspace-repo` | A shared workspace with portable defaults, instructions, and project docs |
| The repo group or shared structure has grown | `update-workspace-repo` | Reviewed changes to shared workspace membership and docs; personal overrides preserved |
| What does a contributor need to start working here? | `create-repo-docs` | README, agent instructions, and pointers to the right detail |
| What do our terms mean, why were choices made, and how is behavior wired? | `create-repo-knowledge-base` | Glossary, evidenced ADRs, and implementation traces |
| What capability do we support, and how can we prove it works? | `create-feature-maps` | Behavior-level Feature maps with interfaces, outcomes, and verification recipes |
| How does an actor reach an outcome across Features? | `create-journey-maps` | Ordered Journey steps, handoffs, Feature links, and completion evidence |
| Are existing maps still accurate? | `audit-feature-maps` / `audit-journey-maps` | Findings and verification gaps; target docs remain unchanged |
| Apply known changes or audit findings to maps | `update-feature-maps` / `update-journey-maps` | Corrected existing entries and links, with their identities preserved |
| Are general repo docs stale or misleading? | `maintain-repo-docs` | Evidence-backed audit and scoped corrections when authorized |

## A useful path through an existing project

1. **Understand:** use discovery when the architecture or ownership is unclear. It works for one repo or related repos and produces a report in chat. Existing useful docs can make this step unnecessary.
2. **Establish navigation:** create repo instructions if they are missing. Create a workspace only when several independent repos need a common starting point; a single repo needs no workspace scaffold.
3. **Keep useful knowledge:** when you want discovery findings saved, choose the relevant documentation skill. Record a decision's rationale only where evidence supports it; unexplained choices remain visible gaps.
4. **Describe and verify behavior:** map the capabilities that matter. Build Journeys after their Features exist, so a Journey points to actual behavior and its proof. Implementation traces explain wiring; Feature maps explain supported behavior; Journeys explain actor-to-outcome continuity.
5. **Maintain when something changes:** refresh affected docs and maps after changes, or audit them when confidence is low. An audit reports; an update applies corrections. A source-backed description and a passing mock are not substitutes for runtime verification of the claimed path.

These are optional handoffs driven by the task. Installing the plugin does not run them. Each skill contains its own procedure and can be invoked directly; no skill requires completing every preceding step.

## Shared workspace versus each machine

Workspace configuration and internal metadata live in `.workspace/`: shared `repos.json`, ignored `local.json`, and shared `scaffold.json`. Future workspace tooling belongs there too; README, agent instructions, and knowledge docs keep their existing homes. Checkout paths are relative to the repo root, not `.workspace/`.

A maintainer runs workspace creation once and commits relative checkout defaults, shared docs, instructions, `.gitignore`, and the scaffold record. Contributors use those files directly with Git. A nonstandard checkout or worktree goes in ignored, untracked `.workspace/local.json` for that machine. It never becomes a shared default merely because an updater found it there.

Future agents follow the self-contained committed instructions, applying local overrides before defaults and validating the chosen checkout. Everyday work needs neither an installed setup skill nor Python. The resolver remains optional tooling inside the skill package. Maintainers periodically run the update skill and commit shared changes; local overrides and participating checkouts remain intact.

## What “workflow” means today

Each skill has a step-by-step workflow. The kit also has documented dependencies and handoffs: discovery can inform docs, Journeys use Features, and audits feed updates. There is no packaged orchestration workflow coordinating those tasks across sessions or automatically scheduling upkeep.

The catalog's `remote-session-dispatch` workflow belongs to a different plugin. This repository's [GitHub Actions workflow](../.github/workflows/ci.yml) runs offline validation of the toolbox itself; it does not maintain a consumer's workspace.

## The end goal

A new contributor or agent can start at the shared instructions, locate the right checkout, find the owner of a capability, follow its implementation and cross-repo handoffs, distinguish recorded reasons from hypotheses, and run the relevant checks. Shared knowledge stays portable, local choices stay local, and documentation gets updated where its owning facts change. More documents are useful only when they improve those tasks.
