# Running the loop on hosts with fewer capabilities

The core workflow (draft → test → review → improve → repeat) is the same everywhere. What changes is how each step runs, depending on three capabilities: **subagents** (isolated sub-sessions that can run a task in parallel), a **display** (to open the viewer in a browser), and a **writable skill location**. Check which ones the host has before starting, and adapt as below.

## No subagents

- **Running test cases**: run them yourself, one at a time. For each test case, read the skill's SKILL.md, then follow its instructions to accomplish the test prompt. This is less rigorous than independent subagents (you wrote the skill and you're also running it, so you have full context), but it's a useful sanity check, and the human review step compensates.
- **Baselines**: skip them. Just use the skill to complete the task as requested.
- **Benchmarking**: skip the quantitative benchmark. It relies on baseline comparisons, which aren't meaningful without independent runs. Focus on qualitative feedback from the user.
- **Blind comparison**: requires subagents. Skip it.
- **Timing**: there is nothing to capture; leave `timing.json` out.

## No display

- **Reviewing results**: run `eval-viewer/generate_review.py` with `--static <output_path>` to write a standalone HTML file instead of starting a server, then give the user the path to open. Generate the viewer **before** evaluating outputs yourself: the point is to get results in front of the human first.
- **Feedback**: with no running server, the viewer's "Submit All Reviews" button downloads `feedback.json`. Ask the user where it landed (often their downloads folder) and copy it into the workspace for the next iteration.
- **If even a static file can't reach the user**: present results in the conversation instead. For each test case, show the prompt and the output. If the output is a file the user needs to see (like a .docx or .xlsx), save it and say where it is. Ask for feedback inline: "How does this look? Anything you'd change?"
- **Trigger eval review** (`assets/eval_review.html`): write the filled-in file and give the user the path, or show the eval set as a list in the conversation and take edits there.

## No background processes

Run `scripts/run_loop.py` in the foreground and tell the user it will take a while. Everything else is unchanged.

## No agent backend

Description optimization needs the adapter described in `references/backend-contract.md`. Without one, skip that section: write the description by hand using the guidance in SKILL.md, and tell the user that trigger accuracy is unmeasured.

## Updating an installed skill

The user may be asking you to update an existing skill rather than create a new one.

- **Preserve the original name.** Note the skill's directory name and `name` frontmatter field and keep them unchanged. If the installed skill is `research-helper`, the package is `research-helper.skill`, not `research-helper-v2`.
- **Copy to a writable location before editing.** The installed skill path may be read-only. Copy it to a temporary directory, edit there, and package from the copy.
- **If packaging manually, stage in a temporary directory first**, then copy to the output directory; direct writes may fail due to permissions.

## Packaging

`scripts/package_skill.py` needs only Python and a filesystem, so it works on any host. Package only when the user's host installs skills from an archive.
