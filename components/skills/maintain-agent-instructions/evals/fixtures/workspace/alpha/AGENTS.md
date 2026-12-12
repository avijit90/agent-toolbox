# AGENTS.md

Ledger service: records double-entry transactions.

- Test: `make test`. Property tests run only with `LEDGER_STRICT=1`; CI sets it.
- Amounts are integer minor units; never floats.
