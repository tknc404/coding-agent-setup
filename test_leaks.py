#!/usr/bin/env python3
"""Plants one fake detail of each kind in each place a stranger could read, and checks that all are caught. Every fake is built from pieces, so this file is clean itself."""
import base64, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
WORD = "Zorb" + "latt"
LIST = WORD + "\n/plan-[0-9]+/\n"
FAKES = {
    "secret": ["ghp" + "_" + "a1B2" * 9, "the pass" + "word is sunshine", "password: " + "sunshine", "api_" + "key = 9f8e" + "7d6c5b"],
    "email address": ["jo.fake" + "@" + "mailbox.net"],
    "phone number": ["call 212 " + "555 0147", "(212)" + "555-0147", "1-212-" + "555-0147", "+44 20 " + "7946 0958"],
    "street address": ["22 Baker" + " Street", "Springfield, " + "IL 62701", "Apt " + "1204"],
    "account number": ["account number " + "0042 7719 33", "policy no. " + "AB12" + "34567", "GB82 " + "WEST 1234 5698 7654 32"],
    "card number": ["4111 1111 " + "1111 1111"],
    "local file path": ["/Us" + "ers/jo/notes", "/ho" + "me/jo/x", "/mnt/c/Us" + "ers/jo", "C:\\Us" + "ers\\jo", "~/Lib" + "rary/x"],
    "private link or id": ["https://claude.ai/" + "code/session_x", "https://docs.google" + ".com/document/d/x", "chan" + "_01ABCDEFGHJKLMNPQRST", "db1.cor" + "p"],
    "employer": ["I work" + " at Acme"],
    "person": ["my wife" + " Jane", "my name" + " is Jane Roe"],
    "health": ["diagnosed" + " with asthma", "my doc" + "tor said so", "take 50" + " mg"],
    "money": ["my rent" + " is $" + "2,100", "sal" + "ary of 90," + "000 USD", "sal" + "ary: 95k"],
    "private word": [WORD, WORD.upper(), WORD.lower() + "_notes", WORD + "Notes", "Zörb" + "lätt", "Zorb\u200b" + "latt", '{"a": "x\\n' + WORD + '"}', "secret-plan-" + "42"],
    "something hidden in base64": [base64.b64encode(f"notes about {WORD} here".encode()).decode()],
}
SAFE = ["Lauren Tan, All Code Is Slop, Nov 11, 2026", "git config --global core.hooksPath FOLDER", "Codex 0.180.0 on 2026-12-26", "~/.codex/setup/checks/risk.py", "account for every failure",
        "https://github.com/cursor/plugins/tree/main/pstack", "127.0.0.1:9917", "commit 2b170a4c9d", "a password is required", "tokens: 4000", "It costs $12 a run", "applied to AGENTS.md", "We work with GitHub", "Merged PR 12345", "unit 1", "pin = 0.16.9", "token = 4000", "password is stored in the manager", "policy 2026-12-26", "diagnosis of the bug"]
failed = 0


def t(name, got, want):
    global failed
    failed += got != want
    print(f"{'ok  ' if got == want else 'FAIL'} {name}" + ("" if got == want else f"\n     got  {got!r}\n     want {want!r}"))


def run(*command, cwd=HERE, given=None, **env):
    keep = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "LEAK_", "PR_"))}
    return subprocess.run(command, cwd=cwd, input=given, capture_output=True, text=True, timeout=120, env={**keep, "TZ": "UTC", "GIT_CONFIG_GLOBAL": os.devnull, **env})


def leaks(*args, **more):
    return run(sys.executable, f"{HERE}/checks/leaks.py", *args, **{"LEAK_WORDS_TEXT": LIST, **more})


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode())


def clone(guarded=True):
    """A copy of this repo's checks in a new repo with a bare remote beside it, set up as START and AGENTS.md say."""
    top = tempfile.mkdtemp()
    d = f"{top}/work"
    for name in (".gitignore", "checks/leaks.py", "checks/pre-push", "vault/redact.py", ".githooks/pre-commit", ".githooks/commit-msg", ".githooks/pre-push"):
        with open(f"{HERE}/{name}", "rb") as f:
            write(f"{d}/{name}", f.read())
        os.chmod(f"{d}/{name}", 0o755)
    write(f"{top}/words", WORD + "\n")
    run("git", "init", "-q", "--bare", f"{top}/remote.git")
    for args in (["init", "-q", "-b", "main"], ["remote", "add", "origin", f"{top}/remote.git"], ["config", "user.name", "someone"], ["config", "user.email", "1+someone@users.noreply.github.com"], ["config", "leaks.words", f"{top}/words"]):
        run("git", *args, cwd=d)
    if guarded:
        run("git", "config", "core.hooksPath", ".githooks", cwd=d)
    run("git", "add", "-A", cwd=d)
    first = run("git", "commit", "-qm", "Start", cwd=d)
    return d, first.returncode


def commit(d, message="Change", **env):
    """Empty when the commit went through, else what the hook said."""
    run("git", "add", "-A", cwd=d)
    r = run("git", "commit", "-qm", message, cwd=d, **env)
    return "" if r.returncode == 0 else r.stdout + r.stderr


def only(said, *reasons):
    """The hook refused, and every line it gave names the expected reason, so a refusal for something else does not count."""
    found = said.partition("Not safe to publish")[2].strip().splitlines()[1:]
    return bool(found) and all(any(reason in line for reason in reasons) for line in found)


for kind, fakes in FAKES.items():
    seen = [leaks("--text", given=f"One line.\nHere: {fake}\n") for fake in fakes]
    t(f"{kind}: every fake is caught, and the report never repeats it", [(r.returncode, kind in r.stdout, fake in r.stdout) for r, fake in zip(seen, fakes)], [(1, True, False)] * len(fakes))
t("ordinary technical text passes", [s for s in SAFE if leaks("--text", given=s).returncode], [])
t("a name split over two lines is caught", leaks("--text", LEAK_WORDS_TEXT="Zorb Latt", given="Zorb\nLatt").returncode, 1)
t("with no word list nothing passes", leaks("--text", LEAK_WORDS_TEXT="", given="fine", GIT_DIR=tempfile.mkdtemp()).returncode, 1)

d, started = clone()
t("a clean commit goes through the hooks", started, 0)
one = {kind: fakes[0] for kind, fakes in FAKES.items()}
passed = []
for kind, fake in one.items():
    write(f"{d}/note.md", f"Here: {fake}\n")
    passed += [] if only(commit(d), f"note.md:1: {kind}") else [f"{kind} in a file"]
    write(f"{d}/note.md", "fine\n")
    passed += [] if only(commit(d, f"Change\n\nHere: {fake}"), f"commit message:3: {kind}") else [f"{kind} in a message"]
t("commit: a fake of every kind is refused, in a file and in the message", passed, [])
os.remove(f"{d}/note.md")

write(f"{d}/note.md", "fine\n")
t("commit: a real name in a co-author line is refused", only(commit(d, "Change\n\nCo-authored-by: Jo Roe <2+jo@users.noreply.github.com>"), "author must be"), True)
os.remove(f"{d}/note.md")

odd = {"a private word in a file name": (f"{WORD}.md", "x\n", "file name: private word"), "a picture, which can hold hidden details": ("p.png", b"\x89PNG\r\n\x1a\n\0\xff", "not plain text"), "text with a hidden zero byte": ("z.md", b"a\0b", "not plain text")}
for name, (path, data, reason) in odd.items():
    write(f"{d}/{path}", data)
    t(f"commit: {name} is refused", only(commit(d), reason), True)
    run("git", "rm", "-qf", "--cached", path, cwd=d)
    os.remove(f"{d}/{path}")
people = {"a real address": {"GIT_AUTHOR_EMAIL": "jo.fake" + "@" + "mailbox.net"}, "a real name": {"GIT_AUTHOR_NAME": "Jo Roe"}, "a committer name": {"GIT_COMMITTER_NAME": "Jo Roe"}, "a local time zone": {"TZ": "XYZ5"}}
for name, env in people.items():
    write(f"{d}/ok.md", f"{name}\n")
    t(f"commit: an author with {name} is refused", only(commit(d, **env), "author must be", "time zone"), True)
t("commit: the same change with the noreply address goes through", commit(d), "")
t("push: a clean branch goes through", run("git", "push", "-q", "origin", "HEAD:refs/heads/tidy", cwd=d).returncode, 0)
named = run("git", "push", "-q", "origin", f"HEAD:refs/heads/fix-{WORD.lower()}", cwd=d)
t("push: a private word in a branch name is refused", (named.returncode, "branch or tag name: private word" in named.stdout + named.stderr), (1, True))
run("git", "tag", "-a", "v1", "-m", WORD, cwd=d)
tagged = run("git", "push", "-q", "origin", "v1", cwd=d)
t("push: a private word in a tag message is refused", (tagged.returncode, "tag message:1: private word" in tagged.stdout + tagged.stderr), (1, True))
write(f"{d}/gone.md", one["phone number"])
run("git", "add", "-A", cwd=d)
run("git", "commit", "-qnm", "Add", cwd=d)
os.remove(f"{d}/gone.md")
run("git", "add", "-A", cwd=d)
run("git", "commit", "-qnm", "Remove", cwd=d)
late = run("git", "push", "-q", "origin", "HEAD:refs/heads/late", cwd=d)
t("push: a detail added and later removed, past the commit hook, is refused", (late.returncode, "gone.md:1: phone number" in late.stdout + late.stderr), (1, True))

d, _ = clone()
script = [sys.executable, "checks/leaks.py"]
t("merge check: a clean pull request passes", run(*script, cwd=d, PR_TITLE="Fix", PR_BODY="Works", PR_BRANCH="fix").returncode, 0)
t("merge check: a fake of every kind is caught in the title and in the text", [(k, p) for k, f in one.items() for p in ("PR_TITLE", "PR_BODY") if f"{p}:1: {k}" not in run(*script, cwd=d, **{p: f"Here: {f}"}).stdout], [])
t("merge check: a private word in the branch name is caught", run(*script, cwd=d, PR_BRANCH=f"fix/{WORD.lower()}").returncode, 1)

print(f"{failed} FAILED" if failed else "all passed")
sys.exit(1 if failed else 0)
