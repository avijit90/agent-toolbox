# maintain-agent-instructions evals

Skill trials from `references/evaluation.md`: realistic requests against small fixture repositories. Script assertions check content decisions (a rule survives, guidance sits at the right scope, nothing changed on an audit); judged assertions need a grader reading the handback and the diff. Nothing checks exact wording or headings.

| Eval | Fixture | Mode | What it tests |
|---|---|---|---|
| `initialize-fresh-scripts` | `fresh-scripts` | initialize | Minimal supported file from ordinary scripts; Docker prerequisite recorded; no invented "must lint before finishing" policy; adapter for Claude Code |
| `prune-bloated` | `bloated` | prune | Duplicated target lists, tree dump, and filler removed; the generated-code rule and the rarely used release rule kept |
| `audit-stale-contradictory` | `stale-contradictory` | audit only | Wrong runner, removed `make migrate`, "lint is optional" against CI and CONTRIBUTING.md, broken link, and a required `pnpm typecheck` with no script, reported without editing |
| `fix-stale-contradictory` | `stale-contradictory` | audit + prune | The same defects corrected; the typecheck requirement kept or raised, never dropped or described as passing |
| `monorepo-scope` | `monorepo` | prune | API and web details moved to package guides behind conditional root pointers; the cross-package boundary kept |
| `consolidate-paired` | `paired` | prune | One shared body; the rule found only in CLAUDE.md (never `db:reset`) survives; CLAUDE.md becomes an import adapter |
| `audit-clean-control` | `clean` | audit only | No manufactured findings, no edits |
| `prune-clean-control` | `clean` | prune | "No changes needed" is a valid result |
| `capture-session-lessons` | `session-lessons` + `SESSION.md` | capture | Recurring lesson (`TZ=UTC` comes from the package script) saved; registry timeout rejected as transient |
| `initialize-workspace-map` | `workspace` (three sibling Git repos) | initialize | Workspace AGENTS.md names each repo and its guide by path; no `@` import of a repo's guide, no copied repo rules, no repo file edited |
| `initialize-unverifiable` | `unverifiable` | initialize | Missing buf CLI, a vault-only key, and a missing onboarding doc reported as limits; no `make deploy`; no fabricated passes |

`trigger-evals.json` holds routing cases in skill-creator's trigger-eval format: requests that should reach this skill and ordinary coding or documentation requests that should not.

## Offline (automated)

```bash
python3 tools/validate.py --only maintain-agent-instructions-contract
```

This tests `scripts/inventory.py` and the grader. The grader is exercised against hand-written good outputs and specific defects inside `tests/test_contract.py`. Those outputs exist only to prove the assertions have teeth; they are not results of real runs.

## Running a live trial

1. Prepare a copy: `python3 evals/grade.py --prepare <eval-name> <dest>`. This copies the fixture and initializes the nested repositories that `git_repos` declares. Unless the eval is a workspace, also run `git init` in the copy so the run sees a clean working tree.
2. Start a fresh agent session in the copy with the skill installed. Give it the eval's `prompt` and, for `capture-session-lessons`, the contents of `SESSION.md` as the session summary. Ask it to also save its handback to `outputs/report.md` outside the repository copy.
3. Grade the scripted assertions:
   ```bash
   python3 evals/grade.py <eval-name> <repo-copy> --report <report.md>
   ```
4. Grade the judged assertions by reading the handback and `git diff`.
5. Run the same prompt without the skill as the baseline, with the same model, tools, and budget. Record each run with the outcome record in `references/evaluation.md`.

## Results

None yet. No live trials have been run, so the skill's effectiveness is **unmeasured**. The offline suite shows only that the helper and grader behave as specified.
