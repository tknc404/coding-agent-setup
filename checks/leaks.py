#!/usr/bin/env python3
"""Refuse anything a stranger should not read, before it is committed, pushed, merged or posted. This repo is public.

leaks.py                 every tracked file, every commit that made it, the branch name, and the pull request in PR_TITLE, PR_BODY and PR_BRANCH
leaks.py --staged        what the next commit would add, and who it would name as author
leaks.py --message FILE  a commit message
leaks.py --text          text on stdin, such as a pull request or a comment
leaks.py --refs          git's pre-push lines on stdin: each branch and tag name, and every commit behind it

Patterns catch the kinds of detail that have a shape. The rest comes from a private word list, because the list itself would say too much:
the file named by LEAK_WORDS or `git config leaks.words`, or text in LEAK_WORDS_TEXT. One per line: a name, =Name to keep its case, or /pattern/.
Without that list every mode fails, because a check that skipped names would look like a pass. The list never goes in this repo.
Findings give the place and the kind, never the text itself, because CI logs are public too.
A pattern cannot judge meaning, so AGENTS.md also asks for a fresh reader on every change.
"""
import base64, os, re, subprocess, sys, unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vault"))
sys.dont_write_bytecode = True
from redact import KEYS, ORDINARY, luhn

TITLE = r"[A-Z][a-z'’]+"
MONEY = r"(?:[$€£]\s?\d[\d,]*(?:\.\d+)?\s?[kKmM]?|\b\d[\d,]*(?:\.\d+)? ?(?:USD|EUR|GBP|CAD|AUD|dollars|euros)\b)"
OWED = r"\b(?:salary|bonus|rent|mortgage|savings|net worth|balance|pension|income|paycheck|portfolio|debt)\b"
MINE = r"(?:my|our|his|her|their)"
KINDS = {
    "secret": [KEYS, re.compile(r"(?i)\b(?:pass(?:word|wd|code|phrase)?|pwd|secret|api[ _-]?key|token)\b[\"'`]?\s*(?:is|was|=|:)\s*[\"'`]?(?=[^\s\"'`]*\d)(?=[^\s\"'`]*[a-z])[^\s\"'`]{6,}"),
               re.compile(rf"(?i)\bpass(?:word|code|phrase)(?: is| was|:|=) ?[\"'`]?(?!(?:{'|'.join(sorted(ORDINARY))}|str|string|none|null|true|false)\b)[a-z]{{4,}}\b"), re.compile(r"(?i)\b(?:pin|code) (?:is|was) \d{4,8}\b")],
    "email address": [re.compile(r"(?i)\b(?!(?:noreply@(?:github|anthropic)|git@github)\.com\b)[a-z0-9._%+-]+@(?!example\.(?:com|org|net)\b|users\.noreply\.github\.com\b)[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}\b")],
    "phone number": [re.compile(r"(?<![\w.$/-])(?:\+?\d{1,3}[ .-]?)?(?:\(\d{3}\) ?|\d{3}[ .-])\d{3}[ .-]\d{4}(?![\w-])"), re.compile(r"(?<![\w.$/-])\+\d{1,3}(?:[ .-]?\d{2,4}){2,4}(?![\w-])")],
    "street address": [re.compile(rf"\b\d{{1,5}}[A-Za-z]? (?:{TITLE} ){{1,3}}(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Boulevard|Blvd|Lane|Ln|Court|Ct|Crescent|Way|Place|Pl|Terrace)\b"),
                       re.compile(rf"{TITLE},? [A-Z]{{2}} \d{{5}}(?:-\d{{4}})?\b(?<!PR \d{{5}})"), re.compile(r"(?i)\b(?:apartment|apt) #?\d{1,5}\b|\b(?:unit|suite) #?\d{3,5}\b")],
    "account number": [re.compile(r"(?i)\b(?:account|acct|card|ssn|passport|policy|member|client|customer|employee|routing|licen[cs]e)(?: (?:number|no\.?|id))?(?: (?:is|was))?[ :#=]*(?!\d{4}-\d\d-\d\d)(?=[A-Z\d -]*\d{4})[A-Z]{0,3}\d[\d -]{4,}\d"),
                       re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z\d]{4}){3,7}\b")],
    "local file path": [re.compile(r"/(?:Users|home)/(?!runner\b)[\w.-]+"), re.compile(r"(?i)\b[A-Z]:[\\/]+Users[\\/]+[\w.-]+"), re.compile(r"iCloud~|~/Library/|\bfile:/{2,3}\w"), re.compile(r"\\\\[\w.-]+\\[\w$.-]+\\")],
    "private link or id": [re.compile(r"(?i)\bclaude\.ai/(?:code|artifact|project|chat|share)|chatgpt\.com/(?:c|g|share|codex)/|\b(?:docs|drive|mail|calendar)\.google\.com/|\.slack\.com/|\bnotion\.so/|\.sharepoint\.com|\.atlassian\.net"),
                           re.compile(r"\b(?:cmsg|chan|session|cse|user|org|msg|file)_[0-9][0-9A-Za-z]{15,}\b"), re.compile(r"(?i)\b[\w-]+\.(?:internal|corp|intranet|lan)\b|\b(?:10|192\.168|172\.(?:1[6-9]|2\d|3[01]))(?:\.\d{1,3}){2,3}\b")],
    "employer": [re.compile(rf"\b(?i:(?:I|we|they|he|she)(?:'m| am| are| is)? (?:work(?:s|ed|ing)?|employed)|{MINE} (?:job|role|team|manager|boss)) (?:at|for|by) [A-Z]\w+"), re.compile(rf"(?i)\b{MINE} (?:employer|company) (?:is|was) (?-i:[A-Z])")],
    "person": [re.compile(rf"\b(?i:{MINE} (?:wife|husband|partner|girlfriend|boyfriend|mom|mother|dad|father|brother|sister|son|daughter|friend|roommate|landlord|manager|boss|colleague|coworker|doctor|dentist|therapist))(?: is|,)? {TITLE}"),
               re.compile(rf"\b(?:my name is|I am|I'm) {TITLE} {TITLE}"), re.compile(r"(?i)\b(?:born on|date of birth|birthday is|dob)\b")],
    "health": [re.compile(rf"(?i)\b(?:diagnosed with|prescri(?:bed|ption)|medications?\b|blood (?:test|pressure)|therap(?:y|ist) (?:session|appointment)|{MINE} (?:doctor|dentist|therapist|symptoms|weight|surgery|insurance claim))|\b\d+ ?mg\b")],
    "money": [re.compile(rf"(?i){OWED}[^\n]{{0,40}}?{MONEY}|{MONEY}[^\n]{{0,40}}?{OWED}|{OWED}(?: is| was| of|:|=) ?\d[\d,.]*k?\b")],
}
BASE64 = re.compile(r"(?<![\w+/-])[A-Za-z0-9+/]{24,}={0,2}(?![\w+/=-])")
TRAILER = re.compile(r"(?im)^(?:co-authored|signed-off|reviewed|reported|acked)-by: *(.*?) *<(.*)>\s*$")
DIGITS = re.compile(r"(?<![\w.$/-])\d(?:[ -]?\d){12,18}(?![\w/-])")
OWN = "checks/leaks.py"
SAFE_AUTHOR = re.compile(r"(?:\d+\+)?([\w-]+)@users\.noreply\.github\.com")
GITHUB = ("GitHub", "noreply@github.com")
CREDIT = re.compile(r"(?m)^Co-Authored-By: Claude[\w. ]* <noreply@anthropic\.com>$")


def git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], capture_output=True, check=True, timeout=120).stdout.decode("utf-8", "replace")


def plain(text):
    """Text with accents, look-alike forms, zero-width marks and written-out line breaks taken away, so a name cannot hide in them."""
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c) and unicodedata.category(c) != "Cf")
    return re.sub(r"\\[nrt]", " ", text)


def spaced(text):
    """The same text as separate words, however they were joined: some_name, someName, some-name."""
    return re.sub(r"[_\W]+", " ", re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", text))


def words():
    path = os.environ.get("LEAK_WORDS") or subprocess.run(["git", "config", "leaks.words"], capture_output=True, text=True, timeout=10).stdout.strip()
    text = os.environ.get("LEAK_WORDS_TEXT") or ""
    if path and os.path.isfile(os.path.expanduser(path)):
        with open(os.path.expanduser(path), encoding="utf-8") as f:
            text += "\n" + f.read()
    found = []
    for line in filter(None, map(str.strip, text.splitlines())):
        if line[0] == "/" and line[-1] == "/" and len(line) > 2:
            found.append(re.compile(line[1:-1]))
        elif line[0] != "#":
            name, case = plain(line.lstrip("=")), 0 if line[0] == "=" else re.I
            found += [re.compile(rf"(?<![A-Za-z0-9]){re.escape(form)}(?![A-Za-z0-9])", case) for form in {name, spaced(name).strip()} if form]
    if not found:
        sys.exit("leaks: no private word list, so names cannot be checked and nothing may be published from here. Set `git config leaks.words FILE`. Only the owner of this repo has the list.")
    return found


def hidden(text):
    """What base64 in the text says, when it says anything."""
    for m in BASE64.finditer(text):
        try:
            said = base64.b64decode(m[0] + "=" * (-len(m[0]) % 4)).decode("utf-8")
        except ValueError:
            continue
        if said.isprintable() or "\n" in said:
            yield said


def kinds(text, private, deep=True):
    text = plain(CREDIT.sub("", text))
    found = [kind for kind, patterns in KINDS.items() if any(p.search(text) for p in patterns)]
    if any(luhn(re.sub(r"\D", "", m[0])) for m in DIGITS.finditer(text)):
        found.append("card number")
    if any(p.search(form) for form in (text, spaced(text), re.sub(r"[_\W]+", " ", text)) for p in private):
        found.append("private word")
    if deep and any(kinds(said, private, False) for said in hidden(text)):
        found.append("something hidden in base64")
    return found


def lines(place, text, private):
    """One finding per line, then the text as a whole, so a detail split over two lines still shows."""
    found = [f"{place}:{n}: {kind}" for n, line in enumerate(text.splitlines(), 1) for kind in kinds(line, private)]
    return found or [f"{place}: {kind}, split over lines" for kind in kinds(re.sub(r"\s*\n\s*", " ", text), private) if "\n" in text and kind in ("private word", "phone number", "street address", "card number")]


def blob(name, data, private):
    """A file by name and content. One that is not plain text is refused whole: pictures and documents carry hidden details such as author and place."""
    if name == OWN:
        text = "\n".join("" if "re.compile(" in line else line for line in data.decode().splitlines())
        return lines(name, text, private) + [f"{name}: private word" for p in private if p.search(data.decode())]
    found = [f"a file name: {kind}" for kind in kinds(name, private)]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return found + [f"{'a file' if found else name}: not plain text, so its hidden details cannot be checked"]
    return found + (lines("a file" if found else name, text, private) if "\0" not in text else [f"{name}: not plain text, so its hidden details cannot be checked"])


def person(place, name, email, zone, private):
    if (name, email) == GITHUB:
        return []
    safe = SAFE_AUTHOR.fullmatch(email)
    found = [] if safe and name == safe[1] else [f"{place}: the author must be a GitHub login with its noreply address"]
    return found + ([] if zone in ("+0000", "") else [f"{place}: the time zone shows where it was made: commit with TZ=UTC"]) + [f"{place}: {k} in the author" for k in kinds(name, private)]


def credits(place, message, private):
    """People named in trailers such as Co-authored-by, who become public with the commit."""
    return [f for name, email in TRAILER.findall(CREDIT.sub("", message)) for f in person(place, name, email, "", private)]


def commits(tip, private):
    """Every commit behind tip: message, people, and each version of each file, so a detail added and later removed still counts."""
    found, seen = [], set()
    for sha in git("rev-list", tip).split():
        an, ae, az, cn, ce, cz, message = git("log", "-1", "--date=format:%z", "--format=%an%x00%ae%x00%ad%x00%cn%x00%ce%x00%cd%x00%B", sha).split("\0", 6)
        place = f"commit {sha[:7]}"
        found += lines(f"{place} message", message, private) + credits(f"{place} message", message, private) + person(place, cn, ce, cz, private)
        found += person(place, an, ae, "" if (cn, ce) == GITHUB else az, private)
        for entry in filter(None, git("ls-tree", "-r", "-z", sha).split("\0")):
            meta, name = entry.split("\t", 1)
            mode, kind, oid = meta.split()
            if (oid, name) in seen:
                continue
            seen.add((oid, name))
            if kind != "blob":
                found.append(f"{place}: holds another repository")
                continue
            data = subprocess.run(["git", "cat-file", "blob", oid], capture_output=True, check=True, timeout=60).stdout
            found += [f"{place}, {f}" for f in blob(name, data, private)]
    return found


def tag(ref, oid, private):
    if git("cat-file", "-t", oid).strip() != "tag":
        return []
    head, _, message = git("cat-file", "tag", oid).partition("\n\n")
    who = re.search(r"^tagger (.*) <(.*)> \d+ ([+-]\d{4})$", head, re.M)
    return lines("tag message", message, private) + (person("tag", *who.groups(), private) if who else [])


def staged(private):
    found = []
    for name in filter(None, git("diff", "--cached", "--name-only", "--diff-filter=d", "-z").split("\0")):
        found += blob(name, subprocess.run(["git", "show", f":{name}"], capture_output=True, check=True, timeout=60).stdout, private)
    for role in ("AUTHOR", "COMMITTER"):
        name, email, zone = re.fullmatch(r"(.*) <(.*)> \d+ ([+-]\d{4})", git("var", f"GIT_{role}_IDENT").strip()).groups()
        found += person("this commit", name, email, zone, private)
    return found


def refs(text, private):
    found = []
    for _, oid, remote, _ in (line.split() for line in text.splitlines() if len(line.split()) == 4):
        if set(oid) == {"0"}:
            continue
        found += [f"a branch or tag name: {k}" for k in kinds(remote, private)] + tag(remote, oid, private) + commits(oid, private)
    return found


def everything(private):
    found = commits("HEAD", private)
    branch = os.environ.get("PR_BRANCH") or git("rev-parse", "--abbrev-ref", "HEAD").strip()
    found += [f"the branch name: {k}" for k in kinds(branch, private)]
    for part in ("PR_TITLE", "PR_BODY"):
        found += lines(part, os.environ.get(part) or "", private)
    for name in filter(None, git("ls-files", "-z").split("\0")):
        if os.path.islink(name) or not os.path.isfile(name):
            found.append("a tracked link or folder: its target would show")
            continue
        with open(name, "rb") as f:
            found += blob(name, f.read(), private)
    return found


def main(argv):
    if argv[:1] == ["--text"]:
        found = lines("text", sys.stdin.read(), words())
    elif argv[:1] == ["--message"]:
        with open(argv[1], encoding="utf-8", errors="replace") as f:
            message, private = f.read(), words()
        found = lines("commit message", message, private) + credits("commit message", message, private)
    elif argv[:1] == ["--refs"]:
        found = refs(sys.stdin.read(), words())
    else:
        found = staged(words()) if argv[:1] == ["--staged"] else everything(words())
    if found:
        shown = list(dict.fromkeys(found))
        print("Not safe to publish (this repo is public). Take the detail out; if it is already in a commit, remake that commit, because history is public too.\n" + "\n".join(shown[:40]) + (f"\nand {len(shown) - 40} more" if len(shown) > 40 else ""))
        return 1
    print("no leaks found")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
