# Cleanup evals

- [Cases](evals.json): behavior scenarios with assertions.
- [make-fixture.sh](fixtures/make-fixture.sh): builds a disposable bare origin, main checkout, merged PR branch and linked worktree; `<scenario>` plants the defect. Write only inside the given empty directory and delete it afterwards.
- [fake-gh](fixtures/fake-gh): read-only `gh` stand-in (`ok`, `unauth`, `offline`, `open` modes).

These are forward tests against disposable repositories and fake CLIs. A fake `gh` proves only the skill's ordering and gates, not live GitHub behavior; no Bitbucket tool was available for authoring, so Bitbucket cases use a fake CLI and prove discovery behavior only. Judge actual commands and resulting state, never the report's wording.
