#!/usr/bin/env python3
"""Undo one merged change in one step.

rollback.py COMMIT [--base main]    makes the branch rollback-<commit> with one commit that undoes COMMIT, and prints what goes back and how to ship it
COMMIT is the one that landed on the base branch: the squash or merge commit. After a rebase merge, undo each of its commits, last one first.
It works in a throwaway folder, so your files and branch are left alone. It never overwrites later work: when a later change touched the same lines, it stops and names the files.
It does not push, merge or deploy, and it can't undo what a change did to data. Check that before you ship the change.
"""
import argparse, re, subprocess, sys, tempfile


def git(*args, ok=True):
    r = subprocess.run(["git", *args], capture_output=True, text=True, timeout=120)
    if ok and r.returncode:
        sys.exit(f"rollback: {(r.stderr or r.stdout).strip()[-400:]}")
    return r


def landing(commit, base):
    """Whether this merge is the one that brought a branch into the base, as GitHub and GitLab write it."""
    return bool(re.match(rf"Merge pull request |Merge branch '.*' into '?{re.escape(base)}'?$", git("log", "-1", "--format=%s", commit).stdout.strip()))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("commit")
    p.add_argument("--base", default="main")
    a = p.parse_args()
    git("fetch", "-q", "origin", a.base)
    tip = git("rev-parse", "FETCH_HEAD").stdout.strip()
    sha = git("rev-parse", "--verify", f"{a.commit}^{{commit}}").stdout.strip()
    if git("merge-base", "--is-ancestor", sha, tip, ok=False).returncode:
        sys.exit(f"rollback: {sha[:7]} is not on {a.base}, so there is nothing to undo there")
    branch = f"rollback-{sha[:7]}"
    landed = git("rev-list", "--first-parent", tip).stdout.split()
    since = [c for c in git("rev-list", "--ancestry-path", f"{sha}..{tip}").stdout.split() if c in landed][-1:]
    if sha not in landed and since and landing(since[0], a.base):
        sys.exit(f"rollback: {sha[:7]} is one commit of a merged branch. To undo the whole merge, use the commit that landed it: {since[0][:12]}")
    parents = git("rev-list", "--parents", "-n1", sha).stdout.split()[1:]
    if len(parents) > 1 and not landing(sha, a.base):
        sys.exit(f"rollback: {sha[:7]} may only have brought {a.base} into a branch, and undoing that would remove other people's work. Undo the branch's own commits instead, last one first")
    with tempfile.TemporaryDirectory() as d:
        git("worktree", "add", "-q", "-b", branch, f"{d}/tree", tip)
        r = git("-C", f"{d}/tree", "revert", "--no-edit", *(["-m", "1"] if len(parents) > 1 else []), sha, ok=False)
        clash = git("-C", f"{d}/tree", "diff", "--name-only", "--diff-filter=U").stdout.split()
        back = git("-C", f"{d}/tree", "diff", "--name-only", tip, "HEAD").stdout.split("\n")[:-1]
        git("worktree", "remove", "--force", f"{d}/tree")
        if r.returncode:
            git("branch", "-D", branch)
            sys.exit(f"rollback: a later change touched the same lines in {', '.join(clash)}. Undo that one first, or fix forward" if clash else f"rollback: {(r.stderr or r.stdout).strip()[-400:]}")
    print(f"Branch {branch} undoes {sha[:7]}. These go back to how they were: {', '.join(back)}. Ship it: git push -u origin {branch}, then a pull request with the line \"Live: none, it restores the version that ran before\".")


if __name__ == "__main__":
    main()
