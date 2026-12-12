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
- **Keep it short.** The report is read by a person deciding what to approve. One finding per *cause*, not per line: "worker renamed; 7 stale mentions" with the locations listed in Fix, not seven findings. Evidence and Fix are one or two lines each. For a small repo, aim for a report under about 80 lines.

## Drift report

For the drift mode, use this shorter structure. Findings and proposed changes use the same format as above; there are no gates or grades.

````markdown
# Docs drift: <base>..<head>

## Summary

- Range: <base>..<head> (<why this range, e.g. "PR branch vs main" or "merge 1a2b3c">)
- Changed files: <N>
- Docs affected: <N>
- Findings: <N>

## Findings

### 1. Worker renamed; docs still name the old file

- **File:** `docs/features/label-printing.md:8`
- **Severity:** critical
- **Evidence:** drift scan `stale-path`: `src/jobs/worker.ts` was renamed to `src/jobs/label-worker.ts` in this range
- **Fix:** replace the path at `AGENTS.md:18`, `docs/GLOSSARY.md:5`, and `docs/features/label-printing.md:8,15,21`

## Proposed changes

...
````

Rules: the summary's Findings count matches the numbered findings; every finding cites evidence from the range; findings are ordered critical, major, minor. A `changed-reference` you confirmed is still true is not a finding.
