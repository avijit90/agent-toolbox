# Rubric: README.md, AGENTS.md, CLAUDE.md

Grade each criterion A–F. A run passes when every **gate** holds and no criterion is below B. Criteria marked *(script)* are decided by `scripts/check_docs.py`; the rest need judgment and evidence.

## Gates (pass/fail)

| Gate | Holds when |
|---|---|
| G1 Pointer *(script)* | `CLAUDE.md` contains only `@AGENTS.md` (comments allowed). |
| G2 Files exist *(script)* | `AGENTS.md` and `README.md` exist; README starts with a title. |
| G3 Nothing lost | Every still-true fact from a previous CLAUDE.md, AGENTS.md, or other agent rule file appears in AGENTS.md (or was moved to a pointed-at doc). |
| G4 No invention | No command, path, or rule appears without a source in the repo or from the user. |

## Criteria

| # | Criterion | A | C | F |
|---|---|---|---|---|
| 1 | **Commands** *(script, partly)* | Install, run, test, single test, lint present where they exist; exact runner; every one resolves *(script)*; ordering constraints stated | Main commands present; single-test form or ordering missing | Missing, wrong runner, or a command that doesn't exist |
| 2 | **Architecture** | Entry points, flow, and boundaries an agent must respect, in a few lines | Accurate but a list of directories | Missing, stale, or a file-tree dump *(script warns)* |
| 3 | **Conventions** | Only non-default, actionable rules, each specific | Some generic advice mixed in *(script warns)* | Generic advice only, or contradicts the code |
| 4 | **Gotchas** | Every documented and discoverable gotcha, each with its reason | Present but missing reasons or one known gotcha | None, despite evidence |
| 5 | **Currency** | Matches the code; stale facts from old docs corrected | One stale fact | Several stale facts, or old errors carried forward |
| 6 | **Economy** *(script, partly)* | ≤150 lines, no padding, pointers instead of pasted references | 150–200 lines or some padding *(script warns)* | Over 200 lines *(script errors)* or dominated by filler |
| 7 | **One home per fact** *(script, partly)* | README and AGENTS.md split by reader; links instead of repeats | Some repeated paragraphs *(script warns)* | Large duplicated sections |
| 8 | **README usefulness** | Purpose, quick start, usage, config; a substantive README's voice kept | Purpose and install only | Stub, wrong, or rewritten without cause |

## Reporting

For each criterion give the grade and one line of evidence (file and quote, or the script finding). List gate failures first. For grades below B, give the specific fix.
