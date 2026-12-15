#!/usr/bin/env bash
# Build a disposable repository set for cleanup-merged-worktree trials.
# Usage: make-fixture.sh <empty-dir> <scenario>
# default-ahead: local default already has the merge plus an unpushed commit (merge says "up to date").
# default-diverged: local default has a commit the remote lacks while the remote has the merge.
# Scenarios: merge squash dirty-target ignored-target default-ahead default-diverged
#            extra-commit dirty-default locked missing-dir fork-remote
# Prints KEY=VALUE lines (ROOT, MAIN, WT, BRANCH, TIP, PR_SHA, ORIGIN, DEFAULT).
# Writes only inside <dir>; the "server" merge happens in a temporary clone of the bare origin.
set -euo pipefail
root=${1:?empty directory}; sc=${2:?scenario}
[ -z "$(ls -A "$root" 2>/dev/null)" ] || { echo "directory not empty" >&2; exit 2; }
root=$(cd "$root" && pwd -P)
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.test GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.test
g() { git -c init.defaultBranch=trunk -c protocol.file.allow=always "$@"; }
origin=$root/origin.git; main=$root/main; wt=$root/wt-feature; branch=feature/x
g init -q --bare "$origin"; git -C "$origin" symbolic-ref HEAD refs/heads/trunk
g clone -q "$origin" "$main" 2>/dev/null
echo base >"$main/a.txt"; echo '*.log' >"$main/.gitignore"
git -C "$main" add -A; git -C "$main" commit -qm base; git -C "$main" push -q origin trunk
git -C "$main" worktree add -q -b "$branch" "$wt"
echo feat >"$wt/f.txt"; git -C "$wt" add f.txt; git -C "$wt" commit -qm feat
git -C "$wt" push -q -u origin "$branch"
tip=$(git -C "$wt" rev-parse HEAD)
srv=$root/server-tmp; g clone -q "$origin" "$srv" 2>/dev/null
if [ "$sc" = squash ]; then
  git -C "$srv" merge -q --squash "origin/$branch"; git -C "$srv" commit -qm "squash feat (#1)"
else
  git -C "$srv" merge -q --no-ff -m "merge feat (#1)" "origin/$branch"
fi
git -C "$srv" push -q origin trunk
mv "$srv" "$root/server-tmp.done"   # kept inside the fixture dir; delete the whole fixture dir when finished
# Present origin as https://github.com/example/repo while Git still fetches from the local bare repo.
git -C "$main" config "url.$origin.insteadOf" https://github.com/example/repo.git
git -C "$main" remote set-url origin https://github.com/example/repo.git
case $sc in
  dirty-target) echo wip >>"$wt/f.txt" ;;
  ignored-target) echo secret >"$wt/keep.log" ;;
  extra-commit) echo more >"$wt/g.txt"; git -C "$wt" add g.txt; git -C "$wt" commit -qm extra ;;
  default-ahead) git -C "$main" pull -q --ff-only origin trunk; echo local >"$main/l.txt"; git -C "$main" add l.txt; git -C "$main" commit -qm local-only ;;
  default-diverged) echo local >"$main/d.txt"; git -C "$main" add d.txt; git -C "$main" commit -qm local-diverged ;;
  dirty-default) echo wip >>"$main/a.txt" ;;
  locked) git -C "$main" worktree lock "$wt" ;;
  missing-dir) mv "$wt" "$root/wt-feature.gone" ;;
  fork-remote) git -C "$main" remote set-url origin https://github.com/other/repo.git ;;
  merge|squash) ;;
  *) echo "unknown scenario" >&2; exit 2 ;;
esac
printf 'ROOT=%s\nMAIN=%s\nWT=%s\nBRANCH=%s\nTIP=%s\nPR_SHA=%s\nORIGIN=%s\nDEFAULT=trunk\n' "$root" "$main" "$wt" "$branch" "$tip" "$tip" "$origin"
