#!/usr/bin/env python3
"""Say how much review a change needs, from the files and lines it touches, so nobody picks by hand.

risk.py [--base BRANCH]
none: words or new tests. low: ordinary code. high: money, sign-ins, saved data, permissions, rule-enforcing hooks, or anything that can't be undone.
The answer is a floor: a word list can't know everything, so the agent goes higher when a mistake would cost more than the list knows, and never lower.
(Dec 25, 2026)
"""
import argparse, os, re, subprocess, sys

WORDS = re.compile(r"\.(md|png|jpe?g|webp|svg)$", re.I)
TESTS = re.compile(r"(^|/)test_[^/]+\.py$|[._-](test|spec)\.\w+$|(^|/)(tests|__tests__)/")
AGENT_RULES = re.compile(r"(^|/)(workflows|agents|skills)/.*\.md$|(^|/)(SKILL|CLAUDE|AGENTS|GEMINI|HOW-I-WORK)\.md$")
DANGER_PATH = re.compile(r"(^|/)(deploy|infra|\.github)/|(^|/)(\.env[^/]*|Dockerfile[^/]*)$|(^|/)(check\.sh|settings[^/]*\.json|(hooks|checks|\.githooks)/[^/]+)$|auth(?!or)|log_?in|sign_?in|credential|password|secret|token|keychain|crypt"
                         r"|pay(ment|roll|out|\.|s\.)|billing|checkout|refund|money|receipt|ledger|account|migration|schema|permission", re.I)
DANGER_LINE = re.compile(r"rmtree|\bunlink\(|os\.remove|\brmdir\b|\brm\b['\", ]+-\w*[rf]|\bpush\b.*['\" ](-f\b|--force)|--force\b|\bchmod\b|DELETE FROM|DROP (TABLE|COLUMN)|TRUNCATE|ALTER TABLE|UPDATE \w+ SET"
                         r"|\.delete\(|send_message|smtplib|\.send\(|\.submit\(|\.login\(|password|credential|api[_-]?key|keychain|stripe|PaymentIntent|\bcharge\(|\brefund\(", re.I)
LIMIT = re.compile(r"(never|don.t|do not|not) (loosen|send|post|delete|force|commit|accept|push|publish|share|skip)|ask first|without asking|no need to ask|without a yes|hard limit", re.I)
CHECKS = re.compile(r"guard|risk|leak|secret", re.I)
REVIEW = {"none": "no review: its own check is enough",
          "low": "one review of the diff by a fresh chat (/review where the tool has it)",
          "high": "that same review (/review where the tool has it), then the verifier agent"}


def limits(lines, sign):
    """The sentences that hold a limit, so an edit elsewhere in the same long line does not count."""
    return {part.strip() for line in lines if line.startswith(sign) for part in re.split(r"[.;:]\s", line[1:]) if LIMIT.search(part)}


def one(f, lines):
    if TESTS.search(f):
        cut = [line for line in lines if line.startswith("-")]
        return ("high", f"{f} loses checks on a sensitive place") if cut and (DANGER_PATH.search(f) or any(CHECKS.search(line) for line in cut)) else ("low", f"{f} changes an existing test") if cut else ("none", "")
    if WORDS.search(f):
        if not AGENT_RULES.search(f):
            return "none", ""
        moved = limits(lines, "-") ^ limits(lines, "+")
        return ("high", f"{f} changes a limit agents follow: {min(moved)[:80]}") if moved else ("low", f"{f} is run by agents")
    if DANGER_PATH.search(f):
        return "high", f"{f} is in a sensitive place"
    return next((("high", f"{f} touches `{m.group(0)}`") for line in lines if (m := DANGER_LINE.search(line))), ("low", f"{f} is ordinary code"))


def level(files):
    """files maps each changed path to its changed lines, each starting with + or -. Returns (level, why) for the riskiest file."""
    return max((one(f, lines) for f, lines in sorted(files.items())), key=lambda r: list(REVIEW).index(r[0]), default=("none", ""))


def git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], capture_output=True, text=True, errors="replace", check=True, timeout=60).stdout


def main_branch():
    known = git("for-each-ref", "--format=%(refname:short) %(symref:short)", "refs/remotes/origin").splitlines()
    head = [line.split()[1] for line in known if len(line.split()) == 2]
    return (head + [b for b in ("origin/main", "origin/master") if b + " " in known or b in known] + ["origin/main"])[0]


LINES = ("diff", "--no-renames", "--no-color", "--no-ext-diff", "-U0")


def edits(patch):
    return [line for line in patch.splitlines() if re.match(r"[+-](?![+-]{2} )", line)]


def between(base, head):
    """What a branch changes since it left its base, from commits alone."""
    fork = git("merge-base", base, head).strip()
    return {f: edits(git(*LINES, fork, head, "--", f":(top,literal){f}")) for f in git("diff", "--no-renames", "--name-only", "-z", fork, head).split("\0") if f}


def changed(base):
    os.chdir(git("rev-parse", "--show-toplevel").strip())
    fork = git("merge-base", base, "HEAD").strip()
    files = {f: edits(git(*LINES, fork, "--", f)) for f in git("diff", "--no-renames", "--name-only", "-z", fork).split("\0") if f}
    for f in git("ls-files", "-z", "--others", "--exclude-standard").split("\0"):
        if f:
            with open(f, errors="replace") as h:
                files[f] = ["+" + line for line in h.read().splitlines()]
    return files


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base", help="default: the remote's main branch")
    try:
        found, why = level(changed(p.parse_args().base or main_branch()))
    except (subprocess.SubprocessError, OSError) as e:
        found, why = "high", f"could not read the change ({(getattr(e, 'stderr', None) or str(e)).strip()[:200]})"
    print(f"at least {found}: {why or 'only words or new tests'} -> {REVIEW[found]}")


if __name__ == "__main__":
    sys.exit(main())
