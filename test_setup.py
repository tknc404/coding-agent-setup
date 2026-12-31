#!/usr/bin/env python3
"""Runs the real scripts on throwaway folders and repos. Prints one line per check; exits 1 if any fails."""
import hashlib, datetime, glob, json, os, re, shutil, subprocess, sys, tempfile, tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
failed = 0
sys.path.insert(0, f"{HERE}/checks")
sys.dont_write_bytecode = True
import no_comments, ready, risk


def t(name, got, want):
    global failed
    failed += got != want
    print(f"{'ok  ' if got == want else 'FAIL'} {name}" + ("" if got == want else f"\n     got  {got!r}\n     want {want!r}"))


def run(*command, cwd=None, given=None, **env):
    return subprocess.run(command, cwd=cwd, input=given, capture_output=True, text=True, timeout=120, env=dict(os.environ, **env))


def put(folder, files):
    for name, text in files.items():
        os.makedirs(os.path.dirname(f"{folder}/{name}") or folder, exist_ok=True)
        with open(f"{folder}/{name}", "w", encoding="utf-8") as f:
            f.write(text)
    return folder


def git(folder, *args):
    return run("git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "init.defaultBranch=main", *args, cwd=folder)


def repo(files):
    d = put(tempfile.mkdtemp(), files)
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "start"]):
        git(d, *args)
    return d


def comment(patch):
    r = run(PY, f"{HERE}/checks/no_comments.py", given=json.dumps({"tool_name": "apply_patch", "tool_input": {"command": patch}}))
    return "block" if r.stdout and json.loads(r.stdout)["decision"] == "block" else "pass" if r.returncode == 0 else r.stderr


PATCH = "*** Begin Patch\n*** Update File: a.py\n@@\n x = 1\n{}\n*** End Patch\n"
t("no_comments: an uncited comment in a Codex patch is sent back", comment(PATCH.format("+y = 2  # set y")), "block")
t("no_comments: a comment with a link or a date passes", [comment(PATCH.format(x)) for x in ("+y = 2  # https://example.com/why", "+y = 2  # agreed (Dec 15, 2026)")], ["pass"] * 2)
t("no_comments: a comment the patch only moves or removes passes", [comment(PATCH.format(x)) for x in ("-# old\n+z = 1\n+# old", "-# old")], ["pass"] * 2)
t("no_comments: each file in a patch is judged by its own type", [comment("*** Begin Patch\n*** Add File: " + x + "\n*** End Patch") for x in ("n.md\n+# Title", "a.js\n+// why", "AGENTS.md\n+- NEVER push.")], ["pass", "block", "block"])



def gemini(tool, **given):
    r = run(PY, f"{HERE}/checks/no_comments.py", given=json.dumps({"hook_event_name": "AfterTool", "tool_name": tool, "tool_input": {"file_path": "/x/a.py", **given}}))
    return json.loads(r.stdout)["decision"] if r.stdout else "pass"


t("no_comments: Gemini CLI's edits are judged the same way", [gemini("write_file", content="x = 1  # why"), gemini("replace", old_string="x = 1", new_string="x = 1  # why"), gemini("replace", old_string="x = 1", new_string="x = 2")], ["block", "block", "pass"])

def honest(sid, *events):
    said = [run(PY, f"{HERE}/checks/honest.py", given=json.dumps({"session_id": sid, **e}), HOME=MARKS, USERPROFILE=MARKS).stdout for e in events]
    return [json.loads(x)["decision"] if x else "" for x in said]


MARKS = tempfile.mkdtemp()
EDIT, STOP = {"hook_event_name": "PostToolUse", "tool_name": "apply_patch"}, {"hook_event_name": "Stop", "last_assistant_message": "All done."}
t("honest: a report after an edit with no Checked line is sent back once, then let go", honest("a", EDIT, STOP, dict(STOP, stop_hook_active=True), STOP), ["", "block", "", ""])
t("honest: silent when nothing was edited, or the reply says what was checked", honest("b", STOP, EDIT, dict(STOP, last_assistant_message="Checked: tests pass."), EDIT, dict(STOP, last_assistant_message="Not verified: no login.")), [""] * 5)
t("honest: a read, or an edit from an interrupted turn, asks for nothing", honest("f", {"hook_event_name": "AfterTool", "tool_name": "read_file"}, STOP, EDIT, {"hook_event_name": "UserPromptSubmit"}, STOP), [""] * 5)
t("honest: `Not checked:` alone is not enough", [honest("g", EDIT, dict(STOP, last_assistant_message=x))[1] for x in ("Not checked: the login.", "Done. **Not** checked: it.", "Not yet checked: it.", "Done. **Checked:** all.")], ["block"] * 3 + [""])
t("honest: one session's edit never stops another", honest("c", EDIT) + honest("d", STOP), ["", ""])
t("honest: Gemini CLI's events work the same way", honest("e", {"hook_event_name": "AfterTool", "tool_name": "replace"}, {"hook_event_name": "AfterAgent", "prompt_response": "Done."}), ["", "block"])


def shaped(prompt):
    return bool(run(PY, f"{HERE}/checks/shape.py", given=json.dumps({"prompt": prompt})).stdout)


t("shape: only a long message in the user's own words gets the reminder", [shaped(x) for x in ("fix it " * 30, "fix it", "", "$sharpen " + "fix it " * 30, "why?\n```\n" + "log line " * 60 + "\n```")], [True, False, False, False, False])

with open(f"{HERE}/skills/sharpen/SKILL.md", encoding="utf-8") as f:
    board = f.read()
t("sharpen: the Board keeps every line rule 1 names", [x for x in ("Goal", "Done when", "Words", "Never", "Shape", "References", "Rollback", "Mode") if f"- {x}:" not in board], [])


def heard(script, prompt, **env):
    r = run(PY, f"{HERE}/{script}", given=json.dumps({"hook_event_name": "BeforeAgent", "prompt": prompt}), **env)
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""


t("shape: a short ask to build gets the expert words, and a command, a paste or a question does not", ["expert words" in heard("checks/shape.py", x) for x in ("make search faster", "we need to include charts more", "$sharpen build it", "why?\n```\nbuild it\n```", "did it make sense?")], [True, True, False, False, False])
t("shape: Gemini CLI gets the reminder as JSON, and nothing for a short message", ["Heard:" in heard("checks/shape.py", "fix it " * 30), heard("checks/shape.py", "fix it")], [True, ""])


def size(*changes):
    return [risk.level({f: [line]})[0] for f, line in changes]


t("risk: words and new tests need no review", size(("README.md", "+never delete"), ("test_a.py", "+os.remove(x)")), ["none"] * 2)
t("risk: ordinary code and agent instructions get the small review", size(("a.py", "+x = 1"), ("skills/vault/SKILL.md", "+step"), ("requirements.txt", "+x==9")), ["low"] * 3)
t("risk: sensitive places and lines get the full review", size(("src/oauth.py", "+x"), ("db/schema.sql", "+x"), ("check.sh", "+x"), ("a.py", "+shutil.rmtree(d)"), ("a.py", "+DROP TABLE t"), ("AGENTS.md", "-Never send mail.")), ["high"] * 6)
t("risk: a change it cannot read counts as high", run(PY, f"{HERE}/checks/risk.py", cwd=tempfile.mkdtemp()).stdout.split(":")[0], "at least high")


def bites(test):
    d = repo({"m.py": "def half(n): return n // 2\n"})
    git(d, "checkout", "-qb", "fix")
    put(d, {"m.py": "def half(n): return n / 2\n", **({"test_m.py": test} if test else {})})
    return run(PY, f"{HERE}/checks/bites.py", "--base", "main", cwd=d).returncode


t("bites: tells a test that catches the bug from one that proves nothing and from none", [bites(x) for x in ("import m\nassert m.half(3) == 1.5\n", "import m\nassert m.half(4) == 2\n", None)], [0, 1, 2])


def budget(files, home=None, extra=()):
    r = run(PY, f"{HERE}/checks/context_budget.py", *extra, "--home", put(tempfile.mkdtemp(), home or {}), put(tempfile.mkdtemp(), files), HOME=tempfile.mkdtemp())
    return r.returncode, [line[:15] for line in r.stdout.splitlines() if line.startswith(("FAIL", "WARN"))]


LONG = "Every helper report ends with one line that says what was checked and what was not checked at all."
t("context_budget: a small map passes; none, too long or over Codex's byte limit fails", [budget(x)[0] for x in ({"AGENTS.md": "# Map\n"}, {}, {"AGENTS.md": "word " * 5000}, {"AGENTS.md": "x" * 33000})], [0, 1, 1, 1])
t("context_budget: a sentence in both files fails, and the override file is the one counted", [budget({"AGENTS.md": LONG}, {"AGENTS.md": LONG})[0], budget({"AGENTS.md": "word " * 5000, "AGENTS.override.md": "# Map"})[0]], [1, 0])
t("context_budget: another tool's instruction file is measured by its name", [budget({"GEMINI.md": "word " * 5000}, extra=x)[0] for x in (("--file", "GEMINI.md"), ("--file", "GEMINI.md", "--budget", "6000"))] + [budget({"GEMINI.md": "word " * 5000, "AGENTS.override.md": "# Map"}, extra=("--file", "GEMINI.md"))[0], budget({"AGENTS.md": "# Map"}, extra=("--file", "GEMINI.md"))[0], budget({"GEMINI.md": "x" * 33000}, extra=("--file", "GEMINI.md"))[0]], [1, 0, 1, 1, 0])
t("context_budget: warns about a dead path and an unmapped code folder", budget({"AGENTS.md": "See `app/gone.py`.", "lib/a.py": "", "lib/b.py": "", "lib/c.py": ""}), (0, ["WARN dead path ", "WARN too little"]))


def push(check, commit=True):
    d = repo({"a": "x"} | ({"check.sh": check} if check and commit else {}))
    if check and not commit:
        put(d, {"check.sh": check})
    there = tempfile.mkdtemp()
    git(there, "init", "-q", "--bare")
    r = git(d, "-c", f"core.hooksPath={HERE}/checks", "push", "-q", there, "HEAD:refs/heads/x")
    return r.returncode == 0, git(d, "worktree", "list").stdout.count("\n")


t("pre-push: a real git push goes through on green, stops on red, and leaves no worktree behind", [push("exit 0"), push("echo boom; exit 1"), push(None)], [(True, 1), (False, 1), (True, 1)])
t("pre-push: a check.sh that was never committed blocks the push", push("exit 0", commit=False)[0], False)

NAMED = {f"GIT_{who}_{what}": value for who in ("AUTHOR", "COMMITTER") for what, value in (("NAME", "t"), ("EMAIL", "t@example.com"))}
TODAY = datetime.date(2026, 12, 26)
SHA = "a" * 40
PROVEN = "Live: proven, opened the page and the new total showed"


def why_not(body=PROVEN, runs=({"name": "check", "status": "completed", "conclusion": "success"},), status="none", behind=0, level="low", **pr):
    return [p.split(":")[0].split(" ")[0:3] for p in ready.problems({"body": body, "head": {"sha": SHA}, "state": "open", "draft": False, **pr}, list(runs), status, behind, level, TODAY)]


t("ready: green, up to date and shown to work may merge, and so may a risky change with this commit signed off", [why_not(), why_not(level="high", body=f"Reviewed: {SHA}\n{PROVEN}")], [[], []])
t("ready: red, running, missing or outdated CI may not", [len(why_not(runs=r, behind=b)) for r, b in (([{"name": "c", "status": "completed", "conclusion": "failure"}], 0), ([{"name": "c", "status": "queued", "conclusion": None}], 0), ([], 0), (({"name": "c", "status": "completed", "conclusion": "success"},), 2))], [1] * 4)
t("ready: only skipped checks, a failing older-style status, a draft or a closed one may not", [len(why_not(**x)) for x in ({"runs": [{"name": "c", "status": "completed", "conclusion": "skipped"}]}, {"status": "failure"}, {"status": "pending"}, {"draft": True}, {"state": "closed"})], [1] * 5)
t("ready: a passing older-style status counts", why_not(runs=(), status="success"), [])
t("ready: a risky change signed off at another commit, or not at all, may not", [len(why_not(level="high", body=b)) for b in (f"Reviewed: {'b' * 40}\n{PROVEN}", PROVEN)], [1, 1])
t("ready: no Live line, two, tests as proof, a past, far or impossible date may not", [len(why_not(body=b)) for b in ("", f"{PROVEN}\n{PROVEN}", "Live: proven, all tests pass here", "Live: due 2026-12-25, look at the page", "Live: due 2027-03-01, look at the page", "Live: due 2026-13-01, look at the page", "Live: none, <why nothing runs>")], [1] * 7)


def merged(files, later=None, risky=False):
    """A repo with a remote, whose last change (and maybe a later one) is on main. Returns the folder and the change's commit."""
    d, there = repo({"a.txt": "one\n", "b.txt": "b\n"}), tempfile.mkdtemp()
    git(there, "init", "-q", "--bare", "-b", "main"); git(d, "remote", "add", "origin", there)
    put(d, files); git(d, "add", "-A"); git(d, "commit", "-qm", "change")
    sha = git(d, "rev-parse", "HEAD").stdout.strip()
    if later:
        put(d, later); git(d, "add", "-A"); git(d, "commit", "-qm", "later")
    git(d, "push", "-q", "origin", "HEAD:main")
    return d, sha


d, sha = merged({"a.txt": "two\n", "new.txt": "n\n"}, {"b.txt": "later\n"})
put(d, {"a.txt": "unsaved\n"})
undo = run(PY, f"{HERE}/checks/rollback.py", sha, cwd=d, **NAMED).returncode
t("rollback: undoes the change, keeps later work, unsaved edits and the current branch", (undo, git(d, "show", f"rollback-{sha[:7]}:a.txt").stdout, git(d, "ls-tree", "--name-only", f"rollback-{sha[:7]}").stdout.split(), git(d, "show", f"rollback-{sha[:7]}:b.txt").stdout, open(f"{d}/a.txt").read()), (0, "one\n", ["a.txt", "b.txt"], "later\n", "unsaved\n"))
d, sha = merged({"a.txt": "two\n"}, {"a.txt": "three\n"})
undo = run(PY, f"{HERE}/checks/rollback.py", sha, cwd=d, **NAMED)
t("rollback: stops and names the file when later work touched the same lines, leaving no branch behind", (undo.returncode, "a.txt" in undo.stderr, git(d, "branch", "--list", "rollback-*").stdout), (1, True, ""))

d, _ = merged({"a.txt": "two\n"})
git(d, "checkout", "-qb", "side"); put(d, {"s1.txt": "1\n"}); git(d, "add", "-A"); git(d, "commit", "-qm", "s1"); put(d, {"s2.txt": "2\n"}); git(d, "add", "-A"); git(d, "commit", "-qm", "s2"); tip = git(d, "rev-parse", "HEAD").stdout.strip()
git(d, "checkout", "-q", "main"); put(d, {"other.txt": "o\n"}); git(d, "add", "-A"); git(d, "commit", "-qm", "other"); git(d, "merge", "-q", "--no-ff", "-m", "Merge pull request 1", "side"); landed = git(d, "rev-parse", "HEAD").stdout.strip(); git(d, "push", "-q", "origin", "main")
part, whole = run(PY, f"{HERE}/checks/rollback.py", tip, cwd=d, **NAMED), run(PY, f"{HERE}/checks/rollback.py", landed, cwd=d, **NAMED)
t("rollback: one commit of a merged branch is refused with the merge to use, and the merge undoes all of it", (part.returncode, landed[:12] in part.stderr, whole.returncode, git(d, "ls-tree", "--name-only", f"rollback-{landed[:7]}").stdout.split()), (1, True, 0, ["a.txt", "b.txt", "other.txt"]))
git(d, "checkout", "-qb", "more"); put(d, {"m.txt": "m\n"}); git(d, "add", "-A"); git(d, "commit", "-qm", "m"); git(d, "checkout", "-q", "main"); put(d, {"theirs.txt": "t\n"}); git(d, "add", "-A"); git(d, "commit", "-qm", "theirs"); git(d, "checkout", "-q", "more"); git(d, "merge", "-q", "main", "-m", "Merge branch 'main' into more"); git(d, "push", "-q", "origin", "HEAD:main")
theirs = git(d, "log", "--format=%H", "--grep=^theirs$").stdout.strip()
undo = run(PY, f"{HERE}/checks/rollback.py", "HEAD", cwd=d, **NAMED).returncode, run(PY, f"{HERE}/checks/rollback.py", theirs, cwd=d, **NAMED).returncode
git(d, "commit", "-q", "--amend", "-m", "Sync with main"); git(d, "push", "-qf", "origin", "HEAD:main")
t("rollback: a merge that only brought main into a branch is refused whatever its message, and a commit it carried can still be undone", (*undo, run(PY, f"{HERE}/checks/rollback.py", "HEAD", cwd=d, **NAMED).returncode), (1, 0, 1))
d, base = merged({"a.txt": "two\n"})
put(d, {"src/login.py": "x = 1\n", "__init__.py": "", "@t/x.ts": "x\n"}); git(d, "add", "-A"); git(d, "commit", "-qm", "risky"); head = git(d, "rev-parse", "HEAD").stdout.strip()
git(d, "push", "-q", "origin", "HEAD:refs/pull/7/head"); git(d, "checkout", "-q", base)
said = {"pulls/7": {"state": "open", "draft": False, "head": {"sha": head}, "base": {"ref": "main", "sha": base}, "body": PROVEN}, f"compare/main...{head}": {"behind_by": 0}, f"commits/{head}/check-runs?per_page=100&page=1": {"check_runs": [{"name": "check", "status": "completed", "conclusion": "success"}]}, f"commits/{head}/check-runs?per_page=100&page=2": {"check_runs": []}, f"commits/{head}/status": {"state": "pending", "total_count": 0}}
fake = put(tempfile.mkdtemp(), {"gh": f"#!{PY}\nimport json, sys\nprint(json.dumps({said!r}[sys.argv[2].replace('repos/{{owner}}/{{repo}}/', '')]))\n"})
os.chmod(f"{fake}/gh", 0o755)
asked_ready = run(PY, f"{HERE}/checks/ready.py", "7", cwd=d, PATH=f"{fake}:{os.environ['PATH']}")
t("ready: run for real on a pull request, it reads the change itself and holds a risky one", (asked_ready.returncode, "no reviewer" in asked_ready.stdout, asked_ready.stdout.count("not ready")), (1, True, 1))

vault = put(tempfile.mkdtemp(), {"Home.md": "# Home\n\n[[Work]]\n", "Work/Work.md": "# Work\n", "Work/Plan.md": "# Plan\n## Deadline\nThe cut-off for the report is Friday noon.\n", "Confidential/x.md": "note\n", "private/s.md": "SECRET cut-off\n"})
cache = {"GRAPH_CACHE": tempfile.mkdtemp()}
found = run(PY, f"{HERE}/vault/graph.py", "find", "deadline", "cut-off", "--vault", vault, **cache).stdout
t("vault: find returns the passage with its file, and never opens a private folder", ("Friday noon" in found, "Work/Plan.md" in found, "SECRET" in found), (True, True, False))
asked = run(PY, f"{HERE}/vault/recall.py", given=json.dumps({"prompt": "when is the report cut-off?"}), RECALL_VAULT=vault, **cache).stdout
quiet = run(PY, f"{HERE}/vault/recall.py", given=json.dumps({"prompt": "Fix the report"}), RECALL_VAULT=vault, **cache).stdout
t("recall: Gemini CLI gets the passage as JSON", "Friday noon" in heard("vault/recall.py", "when is the report cut-off?", RECALL_VAULT=vault, **cache), True)
t("recall: a short question gets the passage, a task gets nothing", ("Friday noon" in asked, quiet), (True, ""))
hook = lambda text: run(PY, f"{HERE}/vault/recall.py", given=json.dumps({"prompt": text}), RECALL_VAULT=vault, **cache).stdout
t("recall: a statement about the user's work or a past decision gets a short passage", ["Friday noon" in hook(x) for x in ("My team keeps missing the report deadline.", "we decided to move the report cut-off")], [True, True])
t("recall: work talk, a question about the work in hand and a statement the notes never mention add nothing", [hook(x) for x in ("I changed the header, looks good", "what comes next?", "is this finished?", "our tests are slow", "we decided against the gazebo", "I decided")], [""] * 6)
put(vault, {"Work/Form.md": "# Form\nParking badge, card 4" + "111 1111 1111 1111\n"})
t("vault: a card number in a note is never printed", [("Parking badge" in x, "1111" in x) for x in (run(PY, f"{HERE}/vault/graph.py", *a, "--vault", vault, **cache).stdout for a in (("find", "parking", "badge"), ("sql", "SELECT body FROM parts")))], [(True, False)] * 2)
plain = put(tempfile.mkdtemp(), {"a/Budget.md": "# Budget\nThe travel budget is 4000.\n"}); there = lambda *a: run(PY, f"{HERE}/vault/graph.py", *a, "--vault", plain, **cache)
first = "4000" in there("find", "travel", "budget").stdout; put(plain, {"a/Budget.md": "# Budget\nThe travel budget is 5500.\n"}); then = there("sql", "SELECT body FROM parts WHERE parts MATCH 'travel'").stdout
t("vault: a plain folder with no home note is searched, and an edited file is found at once in its new form", (first, "5500" in then, "4000" in then), (True, True, False))
t("vault: SQL can't change the index, sync still asks for a home note, and a wrong path says so", (there("sql", "DELETE FROM notes").returncode, "Budget" in there("sql", "SELECT path FROM notes").stdout, "no Home.md" in there("sync", "--dry").stderr, "no folder" in run(PY, f"{HERE}/vault/graph.py", "find", "x", "--vault", plain + "/none", **cache).stderr), (1, True, True, True))
t("redact: labelled secrets go, ordinary text stays", run(PY, f"{HERE}/vault/redact.py", given="my pass" + "word is Hunter2x. PR 97 is open.").stdout, "my pass" + "word is [removed] PR 97 is open.")
t("session_notes: check runs with no sessions and writes nothing", (run(PY, f"{HERE}/vault/session_notes.py", "check", CODEX_HOME=(empty := tempfile.mkdtemp()), NOTES_DIR=vault).returncode, os.listdir(empty)), (0, []))

def swarm(*args): return subprocess.run(["bash", f"{HERE}/skills/swarm/swarm.sh", *args], cwd=team, capture_output=True, text=True, timeout=60)


top = tempfile.mkdtemp()
team = put(f"{top}/team", {"a.txt": "a\n"})
for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "a"]):
    git(team, *args)
swarm("start", "job", "x")
put(f"{top}/team-swarm-job/x", {"new.txt": "work\n"})
untracked = swarm("clean", "job").returncode
git(f"{top}/team-swarm-job/x", "add", "-A"); git(f"{top}/team-swarm-job/x", "commit", "-qm", "work")
unmerged = swarm("clean", "job").returncode
swarm("merge", "job")
t("swarm: clean refuses while work is untracked or unmerged, and goes through once merged", (untracked, unmerged, swarm("clean", "job").returncode), (2, 2, 0))
shutil.rmtree(top)

git_env = {**os.environ, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "diff.noprefix", "GIT_CONFIG_VALUE_0": "true"}
odd = put(tempfile.mkdtemp(), {"a.txt": "a\n"})
for args in (["init", "-q", "-b", "master"], ["add", "-A"], ["commit", "-qm", "a"]):
    git(odd, *args)
git(odd, "update-ref", "refs/remotes/origin/master", "HEAD")
put(odd, {"\u00e9.py": "# why\n"}); git(odd, "add", "-A"); git(odd, "commit", "-qm", "b")
t("no_comments: --diff reads odd file names and any git prefix setting", subprocess.run([PY, f"{HERE}/checks/no_comments.py", "--diff", "origin/master"], cwd=odd, env=git_env, capture_output=True, text=True, timeout=60).returncode, 1)
t("risk: finds the main branch when it is called master", subprocess.run([PY, f"{HERE}/checks/risk.py"], cwd=odd, capture_output=True, text=True, timeout=60).stdout[:12], "at least low")
shutil.rmtree(odd)
t("no_comments: a CSS star rule is code", no_comments.problems("a.css", [(1, "* { margin: 0 }")]), [])
t("no_comments: a comment after a shift, a here-string or an odd backtick is still caught", [len(no_comments.problems(f, list(enumerate(ls, 1)))) for f, ls in (("a.sh", ["x=$((1 << n))", "# why"]), ("a.sh", ["cat <<<word", "# why"]), ("a.js", ["a = '`' // why"]), ("a.js", [" * see below"]))], [1] * 4)
t("no_comments: a block comment is still caught", len(no_comments.problems("a.js", [(1, "/*"), (2, " * why"), (3, " */")])), 1)
t("risk: secrets files and Dockerfiles get the full review", [risk.level({f: ["+x"]})[0] for f in (".env", "app/Dockerfile")], ["high", "high"])

hidden = put(tempfile.mkdtemp(), {"Home.md": "# Home\n", "HR/x.md": "HRSECRET pay\n"})
def look(**env): return run(PY, f"{HERE}/vault/graph.py", "find", "pay", "--vault", hidden, **env).stdout


store = tempfile.mkdtemp()
before = "HRSECRET" in look(GRAPH_CACHE=store)
put(hidden, {".graph-skip": "hr\n"})
after = "HRSECRET" in look(GRAPH_CACHE=store)
t("vault: a folder in .graph-skip is never searched, and its text leaves the index", (before, after, any(b"HRSECRET" in open(p, "rb").read() for p in glob.glob(f"{store}/*"))), (True, False, False))
t("vault: a skipped folder stays closed when it is named as the vault itself, and so does an empty name", [(r.returncode, "HRSECRET" in r.stdout) for r in (run(PY, f"{HERE}/vault/graph.py", "find", "pay", "--vault", v, GRAPH_CACHE=store) for v in (f"{hidden}/HR", ""))], [(1, False)] * 2)
t("vault: works where the cache folder cannot be written, as in a sandbox", run(PY, f"{HERE}/vault/graph.py", "find", "home", "--vault", hidden, GRAPH_CACHE="/dev/null/x").returncode, 0)
said = [run(PY, f"{HERE}/vault/redact.py", given=text).stdout for text in ("my pass" + "word is sunshine", "aws_sec" + "ret_access_key = wJalrXUt", "the pass" + "word is required")]
t("redact: a plain-word password and a prefixed key go, a sentence stays", [("[removed]" in s) for s in said], [True, True, False])

home = tempfile.mkdtemp()
at = {"HOME": home, "USERPROFILE": home, "CODEX_HOME": f"{home}/.codex"}
plan = run(PY, f"{HERE}/install.py", **at)
t("install: shows the plan and changes nothing without --write", (plan.returncode, os.listdir(home)), (0, []))
put(home, {".codex/AGENTS.md": "mine\n"})
first, again = (run(PY, f"{HERE}/install.py", "--write", **at).stdout for _ in range(2))
with open(f"{home}/.codex/AGENTS.md") as f:
    t("install: never touches a file that was already there", (f.read(), "KEPT" in first, "WROTE" in again), ("mine\n", True, False))
left = [p for p in glob.glob(f"{home}/**/*", recursive=True, include_hidden=True) if os.path.isfile(p) and "SETUP/" in open(p, encoding="utf-8").read()]
t("install: no file is left with the SETUP placeholder", left, [])
with open(f"{home}/.codex/hooks.json") as f:
    commands = [h["command"] for groups in json.load(f)["hooks"].values() for g in groups for h in g["hooks"]]
event = json.dumps({"tool_name": "apply_patch", "tool_input": {"command": ""}, "prompt": ""})
t("install: every installed hook runs", [subprocess.run(c, shell=True, input=event, capture_output=True, text=True, timeout=60).returncode for c in commands], [0] * 6)
older, edited, gone = (f"{home}/{x}" for x in (".agents/skills/vault/SKILL.md", ".codex/setup/checks/risk.py", ".codex/agents/researcher.toml"))
RECORD = f"{home}/.codex/setup/installed.json"
with open(RECORD) as f:
    known = json.load(f)
put("/", {older: "last month's copy\n", edited: "my sensitive places\n"})
os.remove(gone)
with open(RECORD, "w") as f:
    json.dump({**known, older: hashlib.sha256(b"last month's copy\n").hexdigest()}, f)
plan, done = (run(PY, f"{HERE}/install.py", *x, **at).stdout for x in ([], ["--write"]))
with open(older) as f, open(edited) as g:
    t("install: a second run updates an untouched older copy, keeps an edited one, and leaves out what was deleted",
      ("last month" in f.read(), g.read(), os.path.exists(gone), f"WOULD UPDATE  {older}" in plan, f"UPDATED  {older}" in done, f"KEPT  {edited}" in done, f"LEFT OUT  {gone}" in done), (False, "my sensitive places\n", False, True, True, True, True))
os.remove(edited)
shutil.rmtree(f"{home}/.agents/skills/swarm")
with open(RECORD) as f:
    known = json.load(f)
with open(RECORD, "w") as f:
    json.dump({k: v for k, v in known.items() if not k.endswith("swarm.sh")}, f)
run(PY, f"{HERE}/install.py", "--write", **at)
t("install: an edited file moved aside is written fresh, and a deleted skill stays out whole", (os.path.exists(edited), os.path.exists(f"{home}/.agents/skills/swarm")), (True, False))
put("/", {edited: "mine\n", RECORD: "[]"})
broken = run(PY, f"{HERE}/install.py", "--write", **at)
with open(edited) as f:
    t("install: a damaged record overwrites nothing", (broken.returncode, f.read()), (0, "mine\n"))
shutil.rmtree(home)

home = put(tempfile.mkdtemp() + "/my home", {".agents/skills/correct/SKILL.md": "mine\n", ".codex/AGENTS.override.md": "x\n"})
at = {"HOME": home, "USERPROFILE": home, "CODEX_HOME": f"{home}/.codex"}
with open(f"{home}/.codex/AGENTS.md", "wb") as f:
    f.write(b"caf\xe9\n")
out = run(PY, f"{HERE}/install.py", "--write", **at)
with open(f"{home}/.agents/skills/map-repo/SKILL.md", encoding="utf-8") as f:
    t("install: leaves a same-named skill whole, reads any encoding, quotes a path with a space, warns about an override file",
      (out.returncode, os.listdir(f"{home}/.agents/skills/correct"), f'"{home}/.codex/setup/checks/context_budget.py"' in f.read(), "AGENTS.override.md exists" in out.stdout), (0, ["SKILL.md"], True, True))
shutil.rmtree(home)

roles = {}
for path in glob.glob(f"{HERE}/codex/agents/*.toml"):
    with open(path, "rb") as f:
        roles[os.path.basename(path)[:-5]] = tomllib.load(f)
t("agents: each role has a name, a description, instructions, a model and an effort", {n: (r["name"], all(r.get(k) for k in ("description", "developer_instructions", "model", "model_reasoning_effort"))) for n, r in roles.items()}, {n: (n, True) for n in ("researcher", "verifier")})
named = {}
for path in glob.glob(f"{HERE}/skills/*/SKILL.md"):
    with open(path, encoding="utf-8") as f:
        named[os.path.basename(os.path.dirname(path))] = re.search(r"^name: (.+)$", f.read(), re.M).group(1)
t("skills: each folder is named after its skill", all(k == v for k, v in named.items()) and len(named), 7)
broken = []
for path in glob.glob(f"{HERE}/*.md"):
    with open(path, encoding="utf-8") as f:
        broken += [(os.path.basename(path), link) for link in re.findall(r"\]\((?!https?:|#)([^)]+)\)", f.read()) if not os.path.exists(f"{HERE}/{link}")]
t("docs: HARNESSES.md covers each piece it promises", len(re.findall(r"(?m)^\| \d\. .*`.*\|$", open(f"{HERE}/HARNESSES.md").read())), 8)
t("docs: every link to a file here works", broken, [])

print("all passed" if not failed else f"{failed} failed")
sys.exit(1 if failed else 0)
