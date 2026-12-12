# Bounded parallel scheduling

The coordinator schedules work; implementers and verifiers remain terminal roles. Parallelism is an optimization within the same scope, ownership and verification gates. It does not create an additional public agent or require every invocation to fan out.

## Capacity and useful task size

Use at most three concurrent children by default, reduced to available host capacity after reserving the coordinator. Honor a smaller caller limit; a larger explicit caller limit can raise the default within host capacity. If capacity is unknown, establish it through the host's supported capability surface or start conservatively; never assume unlimited slots. A host with one child slot can still run an implementer then a different fresh verifier. A host with no fresh child context follows the disclosed self-review fallback.

Split substantial independent repo/domain work. Keep a small linked edit with one worker when startup, repeated context and synthesis would cost more than the work. Load only the selected skills and relevant evidence into each packet. Do not duplicate full-workspace discovery or run every skill once per worker.

## Ready tasks and resource ownership

Record prerequisite task ids and read/write resources in the work ledger. Dispatch only tasks whose prerequisites are complete. Refill available slots from the ready queue as tasks finish; do not wait for an unrelated slow task before starting a ready one. Prefer tasks that unblock shared synthesis or downstream maps. Host-specific launch, wait and cancellation APIs remain distribution concerns.

Two tasks can overlap when neither writes a resource the other reads or writes. Include indirect writes from generators, formatters, tests, Git commands, caches and report destinations. Different repo names alone do not establish independence; a command may touch siblings or shared outputs. Use separate external scratch/test state where needed. Unknown side effects serialize until scoped.

| Can usually overlap | Must wait or serialize |
|---|---|
| Read-only discovery of separate repos or domains | Ownership synthesis waits for the relevant discovery evidence |
| Child A docs and child B docs with settled, disjoint owners | Workspace repo map, scaffold state, shared INDEX/glossary/ADR numbering each has one writer |
| Independent Feature maps with distinct files and proof | A Journey waits for the Feature contracts it actually depends on |
| Read-only audit shards over frozen inputs | Review of a scope waits for its writers and integration to finish |
| Independent checks in isolated scratch environments | Snapshot/preservation checks wait for all writers in the measured scope |

The coordinator reserves a single writer for each shared resource. Workers propose shared index entries or cross-repo findings in their return packets; the designated writer integrates them once their dependencies are ready. Never have sibling workers append to one index, rewrite one scaffold record, or stage/commit in the same Git index concurrently.

Take initial snapshots before target writes start. Finish relevant read-only discovery before writers change its inputs. Reconcile conflicting terminology, owner proposals, contract assumptions and duplicate facts before publishing shared guidance; disagreement is a finding, not a last-writer-wins merge.

## Verification and repairs

Default to one fresh verifier after all selected output and shared synthesis are stable. For a large review, the coordinator may dispatch independent verifier shards over disjoint frozen scopes, then have an independent lead verifier integrate their results and review cross-repo links, ownership, coverage and final preservation. The lead may be one of those verifier contexts after the shards join, provided it authored none of the work it approves. No verifier launches children itself. Keep writers stopped in reviewed scopes; a repair invalidates affected review evidence and requires a fresh recheck.

Record every implementation context and reviewer assignment in local run evidence and cite it in `review.evidence`. The schema's single `implementation_author` field identifies the coordinating implementation context; it is not the complete author list for a parallel run. A lead reviewer must be independent of that context and every worker whose output it approves. The report checker cannot prove that independence.

Merge report fragments, deduplicate checks by repo/id, retain conflicting or failed results as findings, and check the combined report once all scope is accounted for. Do not average shard rubric scores or declare a whole workspace complete because each isolated repo passed. Re-run checks affected by a repair and final integration gates; reuse recorded unaffected evidence only while its inputs remain unchanged.

## Report and stop

Report tasks run concurrently, observed child limit, serialized dependencies, execution identities and any capability constraint. An elapsed-time improvement needs measured comparable runs; concurrency alone is not proof of a speedup. Keep timing and task records outside discovery targets or in authorized ignored local run state.

On failure, stop dependent tasks from consuming incomplete output; independent ready tasks may continue within scope. Cancel only workers this run owns when their work is superseded or the user cancels. Join or cancel all owned writers before final snapshots or handback, preserve their reviewable edits, and report any unresolved task honestly.
