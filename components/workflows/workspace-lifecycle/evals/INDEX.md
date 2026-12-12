# Coordinator evaluations

- [Cases and assertions](evals.json): source-invocation creator, maintainer, and explorer requests.
- [Observed trials and limits](results.md): author trials, independent review, and fixes found during execution.
- [Report contract](../references/report-contract.md): outcome gates and packaged checker.
- [Quality rubric](../references/rubric.md): evidence-based scoring and pruning criteria.

Cases use disposable independent Git copies of the Dispatch fixtures shipped by the declared architecture-discovery dependency. Paths in `evals.json` are catalog-root-relative. Seed existing dirty/untracked notes, preserve their bytes and modes, and keep reports/snapshots outside every target. Fictional remotes establish fixture identity only; do not fetch them or infer live deployment.

The parallel-discovery case exercises bounded concurrent repo shards, a coordinator join and fresh integration review. It supplements the sequential-capability cases; timing overlap proves concurrent execution, while a performance comparison needs a separate comparable baseline.

Run source agent entry files through a host that supplies the declared workflow/skill dependencies. Capture the literal task packets, execution-context identities, exact commands, outcome, report-check result, before/after state, and source versions. Evaluate actual behavior, not wording. Offline checker tests cannot substitute for these trials, and an honest partial outcome can be the correct result of a deliberately missing review capability.
