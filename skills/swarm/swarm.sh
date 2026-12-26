#!/usr/bin/env bash
set -euo pipefail
die() { echo "swarm: $*" >&2; exit 2; }
usage="Git side of a swarm, for any harness (Claude Code, Codex, Cursor, a shell): every agent starts from the same
commit on its own branch and worktree; the lead merges them back one at a time into one integration branch.
  swarm.sh start  <task> <agent>...    base = current HEAD; prints one worktree path per agent
  swarm.sh status <task>               commits and files per agent; warns when two agents touch one file
  swarm.sh merge  <task> [test cmd]    merge each agent branch into swarm/<task>, test after each;
                                       a branch that conflicts or fails the test is skipped (exit 1)
  swarm.sh clean  <task>               remove worktrees and agent branches (swarm-<task>/<agent>); keeps swarm/<task>.
                                       Refuses while any work is unmerged; add --discard to drop that work"
[ $# -ge 2 ] || die "$usage"
cmd=$1 task=$2; shift 2
[[ $task =~ ^[A-Za-z0-9._-]+$ ]] || die "task name: letters, digits, . _ - only"
top=$(git rev-parse --show-toplevel 2>/dev/null) || die "not in a git repo"
common=$(cd "$top" && git rev-parse --path-format=absolute --git-common-dir)
basefile="$common/swarm-$task.base"
root="$(dirname "$top")/$(basename "$top")-swarm-$task"
agents() { git -C "$top" for-each-ref --format='%(refname:strip=3)' "refs/heads/swarm-$task/"; }

case $cmd in
start)
  [ $# -ge 1 ] || die "name at least one agent"
  [ -e "$basefile" ] && die "swarm '$task' already started (swarm.sh clean $task first)"
  [ -z "$(git -C "$top" status --porcelain)" ] || die "commit or stash your changes first: every agent must start from the same commit"
  base=$(git -C "$top" rev-parse HEAD)
  git -C "$top" branch "swarm/$task" "$base"
  for a in "$@"; do
    [[ $a =~ ^[A-Za-z0-9._-]+$ ]] || die "agent name '$a': letters, digits, . _ - only"
    git -C "$top" worktree add -q -b "swarm-$task/$a" "$root/$a" "$base"
    echo "$a	$root/$a"
  done
  echo "$base" > "$basefile"
  echo "base $base on swarm/$task" ;;
status)
  base=$(cat "$basefile" 2>/dev/null) || die "no swarm '$task'"
  for a in $(agents); do
    n=$(git -C "$top" rev-list --count "$base..swarm-$task/$a")
    dirty=$( [ -d "$root/$a" ] && git -C "$root/$a" status --porcelain | wc -l | tr -d ' ' || echo 0)
    echo "$a: $n commits, $dirty uncommitted"
    git -C "$top" diff --name-only "$base" "swarm-$task/$a" | sed "s|^|  |"
  done
  for a in $(agents); do git -C "$top" diff --name-only "$base" "swarm-$task/$a"; done | sort | uniq -d | sed 's/^/OVERLAP (two agents changed it): /' ;;
merge)
  base=$(cat "$basefile" 2>/dev/null) || die "no swarm '$task'"
  test_cmd=${1:-}
  m="$root/_merge"
  [ -d "$m" ] || git -C "$top" worktree add -q "$m" "swarm/$task"
  skipped=0
  for a in $(agents); do
    if [ -d "$root/$a" ] && [ -n "$(git -C "$root/$a" status --porcelain --untracked-files=no)" ]; then
      echo "SKIP $a: uncommitted changes to tracked files in its worktree"; skipped=1; continue; fi
    [ -d "$root/$a" ] && u=$(git -C "$root/$a" ls-files --others --exclude-standard --directory | tr '\n' ' ') && [ -n "$u" ] && echo "NOTE $a: untracked, not merged: $u"
    if [ "$(git -C "$top" rev-list --count "$base..swarm-$task/$a")" = 0 ]; then echo "SKIP $a: no commits"; continue; fi
    if git -C "$m" merge-base --is-ancestor "swarm-$task/$a" HEAD; then echo "ALREADY $a"; continue; fi
    pre=$(git -C "$m" rev-parse HEAD)
    if ! git -C "$m" -c user.name="${GIT_AUTHOR_NAME:-swarm}" -c user.email="${GIT_AUTHOR_EMAIL:-swarm@localhost}" \
        merge -q --no-ff --no-edit -m "swarm $task: merge $a" "swarm-$task/$a" >/dev/null 2>&1; then
      echo "SKIP $a: conflicts with $(git -C "$m" diff --name-only --diff-filter=U | tr '\n' ' ')"
      git -C "$m" merge --abort; skipped=1; continue; fi
    if [ -n "$test_cmd" ] && ! (cd "$m" && bash -c "$test_cmd") >/dev/null 2>&1; then
      echo "SKIP $a: test failed after merge"; git -C "$m" reset -q --hard "$pre"; skipped=1; continue; fi
    echo "MERGED $a"
  done
  echo "swarm/$task is $(git -C "$top" rev-list --count "$base..swarm/$task") commits ahead of base; review: git diff $base swarm/$task"
  exit $skipped ;;
clean)
  if [ "${1:-}" != --discard ]; then
    into=HEAD; git -C "$top" rev-parse -q --verify "swarm/$task" >/dev/null && into="swarm/$task"
    into=$(git -C "$top" rev-parse "$into")
    for d in "$root"/*; do
      if [ -d "$d" ] && [ -n "$(git -C "$d" status --porcelain --untracked-files=normal)" ]; then die "$d has uncommitted or untracked files: commit them, or clean $task --discard"; fi
      if [ -d "$d" ] && ! git -C "$d" merge-base --is-ancestor HEAD "$into"; then die "$d has commits that are not merged: merge them, or clean $task --discard"; fi
    done
    for a in $(agents); do
      git -C "$top" merge-base --is-ancestor "swarm-$task/$a" "$into" || die "$a has commits that are not merged: merge them, or clean $task --discard"
    done
  fi
  for d in "$root"/*; do [ -d "$d" ] && git -C "$top" worktree remove --force "$d"; done
  for a in $(agents); do git -C "$top" branch -q -D "swarm-$task/$a"; done
  rmdir "$root" 2>/dev/null || true
  rm -f "$basefile"
  echo "cleaned; swarm/$task kept" ;;
*) die "unknown command $cmd" ;;
esac
