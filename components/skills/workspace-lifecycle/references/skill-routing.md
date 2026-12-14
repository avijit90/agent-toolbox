# Skill routing

Resolve these declared dependencies through the installed package or source catalog. Read each selected `SKILL.md` and its required references. A standalone coordinator invocation needs its dependency closure, not a previous invocation of another public mode. Missing selected dependencies are concrete capability gaps, never silently successful omissions.

| Need | Component | Use |
|---|---|---|
| Architecture, conventions, rationale, and anomalies | `components/skills/discover-repo-architecture` | All modes, read-only evidence phase |
| New multi-repo shared starting point | `components/skills/create-workspace-repo` | Setup; reuse update for an existing workspace |
| Shared membership, layout, and generated-doc refresh | `components/skills/update-workspace-repo` | Update and setup reconciliation; preserve local overrides |
| Child entry instructions and onboarding | `components/skills/create-repo-docs` | Setup; create missing or repair inadequate entry docs while preserving sound existing content |
| Existing general docs, conventions, drift, and cleanup | `components/skills/maintain-repo-docs` | Audit in discover; scoped fixes in setup/update |
| Domain glossary, evidenced decisions, implementation traces | `components/skills/create-repo-knowledge-base` | Write at the canonical owner, preserving existing knowledge and ADR status |
| Established conventions and C3/C4 views | `components/skills/create-repo-knowledge-base` | Author in setup and refresh affected views and conventions in update using its source-backed procedure |
| New supported capability/proof maps | `components/skills/create-feature-maps` | Selected new Features in setup/update |
| Existing Features affected by a change/finding | `components/skills/update-feature-maps` | Update while preserving identities and expected behavior |
| Feature coverage, drift, or runtime gaps | `components/skills/audit-feature-maps` | Read-only verification/discovery; report regressions instead of weakening claims |
| Actor-to-outcome continuity across existing Features | `components/skills/create-journey-maps` | Only after Feature prerequisites exist |
| Existing Journey changes or findings | `components/skills/update-journey-maps` | Update ordered handoffs and proof without implicitly rewriting Features |
| Journey continuity and proof gaps | `components/skills/audit-journey-maps` | Read-only audit of the coherent sequence |

In setup, use the [coverage contract](setup-coverage.md) to route every required family to creation, repair, or verification. The workspace scaffold skills own generation of workspace entry files, shared glossary, and C1/C2 views from facts. Use knowledge-base discovery to establish shared term definitions and route them into those facts. In [update](update-coverage.md), select skills by impact item and follow Feature dependencies into Journeys. In [discovery](discovery-coverage.md), select read-only investigation and audit skills by question and proof required.

An audit does not authorize product fixes, a Journey does not create missing Features implicitly, and a discovery report does not authorize documentation writing unless the original request includes that phase. Carry prior authorization through all handoffs.
