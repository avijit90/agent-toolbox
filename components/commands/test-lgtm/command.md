---
name: test-lgtm
description: Run the lgtm decision-engine self-test and report every result.
depends_on: components/hooks/lgtm
---

Run the self-test bundled with `components/hooks/lgtm` and report its output verbatim. In a source checkout:

```bash
node components/hooks/lgtm/scripts/run-tests.js
```

In an installed package, run the same `scripts/run-tests.js` relative to the installed hook component. A passing run reports `0 failed`. These tests validate the normalized decision engine; they do not prove that a particular harness adapter registers or translates the hook correctly.

When troubleshooting, distinguish decision failures from adapter failures. A missing event, empty `denyRules`, or an incorrect native response mapping is an adapter issue. An unexpected decision from a normalized input is a component issue; report the failing case and expected versus actual decision.
