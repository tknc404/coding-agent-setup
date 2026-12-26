#!/usr/bin/env python3
"""No comments, no excuses (HOW-I-WORK.md, "No comments").

New code carries no comments. A comment, or a block of comment lines, survives only if it cites where its why
lives: a link, a dated decision such as (Dec 15, 2026), or the file that holds it (AGENTS.md, a workflow, a skill). Excuse words never pass, in comments or in instruction files, and
neither do all-caps boosters (IMPORTANT, MUST, NEVER...) in instruction files.

  no_comments.py                 PostToolUse hook (Codex: apply_patch; Claude Code: Edit, Write, MultiEdit; Gemini CLI: replace, write_file): reads the event on stdin
  no_comments.py --diff BASE     lines added since BASE (git), for CI on a repo with old comments; exit 1 on any problem
  no_comments.py --all           every tracked file, for CI on a repo already clean; exit 1 on any problem
"""
import json, os, re, subprocess, sys

HASH = {".py", ".sh", ".bash", ".zsh", ".rb"}
SLASH = {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".css", ".scss", ".go", ".java", ".swift", ".kt", ".c", ".h", ".cpp", ".rs"}
MARKUP = {".html", ".htm", ".vue", ".svelte"}
RULES = {"CLAUDE.md", "AGENTS.md", "GEMINI.md", "HOW-I-WORK.md", "SKILL.md", "DESIGN.md"}
TOOLING = re.compile(r"^#!|coding[:=]|noqa|type:\s*ignore|pragma|fmt:\s*(on|off)|shellcheck|eslint-|prettier-ignore|@ts-|SPDX-License", re.I)
MONTH = r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2}, \d{4}"
CITED = re.compile(rf"https?://|{MONTH}|\b\d{{4}}-\d\d-\d\d\b|\b[\w./-]+\.md\b")
EXCUSE = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b|\b(?i:work-?around|for now|quick fix|temporary fix|band-?aid)\b")
BOOSTER = re.compile(r"\b(IMPORTANT|CRITICAL|MUST|NEVER|ALWAYS)\b")
CODE_SPAN = re.compile(r"`[^`]*`")
BOOSTER_HOW = ("Models apply shouted rules too widely: write it as a plain sentence that says when it applies and why, "
               "and enforce a hard limit with a hook or check (https://claude.dev/blog/unhobbling-agent-harnesses/, Dec 8, 2026)")
HOW = ("Put the why in a name, a test or a check instead. If a comment must stay, cite where its why lives: "
       "a link, a dated decision, e.g. (Dec 15, 2026), or the rule file that holds it. Never write an excuse: fix the root cause, "
       "and tell the user in the reply what you could not do.")


def outside_strings(line, i):
    single = double = 0
    j = 0
    while j < i:
        c = line[j]
        if c == "\\":
            j += 2
            continue
        if c == "'" and not double % 2:
            single += 1
        elif c == '"' and not single % 2:
            double += 1
        j += 1
    return not single % 2 and not double % 2


def comment(path, line):
    ext = os.path.splitext(path)[1].lower()
    s = line.strip()
    marks = []
    if ext in HASH:
        marks = [m.start() for m in re.finditer(r"(^|\s)#", line)]
    elif ext in SLASH or ext in MARKUP:
        if s.startswith(("/*", "*/")) or (s.startswith("* ") or s == "*") and not (ext == ".css" and "{" in s):
            return s
        marks = [m.start() for m in re.finditer(r"(^|\s)//(?!/)", line)]
        marks += [m.start() for m in re.finditer(r"(^|\s)/\*", line)]
        if ext in MARKUP:
            marks += [m.start() for m in re.finditer(r"<!--", line)]
    for i in sorted(marks):
        if outside_strings(line, i):
            return line[i:].strip()
    return None


def problems(path, lines):
    out = []
    name = os.path.basename(path)
    rules = name in RULES or any(d in f"/{path}" for d in ("/workflows/",))
    blocks, last, in_doc = [], None, False
    for n, line in lines:
        quotes = line.count('"""') + line.count("'''") if path.endswith(".py") else 0
        text = None if in_doc else comment(path, line)
        in_doc = in_doc != (quotes % 2 == 1)
        if text is not None:
            if n == 1 and text.startswith("#!") or TOOLING.search(text):
                continue
            if EXCUSE.search(text):
                out.append(f"{path}:{n}: excuse in a comment: {text[:100]}")
            elif blocks and last == n - 1 and line.strip() == text:
                blocks[-1].append((n, text))
            else:
                blocks.append([(n, text)])
            last = n
        elif rules and EXCUSE.search(CODE_SPAN.sub("", line)):
            out.append(f"{path}:{n}: excuse in an instruction file: {line.strip()[:100]}")
        elif rules and path.endswith(".md") and BOOSTER.search(CODE_SPAN.sub("", line)):
            out.append(f"{path}:{n}: all-caps booster in an instruction file ({BOOSTER_HOW}): {line.strip()[:100]}")
    for block in blocks:
        if not any(CITED.search(text) for _, text in block):
            n, text = block[0]
            more = f" (+{len(block) - 1} more lines)" if len(block) > 1 else ""
            out.append(f"{path}:{n}: comment with no source{more}: {text[:100]}")
    return sorted(out, key=lambda o: int(o.split(":")[1]))


def added(old, new):
    before = set(l.strip() for l in old.splitlines())
    return [(n, l) for n, l in enumerate(new.splitlines(), 1) if l.strip() and l.strip() not in before]


def head_version(path):
    d = os.path.dirname(os.path.abspath(path))
    r = subprocess.run(["git", "-C", d, "show", f"HEAD:./{os.path.basename(path)}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def patched(patch):
    """Added lines per file in a Codex apply_patch command, minus lines the patch only moves."""
    files, path = {}, None
    for line in patch.splitlines():
        named = re.match(r"\*\*\* (Add File|Update File|Delete File|Move to): (.+)", line)
        if named:
            path = named.group(2).strip()
            files.setdefault(path, ([], []))
        elif path and line[:1] in "+-" and line:
            files[path][line[0] == "+"].append(line[1:])
    return {f: added("\n".join(old), "\n".join(new)) for f, (old, new) in files.items()}


def hook(event):
    tool, inp = event.get("tool_name", ""), event.get("tool_input") or {}
    if tool == "apply_patch":
        found = [p for f, lines in patched(inp.get("command", "")).items() for p in problems(f, lines)]
        return {"decision": "block", "reason": "No comments (HOW-I-WORK.md):\n" + "\n".join(found[:10]) + "\n" + HOW} if found else None
    path = inp.get("file_path", "")
    if tool in ("Edit", "replace"):
        lines = added(inp.get("old_string", ""), inp.get("new_string", ""))
    elif tool == "MultiEdit":
        lines = [x for e in inp.get("edits", []) for x in added(e.get("old_string", ""), e.get("new_string", ""))]
    elif tool in ("Write", "write_file"):
        lines = added(head_version(path), inp.get("content", ""))
    else:
        return None
    found = problems(path, lines)
    if not found:
        return None
    return {"decision": "block", "reason": "No comments (HOW-I-WORK.md):\n" + "\n".join(found[:10]) + "\n" + HOW}


def diff(base):
    r = subprocess.run(["git", "-c", "core.quotepath=off", "diff", "-U0", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", f"{base}...HEAD"], capture_output=True, text=True, errors="replace", check=True)
    files, path, n = {}, None, 0
    for line in r.stdout.splitlines():
        if line.startswith("+++ "):
            path = line[6:].rstrip("\t") if line.startswith("+++ b/") else None
        elif line.startswith("@@"):
            n = int(re.search(r"\+(\d+)", line).group(1))
        elif path and line.startswith("+"):
            files.setdefault(path, []).append((n, line[1:]))
            n += 1
    return [p for f, ls in files.items() for p in problems(f, ls)]


def tracked():
    names = subprocess.run(["git", "ls-files", "-z"], capture_output=True, text=True, check=True).stdout.split("\0")
    found = []
    for name in filter(os.path.isfile, names):
        try:
            text = open(name, encoding="utf-8").read()
        except (UnicodeDecodeError, OSError):
            continue
        found += problems(name, list(enumerate(text.splitlines(), 1)))
    return found


def main():
    if sys.argv[1:2] in (["--diff"], ["--all"]):
        found = diff(sys.argv[2]) if sys.argv[1] == "--diff" else tracked()
        print("\n".join(found + [HOW]) if found else "no comments ok")
        return 1 if found else 0
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    out = hook(event)
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
