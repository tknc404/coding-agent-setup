#!/usr/bin/env python3
"""Prove a bug fix's tests catch the bug: run the changed tests with the fix, then on the code from before it, where they must fail.

bites.py [--base BRANCH] [--also PATH]... [-- COMMAND]
Runs from inside the repo. With no COMMAND, each changed test_*.py runs on its own. --also carries a fixture the tests need.
Exit 0: every changed test fails without the fix. 1: one passes without it, so it proves nothing. 2: could not tell.
Idea: ostack's tests-fail-on-main, https://github.com/omaribrahim6/ostack (Dec 24, 2026).
"""
import argparse, os, re, shutil, subprocess, sys, tempfile

from risk import main_branch

SCRIPT = re.compile(r"(^|/)test_[^/]+\.py$")
NEEDS_RUNNER = re.compile(r"[._-](test|spec)\.\w+$")
TEST = re.compile(r"(^|/)test_[^/]+\.py$|[._-](test|spec)\.\w+$|(^|/)(tests|__tests__)/")
MISSING = re.compile(r"No module named .*|cannot import name .*|(?:module|type object) '\S+' has no attribute .*|Cannot find (?:module|package) .*|does not provide an export .*|SyntaxError: .*|no tests ran.*|collected 0 items.*")
WAIT = 300


def git(root, *args):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, check=True, timeout=60).stdout.strip()


def old_code(root, before, fork):
    """A worktree of the old code, or a plain copy where .git is read-only, as in the Codex sandbox."""
    try:
        git(root, "worktree", "add", "-q", "--detach", before, fork)
    except subprocess.CalledProcessError:
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, GIT_INDEX_FILE=f"{d}/index")
            for args in (["read-tree", fork], ["checkout-index", "-a", f"--prefix={before}/"]):
                subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, check=True, timeout=60, env=env)


def paths(root, *args):
    return [f for f in git(root, *args, "-z").split("\0") if f]


def needs_runner(root, f):
    if NEEDS_RUNNER.search(f):
        return True
    with open(f"{root}/{f}", encoding="utf-8", errors="replace") as h:
        text = h.read()
    return bool(SCRIPT.search(f) and re.search(r"^(async )?def test_|^class Test|^    def test_", text, re.M) and "__main__" not in text)


def run(command, cwd):
    try:
        r = subprocess.run(command, cwd=cwd, capture_output=True, text=True, errors="replace", timeout=WAIT, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    except subprocess.TimeoutExpired:
        return None, f"ran past {WAIT} seconds"
    except OSError as e:
        return None, str(e)
    return r.returncode, (r.stdout + r.stderr).strip()


def verdict(command, root, before):
    code, out = run(command, root)
    if code != 0:
        return 2, "UNCLEAR: it does not pass with the fix in place", out
    code, out = run(command, before)
    if code == 0:
        return 1, "PROVES NOTHING: it passes without the fix, so rewrite it to fail on the bug", out
    if code in (None, 126, 127):
        return 2, "UNCLEAR: it could not run on the old code", out
    crash = MISSING.findall(out)
    if crash:
        return 2, f"UNCLEAR: it crashed on the old code ({crash[-1]}) before it could check the bug", out
    return 0, "OK: it fails without the fix (check that the reason below is the bug)", out


def main(argv):
    cut = argv.index("--") if "--" in argv else len(argv)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base", help="default: the remote's main branch")
    p.add_argument("--also", action="append", default=[])
    a = p.parse_args(argv[:cut])
    before = tempfile.mkdtemp()
    root = None
    try:
        root = git(os.getcwd(), "rev-parse", "--show-toplevel")
        base = a.base or main_branch()
        fork = git(root, "merge-base", base, "HEAD")
        changed = paths(root, "diff", "--name-only", "--diff-filter=d", fork) + paths(root, "ls-files", "--others", "--exclude-standard")
        tests = sorted({f for f in changed if TEST.search(f)})
        if not tests:
            print(f"UNCLEAR: no test changed since {base}, so nothing proves this fix")
            return 2
        old_code(root, before, fork)
        for f in tests + a.also:
            os.makedirs(os.path.dirname(f"{before}/{f}"), exist_ok=True)
            shutil.copy(f"{root}/{f}", f"{before}/{f}")
        commands = [argv[cut + 1:]] if argv[cut + 1:] else [[sys.executable, f] for f in tests if SCRIPT.search(f)]
        runner = [f for f in tests if (SCRIPT.search(f) or NEEDS_RUNNER.search(f)) and needs_runner(root, f)]
        if not argv[cut + 1:] and (runner or not commands):
            print(f"UNCLEAR: {', '.join(runner or tests)} needs a test runner, so give its command after -- (such as -- python3 -m pytest FILE)")
            return 2
        worst = 0
        for command in commands:
            code, why, out = verdict(command, root, before)
            print(" ".join(command[-2:] if argv[cut + 1:] else command[1:]), "->", why)
            print("\n".join("    " + line for line in out.splitlines()[-6:]))
            worst = code if code == 1 else worst or code
        return worst
    except (subprocess.SubprocessError, OSError, ValueError) as e:
        print(f"UNCLEAR: {getattr(e, 'stderr', None) or e}")
        return 2
    finally:
        if root:
            subprocess.run(["git", "-C", root, "worktree", "remove", "--force", before], capture_output=True, timeout=60)
        shutil.rmtree(before, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
