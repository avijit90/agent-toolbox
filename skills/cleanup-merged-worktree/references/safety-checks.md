# Safety checks and mechanics

Let `T` be the target worktree, `B` its branch, `R` the update remote. Every command is `git -C <abs path>`.

## Inventory

`git worktree list --porcelain -z` from a surviving checkout; parse NUL-delimited fields so spaces and unusual paths are preserved. Record each entry: path, HEAD, branch, `bare`, `detached`, `locked`, `prunable`. Then:

- `T` must appear exactly (compare real paths), be neither first/main entry nor bare, have a branch, and not be `locked` or `prunable`. Confirm `--git-dir` differs from `--git-common-dir` inside `T`.
- Main checkout path = first entry; if the entry is `bare`, stop (ambiguous layout).
- `B` is not checked out in another entry. `T` does not contain other worktrees.
- Default branch checkout `D`: the entry whose branch is the live default branch (`refs/heads/<default>`). If that is `T`, or the entry is locked, detached or ambiguous, stop. Apply the idle-state, ownership and writeability checks to `D` too.
- Remote `R`: the remote whose URL matches the PR base repository. Compare the configured `git config --get-all remote.<name>.url` (before any `insteadOf` rewrite; `remote -v` shows the rewritten form) and `branch.<B>.remote`/`pushRemote`. If none or several different repositories, stop.

## Dirtiness and state (each of T, D, and report others)

- `git status --porcelain=v2 --branch --untracked-files=all --ignored=matching`. For both `T` and `D`, any output other than the branch header is an escalation, including untracked and ignored data. Git can overwrite ignored files during a fast-forward, so its normal refusal is not a sufficient safeguard.
- In-progress operation: any of `MERGE_HEAD`, `CHERRY_PICK_HEAD`, `REVERT_HEAD`, `REBASE_HEAD`, `rebase-merge/`, `rebase-apply/`, `sequencer/`, `BISECT_LOG` under `git rev-parse --git-path <name>`; also `index.lock`, `shallow.lock`.
- Submodules: `.gitmodules` or `git submodule status` in `T` showing initialized modules. `worktree remove` refuses these without force: stop.
- Ownership: inspect `T`, `D` when present, and their Git admin directories using the OS's ownership and permission tools (`stat` on POSIX, the equivalent on Windows). Require current-user ownership and writeability; otherwise stop.
- Other worktrees: report dirty/locked/detached ones; never alter them.

## Identity checks

- `git -C T rev-parse HEAD` equals the PR source tip SHA and `refs/heads/B`.
- `git -C T rev-list --count <tip>..B` etc. are not needed once the SHAs equal; if they differ, show `git log --oneline <PR-sha>..<tip>` evidence and stop.
- `B` equals the PR source branch name. A different local name is an escalation.

## Default branch (live)

```
git -C <S> ls-remote --symref <R> HEAD     # "ref: refs/heads/<default>"
git -C <S> fetch --no-tags <R> refs/heads/<default>
F=$(git -C <S> rev-parse 'FETCH_HEAD^{commit}')
L=$(git -C <S> rev-parse refs/heads/<default>)
git -C <S> merge-base --is-ancestor "$L" "$F"     # exit 0 required
```

Missing local default branch: stop (do not create it). If the PR base is the default, require `merge-base --is-ancestor <tip> "$F"`. Otherwise fetch the PR base branch separately, resolve its fetched commit as `P`, and require `merge-base --is-ancestor <tip> "$P"`. Preserve `F` for the default update; the source need not already be on the default when the PR merged into another destination branch. A nonzero ancestry result escalates before updates or removal, even when the forge reports a squash/rebase merge.

## Updating the default

- Immediately recheck the default ref is still `L`, its checkout assignment is unchanged, and any default checkout is still clean and idle. Concurrent changes escalate.
- Checked out in `D` (clean, idle): `git -C D merge --ff-only "$F"`. If `L == F`, record "already current" and skip.
- Not checked out anywhere: `git -C <S> update-ref -m "cleanup-merged-worktree: ff <default>" refs/heads/<default> "$F" "$L"` (the old value makes it compare-and-swap). Do not check anything out.
- Verify `rev-parse refs/heads/<default>` equals `$F` and record before (`$L`) and after.

## Removal

1. Recheck `T` status and `rev-parse HEAD` unchanged.
2. Choose surviving checkout `S` (D or any other registered worktree that is not `T`, not containing `T`). Run `git -C "$S" worktree remove -- "$T"`. Refusal (dirty, locked, submodule) escalates.
3. `git -C "$S" branch -d -- "$B"`. The earlier PR-base ancestry proof is required even if Git would allow deletion based only on an upstream branch. If deletion refuses, report the PR proof, tip and ancestry results. Only the user can authorise `-D` for that exact branch and SHA.
4. Verify with `git worktree list --porcelain` and `git show-ref --verify refs/heads/B` (must fail). Never remove the remote branch.
