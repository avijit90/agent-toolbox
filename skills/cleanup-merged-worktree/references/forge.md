# Forge CLI discovery and PR proof

Use read-only commands only. Record the exact commands you ran and what they printed.

## GitHub

Selected when the PR URL host is a GitHub host (including Enterprise).

```
gh --version
gh auth status --hostname <host>
gh pr view <url-or-number> --repo <host/owner/repo> --json number,state,mergedAt,mergeCommit,baseRefName,headRefName,headRefOid,isCrossRepository,headRepository,headRepositoryOwner,baseRefOid,url
gh repo view <host/owner/repo> --json nameWithOwner,defaultBranchRef,url
```

Require `state` MERGED (non-null `mergedAt`), `url` equal to the given PR, and `headRefOid` as the source tip. For a fork PR (`isCrossRepository` true) the source repository is the fork: continue only if the local remote for updates is the base repository and the local branch tip equals `headRefOid`. A failing `gh`, missing login, or network error escalates; do not fall back to the API by hand.

## Bitbucket

The Bitbucket CLI is the user's installed one and its implementation is not known in advance. Discover it; do not assume a name or package.

1. Look for what the user, the project instructions, or the environment point to. Otherwise inspect the PATH for plausible Bitbucket tools. Confirm identity from the tool's own `--version`/`--help` output (it must state that it targets Bitbucket). Zero candidates, several equally plausible ones, or an unidentifiable one: escalate and ask which to use.
2. Read its help (including the pull-request subcommand help) to find a read-only way to view one PR and a repository. Use only commands the help describes as reading. Do not use create/merge/approve/decline/delete commands or write-capable API passthrough.
3. Run a real PR read. It must yield, or let you read via further read-only commands: PR state merged, source repository and branch, source tip commit, destination repository and branch, and (if available) the merge commit. Also obtain the repository's default (main) branch the same way if offered.
4. If the help is unclear, the command fails, authentication is missing, or a required field cannot be obtained, escalate before local mutations. Never substitute curl/HTTP, tokens read from config, or a different guessed tool, and never claim a verification that was not run.

The PR URL (workspace/repo/number) fixes identity; compare it with the local remote URL after normalising scheme, `.git`, and user info.
