#!/usr/bin/env python3
"""Measure what your agent tool loads in every session, and flag too much or too little (HOW-I-WORK.md rule 15).

Usage: context_budget.py [--home DIR] [--file NAME] [--budget WORDS] REPO

Always loaded: AGENTS.md in --home (default ~/.codex) and in REPO; AGENTS.override.md replaces it when present.
In another tool, --home is where it keeps its instructions and --file is their name, such as ~/.gemini and GEMINI.md.
Too much (fails): over the word budget, over Codex's 32 KiB default limit, or the same sentence in both files.
Too little (fails): no root AGENTS.md. Warnings: a path it names that does not exist, a code folder nothing maps,
and a skill that is installed twice.
How Codex finds these files: https://learn.chatgpt.com/docs/agent-configuration/agents-md (read Dec 26, 2026).
"""
import argparse, collections, glob, os, re, sys

CODE = (".py", ".js", ".ts", ".tsx", ".java", ".cs", ".sql", ".html", ".sh", ".css")
CODEX_LIMIT = 32 * 1024
SENTENCE_WORDS = 15


def words(text):
    return len(re.findall(r"\S+", text))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def instructions(folder, name="AGENTS.md"):
    names = (os.path.join(folder, n) for n in (["AGENTS.override.md"] if name == "AGENTS.md" else []) + [name])
    return next((p for p in names if os.path.isfile(p) and read(p).strip()), None)


def sentences(text):
    out = set()
    for line in re.sub(r"`[^`]*`", "", text).splitlines():
        out |= {s.strip(" -*").lower() for s in re.split(r"(?<=[.!?])\s+", line) if words(s) >= SENTENCE_WORDS}
    return out


def dead_paths(text, repo):
    named = re.findall(r"`([\w./-]+/[\w.-]*)`", text)
    return [p for p in named if not p.startswith(("http", "/", "~")) and ("." in os.path.basename(p) or p.endswith("/")) and not os.path.exists(os.path.join(repo, p))]


def unmapped(repo, text):
    for d in sorted(next(os.walk(repo))[1]):
        full = os.path.join(repo, d)
        if d.startswith(".") or d in ("node_modules", "__pycache__") or f"{d}/" in text:
            continue
        if len([f for f in os.listdir(full) if f.endswith(CODE)]) >= 3 and not any(os.path.isfile(os.path.join(full, m)) for m in ("AGENTS.md", "README.md")):
            yield d


def check(repo, home, budget, name="AGENTS.md"):
    files = [p for p in (instructions(home, name), instructions(repo, name)) if p]
    texts = [read(p) for p in files]
    total, fails, warns = sum(map(words, texts)), [], []
    if total > budget:
        fails.append(f"too much: {total} words load in every session, budget {budget}. Move rules into the folder they govern, or into a skill")
    size = sum(len(t.encode()) for t in texts)
    if name == "AGENTS.md" and size > CODEX_LIMIT:
        fails.append(f"too much: {size} bytes, and Codex stops reading at {CODEX_LIMIT} by default (project_doc_max_bytes)")
    if len(texts) == 2:
        fails += [f"too much: the same sentence loads twice: {s[:80]}" for s in sorted(sentences(texts[0]) & sentences(texts[1]))]
    root = instructions(repo, name)
    if not root:
        fails.append(f"too little: no root {name}, so nothing tells the agent what lives where")
    else:
        warns += [f"dead path in {os.path.basename(root)}: {p}" for p in dead_paths(read(root), repo)]
        warns += [f"too little: {d}/ holds code and nothing maps it" for d in unmapped(repo, read(root))]
    skills = glob.glob(os.path.join(repo, ".agents/skills/*/SKILL.md")) + glob.glob(os.path.expanduser("~/.agents/skills/*/SKILL.md"))
    names = collections.Counter(os.path.basename(os.path.dirname(s)) for s in skills)
    warns += [f"skill installed twice: {n}" for n, count in sorted(names.items()) if count > 1]
    return total, [(words(t), p) for t, p in zip(texts, files)], fails, warns


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--home", default=os.environ.get("CODEX_HOME") or "~/.codex")
    p.add_argument("--file", default="AGENTS.md")
    p.add_argument("--budget", type=int, default=4100)
    p.add_argument("repo", nargs="?", default=".")
    a = p.parse_args()
    total, rows, fails, warns = check(os.path.abspath(a.repo), os.path.expanduser(a.home), a.budget, a.file)
    print(f"Always loaded: {total} words (budget {a.budget}, about {round(total * 1.35)} tokens)")
    for line in [f"  {n:5}  {path}" for n, path in rows] + [f"WARN {w}" for w in warns] + [f"FAIL {f}" for f in fails]:
        print(line)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
