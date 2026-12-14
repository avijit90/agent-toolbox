# Architecture views and conventions

Use this procedure when the request or Creator plan includes these artifacts. Use the reviewed discovery evidence and inspect the source again when the planned view or rule needs more detail. Work in the owning repo and reuse its architecture and conventions layout. For a new layout, put C3 and C4 views under `docs/architecture/c3/` and `docs/architecture/c4/`, and conventions under `docs/conventions/`. Link the documents from their collection indexes and agent guidance.

## Repo-local C3 and C4 views

1. **Set the boundary.** Identify the C2 container or standalone program that this repo implements, and choose the public entry paths in the coverage plan. Reuse shared C1/C2 links where available. When one repo implements multiple containers, name which container each view covers. Keep deployment facts with the infrastructure owner.
2. **Draw the C3 components.** Show the major units inside the selected container, their responsibilities, and directional interactions. Include dependencies outside the boundary only where they explain an actual interaction. Name the interface at each material edge, such as an HTTP route, event, or persistence operation. An import can prove a code dependency, while a runtime interaction needs a call site or a configured interface.
3. **Draw the selected C4 code views.** Zoom in on a component or representative path named in the plan. Include the actual entry point, functions, modules, classes, or types needed to explain the implementation, and the branches, boundary crossings, or side effects that matter to it. Link to the enclosing C3 view. Keep ordering in a focused sequence view when it helps explain the path. Label that view as a flow and identify the code elements it explains.
4. **Write and link the diagram.** Embed Mermaid unless the repo already uses a supported diagram format. State the boundary, entry path, and what the diagram answers. Include enough source references for a reader to trace every material node and arrow to the inspected code, wiring, or contract. Group references when one source proves several elements. Use actual symbols and paths. For a cross-repo handoff, identify each available endpoint and the shared contract, and mark an uninspected receiver or unavailable contract as an evidence gap.
5. **Verify meaning and rendering.** Trace arrows from the source, including direction, message or data shape, and sync or async behavior where claimed. Compare the C4 view with its C3 parent and the C3 boundary with the linked C2. Check navigation and use existing render or lint tooling where available. Record the check and its limits. A render pass proves the diagram can be parsed. Claim runtime behavior only for the paths and environments exercised by observed checks.

Keep archetypal diagrams and unconfirmed paths out of the authored view. Write the supported portion and report any missing evidence that prevents a required view from passing. A heading or collection index alone provides no component or code coverage.

## Shared and repo-local conventions

For each candidate, record the rule, when and where it applies, the authoritative instruction or enforcing configuration, representative examples, and known exceptions. Distinguish an explicit documented rule, automated enforcement, and an observed pattern. A pattern can support an investigation. It cannot establish that contributors must follow a rule without authority or enforcement at the claimed scope.

- **Repo-local rule.** Write in the implementing repo. Explain the trigger, what contributors should do, what check or review enforces it, and the exceptions or gaps in enforcement. Preserve existing authoritative guidance and link from other docs.
- **Shared rule.** Write in the workspace when shared guidance or a decision binds the participating repos, or when a shared control enforces it. Check the applicable repos and any opt-outs. Link implementation and exceptions in the owning children. Leave repeated but independently owned rules local unless the evidence also establishes common authority.
- **Conflicting or unsupported rule.** Cite expected versus observed behavior and keep the conflict in findings. Verify whether a deviation is an approved exception or a gap before presenting it as such. Keep newly proposed policies out of the established conventions collection.

Recheck each published rule against its cited authority and examples. Inspect the actual check or configuration before calling it enforced. A check that exists and a check that passed during this run support different claims. Record which one you observed.

## Handback

Report the paths written or preserved, linked indexes, evidence supporting each view or convention, actual checks, and gaps by repo. Keep planned but unsupported artifacts visible as unresolved so the coordinator can assess completion. Use Feature maps for observable behavior and verification, and the architecture views for internal structure and code relationships.
