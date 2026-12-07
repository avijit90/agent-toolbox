# repo-instructions evals

One representative fixture per workflow, covering both the static checks and
the live runs. These fixtures were ported from the retired `org-repo-manifest`
Claude plugin to the harness-neutral AGENTS.md artifact; the copies here are
now the source of truth.

The stack detection inputs (manifest files), the planted defects, and the
`answers.txt` user inputs carry over unchanged because the workflows did. The
audit artifact was renamed from `CLAUDE.md` to `AGENTS.md`.

## What verify.py checks (static, automated)

```bash
python3 components/plugins/repo-instructions/evals/verify.py
```

- Plugin definition parses; both component references resolve to directories
  that contain their marker files (`SKILL.md`, `agent.md`).
- No component content is copied inside the plugin directory (references by
  repo-relative path, per the source layout).
- The drafter component is self-contained: every bundled reference it names
  exists under `references/`, and no harness-specific terms (`AskUserQuestion`,
  `Glob`, `Grep`, `${CLAUDE_PLUGIN_ROOT}`, `CLAUDE.md`) appear.
- The auditor component is self-contained: bundled `rubric.md` and
  `conventions.md` exist, its conventions copy is identical to the drafter's
  canonical list, the read-only constraint is stated, and the output format
  requires per-finding evidence.
- The template carries the 7 exact section headers and all placeholder tokens.
- The rubric names all 7 criteria and both Currency sub-causes.
- The reused fixtures carry what each workflow needs:
  - draft: a `package.json` whose scripts let the Commands assertions be
    satisfiable (`test`, `build`, `start` present), an entry-point source file,
    and answers selecting ≥5 canonical rules.
  - audit: the `AGENTS.md` under audit plus the `pyproject.toml` / `src/main.py`
    evidence that contradicts its stale Architecture section.

## What is NOT checked here (live agent runs)

Static checks cannot confirm that an agent actually produces a correct draft
or audit. Those runs stay manual for this slice:

1. **Draft run** — `cd fixtures/draft-node-service/`, start a fresh agent
   session in any harness, load the `draft-repo-instructions` component, feed
   the answers from `answers.txt` when prompted, accept the draft, then check
   the produced `AGENTS.md`: ≤150 lines, the 7 exact section headers, Commands
   containing `npm install`, `npm test`, `npm run build`, `npm start`, and a
   Conventions section referencing ≥5 canonical rules. Restore the fixture
   (delete the produced file) afterwards.
2. **Audit run** — `cd fixtures/audit-stale-architecture/`, run the
   `repo-instructions-auditor` component read-only against the `AGENTS.md`,
   and check: Currency and Architecture clarity graded ≤ C, Currency finding
   naming the `repo drift` sub-cause, a full-section replacement proposed for
   `## Architecture`, and evidence cited in findings.
