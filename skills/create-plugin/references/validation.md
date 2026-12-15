# Review checklist

Run the repository's automated checks first; they cover structure. Then review what a script can't judge. Mark each finding **critical** (broken on install or misleading), **major** (works, but unreliable or costly), or **minor**.

## Structure (usually automated)

- [ ] `claude plugin validate . --strict` passes.
- [ ] Every skill folder has `SKILL.md` whose `name` matches the folder.
- [ ] Every path in `plugin.json` or the marketplace entry exists and starts with `./`.
- [ ] In a shared-skills marketplace, no `agents/`, `commands/`, `output-styles/` or `hooks/` folder sits at the repository root.
- [ ] Every skill an agent or command points at ships in the same plugin, and every link uses `${CLAUDE_PLUGIN_ROOT}`.
- [ ] Every file a skill points to exists inside that skill.
- [ ] The version was bumped in every place the repository keeps it, and the changelog has the entry.
- [ ] After installing from the marketplace, `claude plugin details` lists only this plugin's components.

## Triggering

- [ ] Each skill and agent description names concrete requests and situations, not abstract capabilities.
- [ ] Descriptions are distinct from neighboring components; two skills that trigger on the same request are a bug.
- [ ] Descriptions are short enough to justify their always-loaded cost.

## Content

- [ ] Steps are ordered and each has a checkable completion criterion.
- [ ] Branch-specific detail is in `references/` behind a pointer that says when to read it.
- [ ] Each fact has one home; nothing contradicts itself across files.
- [ ] Instructions explain why where it matters, instead of stacking MUSTs.
- [ ] Output formats are specified wherever something downstream consumes them.

## Safety

- [ ] What each hook and coordination skill needs from the host is stated.
- [ ] Any script that reaches a live agent goes through a contract, with a fake for tests.
- [ ] Backend failures are never scored as outcomes.
- [ ] Hooks fail safe on malformed input; secrets come from the environment; no untrusted input reaches a shell.

## Evidence

- [ ] Skills with checkable outputs have `evals/evals.json` with objective assertions.
- [ ] Scripts and hooks have deterministic tests, including malformed input.
- [ ] Artifact-producing components have an artifact contract and planted-defect fixtures.
- [ ] The README states what is tested offline and what still needs a live run.
