# Working in Agent Toolbox

Read `docs/component-model.md` before adding a component. Author portable behavior under `components/` and reference it from `plugin.yaml`; keep host-specific installation and permissions out of component instructions.

## Agent names

Name agents for their role using nouns, not task verbs. For example: `workspace-creator`, `workspace-maintainer`, and `workspace-explorer`. Apply the name consistently to the directory, `agent.md` frontmatter, manifests, and invocation examples. Choose the role name before scaffolding so it is correct in the first draft. Verification is an internal workflow role, distinct from the public exploration role.

Skills and workflows may use action names such as `create-workspace-repo` or `discover-repo-architecture`. Preserve existing published names unless renaming them is part of the requested scope.

## Documentation names

Use `INDEX.md` for a directory's navigation index. Keep `README.md` for actual repository onboarding, `GLOSSARY.md` for definitions, and `GLOSSARY-MAP.md` for navigation across distinct domain glossaries. Preserve established user-owned layouts and repair links when a requested migration changes names.

## Verification

Run `python3 tools/validate.py` for the offline suites; use `--only SUITE` for a focused change. Report live-agent trials separately from deterministic checks. Changes to bundled copies must preserve the synchronization rules in `tools/verify.py`.
