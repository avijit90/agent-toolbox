# Feature mapping forward tests

[`evals.json`](./evals.json) defines one case for each standalone lifecycle skill. Copy [`fixtures/access-system`](./fixtures/access-system) to a temporary directory before running a case. It has a supported CLI, a separate persistence module, a mocked test, an existing implementation map, and caller-specific documentation conventions. The fixture represents local evaluation only; it is not a Foundation integration test.

Run creation first. Use its output in fresh copies for the update and audit setups described in the case file. Give an evaluator the named skill, the raw workspace, and the request; reserve the review criteria for the reviewer. Keep source/maps before and after each run, commands/results, and proof artifacts. Audit cases must leave source and maps byte-identical. Runtime state and requested reports are compared separately.

Review the actual artifacts against the case criteria, including functional boundaries, real read-back evidence, caller layout, map identity, regression classification, and audit edit scope. A mocked CLI test alone does not establish persisted behavior. No baseline or statistical improvement claim follows from a smoke trial.

## Automated versus live coverage

`python3 scripts/validate.py --only catalog-static` checks the marketplace entry, all three skill entry points, case inventory, and identical bundled contracts. It does not execute these requests or judge mapping quality. The six skills also pass the create-skill frontmatter validator.

## Smoke observations — 2026-12-12

One fresh-context agent performed each request against a separate disposable fixture, using only the named skill and its local contract; reviewers checked the actual artifacts. These are n=1 task trials, not a repeated-run quality benchmark or a comparison against a baseline.

| Case | Observed result |
|---|---|
| Create | Wrote two cross-directory capability maps and the caller's `index.md`; preserved product and implementation documents. Nineteen CLI invocations covered successful mutations, read-back persistence, duplicate/unknown-member rejection, last-administrator protection, and uninitialized state. Distinguished the passing mocked unit test from actual persistence proof. All 24 map/index links resolved. |
| Update | Kept Feature IDs and file paths through the intentional `invite` → `add` public-command rename. Preserved the internal `Directory.invite` symbol, updated setup recipes in the related removal map, and did not rewrite implementation docs. Twenty-five CLI invocations plus the mocked unit test passed, including retired-command rejection and fresh persistence checks; all 24 links resolved. |
| Audit | Detected the injected missing last-administrator guard through the real CLI and persisted empty membership. Reported a product regression, stale historical evidence, and the mock test's limited coverage; kept the expected guard intact. Six of seven documented Feature cases passed and the injected regression failed as intended. All nine input source/map files remained byte-identical. |

Each run retained source hashes, commands/results, cleanup evidence, and map/report artifacts outside disposable state. Git histories were unavailable in this fixture, so hashes identify the snapshots. The scenarios did not cover every filesystem, concurrent-write, parser, or deployment condition; outputs identify these limits. The mock test passing despite the injected regression was an evaluation observation, not a successful guard check.

Installation, native discovery, and behavior on Foundation's actual UI/API remain untested here. Re-run the case requests against a real target before making target-specific claims.
