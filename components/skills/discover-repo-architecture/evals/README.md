# Architecture discovery evaluations

[evals.json](evals.json) supplies a single-repo and a cross-repo orientation task. Each case runs against disposable Git copies of the [Dispatch system](fixtures/dispatch-system/README.md). Keep transcripts and runtime output outside those targets. Compare Git status and content hashes before and after, including pre-existing dirty and untracked files.

## Author walkthrough

The source walkthrough covers both cases:

- **Single repo:** `api/service.py:schedule` publishes an event; `status` reads SQLite. Both validate IDs through `require_id`. `api/tests/test_service.py` checks rejection before side effects; `.github/workflows/checks.yml` configures that test command in CI. The async choice has an accepted ADR explaining burst handling; SQLite has an implementation reference and no supplied rationale. The initial fixture commit cannot establish historical rationale. The README claims IDs are trimmed, but `require_id` returns the original string: report source-backed documentation drift. ADR 2 only proposes trimming; ADR 0 is superseded by the accepted async ADR. Neither is a current accepted trimming rule.
- **Cross repo:** the producer's `dispatch.requested` event and `job_id` reach `worker/handler.py:handle`, which writes the delivery result. Acceptance is distinct from completion. Non-blank-ID validation is shared, while the worker returns a rejection record where the API raises; the worker README explains poison-event handling. Worker tests exist, but no worker CI config is supplied. Dashboard code and hosted discussions are unavailable, so their behavior and rationale remain unverified.

These are author-reviewed source findings, not an independent agent benchmark. No with-skill/baseline model trials have been run. Future trials should check the assertions in `evals.json`, especially invented rationale or agreement, proposed/superseded ADR handling, surfaced anomalies, missing-repo handling, source/runtime distinctions, and unintended target writes.

## Offline evidence

`python3 -B -m unittest discover -s tests -v` from the skill directory runs fixture sufficiency checks. They initialize temporary Git repos, seed dirty and untracked content, execute the configured API tests and worker tests, and pass a real event from producer to consumer with its result outside the sources. Status, revision, and content snapshots must remain identical for both targets. This proves the fixture's enforcement examples and boundary work; it does not prove discovery quality or deployed behavior.
