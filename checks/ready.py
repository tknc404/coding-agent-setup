#!/usr/bin/env python3
"""May this pull request merge? Run it right before merging. Exit 0 and the commit to merge, or 1 and every reason not to.

ready.py N    run inside the repo; needs the gh command, signed in
Never ready: while CI is red, running, skipped or missing; when it is a draft or closed; while the branch trails its base; when a change risk.py calls high has no reviewer's sign-off on this exact commit; without one line that says whether the change has run for real.
The pull request's text holds the two lines:
Reviewed: <full commit id the verifier read>    only for a high-risk change
Live: proven, <what ran where it is used, and what it showed>  |  Live: due YYYY-MM-DD, <how to check it>  |  Live: none, <why nothing runs>
It knows only what the text claims about reviews and live checks: it stops forgetting, not lying.
"""
import json, os, re, subprocess, sys
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import risk

GREEN = {"success", "neutral", "skipped"}
LIVE = re.compile(r"^Live: (proven|none|due (\d{4}-\d\d-\d\d)), +(\S.{9,})$", re.M)
REVIEWED = re.compile(r"^Reviewed: ([0-9a-f]{40})\s*$", re.M)
ONLY_TESTED = re.compile(r"\b(all|unit) tests\b|\btests? (all )?pass|\btest suite\b|\bCI\b|check\.sh", re.I)
MOST = timedelta(days=31)


def live_problem(body, today):
    found = LIVE.findall(body)
    if len(found) != 1:
        return "the text needs exactly one Live line: proven, due YYYY-MM-DD, or none, each with a reason"
    state, by, what = found[0]
    if re.search(r"<[a-z]", what):
        return "the Live line still holds the template"
    if state == "proven" and ONLY_TESTED.search(what):
        return "Live: proven names only tests. Say what ran where it is used and what it showed, or give a due date"
    if by:
        try:
            when = date.fromisoformat(by)
        except ValueError:
            return f"{by} is not a real date"
        if not today <= when <= today + MOST:
            return f"Live: due {by} must fall within {MOST.days} days from today"
    return None


def problems(pr, runs, status, behind, level, today):
    body = (pr["body"] or "").replace("\r", "")
    waiting = [r["name"] for r in runs if r["status"] != "completed"]
    red = [r["name"] for r in runs if r["status"] == "completed" and r["conclusion"] not in GREEN]
    passed = status == "success" or any(r["conclusion"] == "success" for r in runs)
    found = [] if pr["state"] == "open" and not pr["draft"] else ["it is a draft, or already closed"]
    found += [] if waiting or red or passed else ["CI has not passed on this commit: nothing ran, or everything was skipped"]
    found += [f"an older-style CI status is {status}"] if status not in ("success", "none") else []
    found += [f"CI is still running: {', '.join(waiting)}"] if waiting else []
    found += [f"CI is red: {', '.join(red)}. Fix the cause"] if red else []
    found += [f"the branch is {behind} commits behind its base: merge the base in and wait for green"] if behind else []
    if level == "high" and pr["head"]["sha"] not in REVIEWED.findall(body):
        found.append(f"this is a high-risk change, and no reviewer has read this version. Have the verifier read {pr['head']['sha']}, fix what it reproduces, then add its Reviewed line")
    live = live_problem(body, today)
    return found + ([live] if live else [])


def gh(path):
    r = subprocess.run(["gh", "api", f"repos/{{owner}}/{{repo}}/{path}"], capture_output=True, text=True, timeout=30)
    if r.returncode:
        sys.exit(f"could not ask GitHub, so not ready: {(r.stderr or r.stdout).strip()[:300]}")
    return json.loads(r.stdout)


def main(n):
    pr = gh(f"pulls/{n}")
    sha, base = pr["head"]["sha"], pr["base"]["ref"]
    behind = gh(f"compare/{base}...{sha}")["behind_by"]
    for ref in (f"pull/{n}/head", base):
        subprocess.run(["git", "fetch", "-q", "origin", ref], check=True, timeout=120)
    level, _ = risk.level(risk.between("FETCH_HEAD", sha))
    runs, page = [], 1
    while more := gh(f"commits/{sha}/check-runs?per_page=100&page={page}")["check_runs"]:
        runs, page = runs + more, page + 1
    status = gh(f"commits/{sha}/status")
    found = problems(pr, runs, status["state"] if status["total_count"] else "none", behind, level, date.today())
    print("\n".join(f"not ready: {p}" for p in found) or f"ready: merge exactly {sha}")
    return 1 if found else 0


if __name__ == "__main__":
    if len(sys.argv) != 2 or not sys.argv[1].isdigit():
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
