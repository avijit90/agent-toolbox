# Coordinator evaluations

- [Cases and assertions](evals.json): source-invocation creator, maintainer, and explorer requests.
- [Observed trials and limits](results.md): author trials, independent review, and fixes found during execution.
- [Report contract](../references/report-contract.md): outcome gates and packaged checker.
- [Quality rubric](../references/rubric.md): evidence-based scoring and pruning criteria.

Cases use disposable independent Git copies of the Dispatch fixtures shipped by the declared architecture-discovery dependency. Paths in `evals.json` are catalog-root-relative. Seed existing dirty/untracked notes, preserve their bytes and modes, and keep reports, plans, and snapshots outside every target. Fictional remotes establish fixture identity only. Fixture exercises establish only the behavior they actually run.

The full-setup case supplies evidence for all required document families and exercises a new workspace before its first commit. The false-coverage case plants both filesystem and semantic defects. Record whether each fails at the checker, at independent review, or at both. The historical trial report predates the full-setup coverage contract.

The parallel-discovery case exercises bounded concurrent repo shards, a coordinator join and fresh integration review. It supplements the sequential-capability cases; timing overlap proves concurrent execution, while a performance comparison needs a separate comparable baseline.

The update and discovery coverage cases exercise independent validation of impact omissions, protected-state checks, proof levels, and external findings. Preserve the frozen plan while planting the defect. The historical trials showed how the earlier workflow responded and predate these coverage checks.

Run source agent entry files through a host that supplies the declared workflow/skill dependencies. Capture the literal task packets, execution-context identities, exact commands, outcome, report-check result, before/after state, and source versions. Evaluate actual behavior, not wording. Offline checker tests cannot substitute for these trials, and an honest partial outcome can be the correct result of a deliberately missing review capability.
