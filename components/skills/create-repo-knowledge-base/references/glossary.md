# Writing the glossary

A glossary pins down what words mean in this project, so agents name things consistently and read domain code correctly. It is not a dictionary of programming terms.

## Which terms earn an entry

Keep a term if at least one holds:

- **It has a project-specific meaning.** "Label" means a printed shipping label, not a UI label.
- **An agent would plausibly misuse it.** "Order" vs "shipment" when one order can have several shipments.
- **It has aliases or competing names** in the code or among the team ("SKU", "item", "product").
- **It names a domain concept the code is organized around** (types, tables, queues, resources).

Skip general programming and framework vocabulary (`route`, `middleware`, `queue` in the generic sense) unless the project uses the word in a narrower sense.

## Where to find candidates

Domain type and interface names, database tables and columns, queue and job names, enum values, API paths and resource names, CLI commands and flags, event names, README and existing docs, and recurring nouns in comments.

## Entry format

```markdown
# Glossary

Domain terms as used in this repository. Code references show where each term lives.

- **Label**: A printed shipping label for one shipment, produced by the label worker (`src/jobs/worker.ts`). Not a UI label.
- **Shipment**: One physical package sent to a customer; identified by `id` in `POST /shipments/:id/label` (`src/routes/shipments.ts`). One order can have several. *Not to be confused with:* order.
```

Rules:

- One bullet per term, `- **Term**: definition.` Entries sorted alphabetically, no duplicates.
- Definition in one or two sentences, in the project's terms, at least a few words; say what it *is*, then what distinguishes it.
- Add a code reference (path, and symbol where useful) when the term lives somewhere specific. The path must exist.
- Note aliases (`*Also called:*`) and confusable terms (`*Not to be confused with:*`) when they exist.
- If a term is overloaded in the code (one word, two meanings), don't pick one silently: ask the user, or add the entry with both meanings and flag it as an open question in your summary.

## Keeping it useful

A glossary with 80 entries nobody reads is worse than one with 12 that settle real ambiguity. Prefer fewer, sharper entries.
