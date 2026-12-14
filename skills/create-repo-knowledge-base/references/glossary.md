# Working with domain glossaries

## Find the owning glossary

Read the repo's agent guidance and follow its glossary pointer. Check for a glossary map and for established glossaries in the root, docs, and relevant packages. Reuse an existing file even when its name or location differs from the defaults.

Start with one glossary. For a new single-context repo, use `docs/GLOSSARY.md` when the first term is established. Add a root `GLOSSARY-MAP.md` when distinct domains genuinely need separate vocabularies. Package and repo boundaries help find evidence for a split. Compare how each area uses the term before deciding where its definition belongs.

## Create the first glossary

1. Read project guidance, onboarding docs, and representative domain code. Look at domain types, schemas, events, API resources, and tests for project-specific nouns. Compare their use across entry points to find competing names, overloaded terms, and apparent conflicts.
2. Record each useful candidate's current meaning and where you found it. Look for consistent usage in existing docs and behavior, or a term the team has already agreed on. Skip generic framework vocabulary and incidental names.
3. When a preferred name or definition is unclear, ask a concrete question that would distinguish the meanings. For example, if an invoice can exist before someone can sign in, ask which kind of **Account** exists at that point. Surface discrepancies between the discussion and code. Record the agreed answer when available. Keep unanswered questions and their evidence in the discovery findings so the team can revisit them.
4. Write the established terms in the owning glossary. Keep file paths, symbols, and other implementation evidence in the discovery findings or existing implementation notes.

## Maintain a glossary

For a small edit, read the owning entry, its neighbors, and the evidence relevant to the requested change. Add the agreed term, correct its definition, or record a misleading synonym on the affected entry. Update a directly affected cross-reference if needed. Keep other entries, formatting, and navigation intact. During authorized design work, write a settled definition as soon as it is agreed.

For a review, compare entries with current usage and flag stale definitions, competing names, and questions. Apply fixes within the requested scope. If more than one domain has a plausible claim to a term, ask which meaning the request concerns and keep the question visible while it is unresolved.

## Shared glossary handoff

For multi-repo setup, return candidate terms with each owning repo's current meaning, usage evidence tied to its inspected revision, and any recorded agreement or conflicting usage. Check both sides of a handoff against a shared contract or observed use. Repeated spelling alone establishes a candidate for comparison. Keep different meanings in their owning glossaries and link the contexts from the map when navigation is useful.

Once the coordinator verifies a common meaning and its project-wide scope, pass the designated workspace writer the verified `term` and `definition` for the scaffold's `glossary` facts. Retain the citations in the setup evidence and link to the workspace definition from child docs. Reconcile existing workspace glossary content through the scaffold plan and apply procedure or preserve the established user-owned file. Verify the next plan keeps the supported definitions, and report unresolved candidates or conflicts as findings.

## Entry format

Use a preferred term and a definition of one or two sentences. Bold related glossary terms where their relationship matters. Add an `_Avoid_:` line when a synonym could lead readers to the wrong meaning. Use a flat list of entries under `## Language` or group them under headings when the domain has natural clusters.

```markdown
# Shipping

Vocabulary for packages sent to customers.

## Language

**Shipping label**:
A printed identifier for a **Shipment** in transit.
_Avoid_: Label when it could mean a label in the UI

**Shipment**:
A physical package sent to a customer.
```

Follow established formatting for targeted edits. The original Workspace Kit form, `- **Term**: Definition.`, remains supported, including its alphabetical ordering and inline alias notes.

## Map distinct vocabularies

Use one relative Markdown link per context and a short description of when to use it. Add a relationships section when a handoff or genuinely shared concept helps readers navigate. The owning glossaries can each define **Account** when Billing means a party responsible for invoices and Identity means a representation of a sign-in identity.

```markdown
# Glossary Map

## Contexts

- [Billing](packages/billing/GLOSSARY.md) covers payment responsibilities and invoices.
- [Identity](packages/identity/GLOSSARY.md) covers sign-in identities and access.

## Relationships

- Billing associates its account with an Identity account when someone signs in to manage invoices.
```

Link to the glossary or map from the existing **Where to look** section in the agent guidance. Give a condition such as “Read before naming or changing domain types.” Follow the pointer and every context link to check that readers can reach the definitions.

See [Matt Pocock’s glossary format](https://github.com/mattpocock/skills/blob/main/skills/engineering/domain-modeling/GLOSSARY-FORMAT.md) for the language and map conventions.
