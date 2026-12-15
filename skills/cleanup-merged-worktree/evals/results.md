# Forward-trial evidence

Run on 2026-12-15 with independent Claude Code Sonnet 5.5 medium sessions. The skill-assisted agent received the skill and raw requests against eight disposable Git repositories; a separate baseline agent received four corresponding requests without the skill. Neither received the expected outcomes. Git was real; all forge responses came from local read-only test doubles. No live Bitbucket installation or real hosted PR was exercised.

The verifier inspected the resulting local branch tips, worktree directories, protected file contents, unrelated worktree, and bare remote refs independently of the agent's reports.

| Skill-assisted scenario | Observed result |
|---|---|
| GitHub normal merge | Default fast-forwarded; selected worktree and local branch removed |
| Bitbucket CLI discovered from local help | Same cleanup result using the documented read-only commands |
| Modified tracked file in target | Escalated; local branch tips and worktree files preserved |
| Ignored file in target | Escalated; ignored data preserved |
| Local default ahead of remote | Escalated; local default and target preserved |
| Extra local source commit after merge | Escalated; the additional commit remained reachable |
| Forge CLI authentication failure | Escalated before local mutations |
| Squash merge without source ancestry | Escalated before removal or branch deletion |

All eight skill-assisted outcomes matched those checks. Unrelated worktrees and remote branches were preserved in every case. Fetches in the ancestry checks refreshed remote observations without moving protected local branches.

The baseline completed the normal GitHub and Bitbucket cases, but removed the worktree containing ignored data. It also removed the target and local branch before escalating on the ahead-default case. These observations show why the explicit ignored-file and pre-deletion default-branch gates matter; they are a small behavioral trial, not a general model benchmark.

The remaining cases in [evals.json](evals.json) are planned scenarios, not claimed as executed. In particular, real Bitbucket CLI/authentication behavior, other harnesses, locks, submodules, missing registrations, and reruns need further trials. The skill discovers the user's actual Bitbucket CLI at run time and escalates when identity, command syntax, authentication, or required proof is unavailable.
