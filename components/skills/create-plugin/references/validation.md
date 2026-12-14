# Review checklist

Run the repository's automated checks first; they cover structure. Then review what a script can't judge. Mark each finding **critical** (broken on install or misleading), **major** (works, but unreliable or costly), or **minor**.

## Structure (usually automated)

- [ ] Every component directory has its entry-point file, and its `name` matches the directory.
- [ ] Every `plugin.yaml` reference has the shape `components/<type>/<name>` and resolves.
- [ ] No component content is copied into a plugin directory.
- [ ] Every command's `depends_on` resolves and is mentioned in its body.
- [ ] Every file a component points to exists inside that component.
- [ ] No harness-native tokens in component behavior.
- [ ] The Claude Code plugin was rebuilt after the last source change, and `build.py --check` reports it up to date.
- [ ] Every generated agent and command reaches the files it links to inside the plugin (Claude's validator and one live invocation, when available).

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

## Portability and safety

- [ ] Required capabilities are stated for every hook, coordination skill, and policy.
- [ ] Anything that reaches a live agent goes through a contract, with a fake for tests.
- [ ] Backend failures are never scored as outcomes.
- [ ] Hooks fail safe on malformed input; secrets come from the environment; no untrusted input reaches a shell.

## Evidence

- [ ] Skills with checkable outputs have `evals/evals.json` with objective assertions.
- [ ] Scripts and hooks have deterministic tests, including malformed input.
- [ ] Artifact-producing components have an artifact contract and planted-defect fixtures.
- [ ] The README states what is tested offline and what still needs a live run.
