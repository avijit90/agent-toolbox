# Report format

Use exactly this structure. `scripts/report_contract.py` checks it, so headings, table columns, and field labels must match.

````markdown
# Docs re-evaluation: <repo name>

## Summary

- Files reviewed: <N>
- Gates holding: <X> of 4
- Criteria at B or above: <X> of <N graded>
- Checker: <E> errors, <W> warnings
- Findings: <N>

## Gates

| Gate | Holds | Evidence |
|---|---|---|
| G1 Pointer | yes | CLAUDE.md is `@AGENTS.md` |
| G2 Files exist | yes | ... |
| G3 Nothing lost | no | AGENTS.md dropped the BOM gotcha from the old CLAUDE.md |
| G4 No invention | yes | ... |

## Grades

| # | Criterion | Grade | Evidence |
|---|---|---|---|
| 1 | Commands | C | `AGENTS.md:9` uses `npm test`; repo pins pnpm |
| 2 | Architecture | ... | ... |
| 3 | Conventions | ... | ... |
| 4 | Gotchas | ... | ... |
| 5 | Currency | ... | ... |
| 6 | Economy | ... | ... |
| 7 | One home per fact | ... | ... |
| 8 | README usefulness | ... | ... |

## Findings

### 1. <short title>

- **File:** `AGENTS.md:9`
- **Severity:** major
- **Evidence:** <the doc's claim, and the code or checker output that contradicts it>
- **Fix:** <the specific change>

### 2. ...

## Proposed changes

### `AGENTS.md`

**Why:** findings 1, 3

```diff
- - Test: `npm test`
+ - Test: `pnpm test`
```
````

## Rules

- **Summary counts must match the tables**: gates holding = rows with `yes`; criteria at B or above = grades A or B; findings = numbered findings.
- **Grades** are `A`–`F`, or `N/A` with a reason in Evidence (e.g. no README in scope).
- **Every finding** has File (with a line number where one exists), Severity (`critical`, `major`, or `minor`), Evidence, and Fix.
- **Severity**: `critical` = an agent following the doc would break something or act on a falsehood (wrong command, nonexistent path, lost gotcha); `major` = costly or misleading (missing single-test command, large padding, duplicated sections); `minor` = wording, small padding.
- **Order findings** critical first.
- **Proposed changes** cite the findings they fix. If nothing should change, write `None.` under the heading.
- Gate failures and criteria below B each have at least one finding.
