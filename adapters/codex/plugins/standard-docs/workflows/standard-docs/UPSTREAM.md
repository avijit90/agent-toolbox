# Bundled specialists

[tools.lock](tools.lock) records the GitHub owner, repository, full source commit and entry path for each assignment. Match a row to `upstream/<owner>/<repository>/<entry>`. The [SHA-256 inventory](upstream.sha256) covers the entry files, supporting references and licences. Run `python3 prepare.py` to check the inventory before dispatch. The files are ordinary local data, with no host registration, installer or remote dependency.

| Source | Material included | Licence |
|---|---|---|
| cursor/plugins, pstack by Lauren Tan | Feature-map creation, worked example and maintenance | MIT, in pstack/LICENSE |
| mattpocock/skills | Domain modelling, glossary and ADR formats | MIT |
| addyosmani/agent-skills | Documentation and ADR procedure | MIT |
| EveryInc/compound-engineering-plugin | Repository research analyst | MIT |
| getsentry/skills | Agent instructions, specification and provenance | Apache-2.0 |
| microsoft/hve-core | C4 architecture procedure, modelling guide and Mermaid renderer instructions | MIT, with C4 attribution in THIRD-PARTY-NOTICES |
| garrytan/gstack | Excerpt of document-release, Step 1.5, for coverage and diagram drift | MIT, see NOTICE.md |
| adr/madr | Minimal ADR template | MIT or CC0-1.0 |
| RichardLitt/standard-readme | README specification and its background | MIT |

Each project retains its licence in its own directory. The gstack entry contains the selected coverage section with an added attribution comment. Other included source files are verbatim. Examples and source inventories may mention upstream files outside the selected procedures. The routing table in [the workflow](workflow.md) defines which parts to apply.

To upgrade an entry on a connected maintainer machine, review its new commit, referenced resources and licence. Copy the relevant files, update its lock row and SHA-256 inventory, and rebuild and test the distributions. Ship that new toolbox version to offline installations.
