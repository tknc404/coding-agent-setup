#!/usr/bin/env python3
"""Put this setup where Codex looks for it. Shows the plan; add --write to do it.

install.py [--write]

Copies checks/ and vault/ to <codex home>/setup, the agent roles to <codex home>/agents, the skills to ~/.agents/skills,
and writes AGENTS.md and hooks.json in the Codex home, with SETUP replaced by the real path.
Never: change or delete a file that already exists and differs, or add files to a skill folder that is not this one. Those are listed as KEPT, to be merged by hand.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CODEX = os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex")
SKILLS = os.path.expanduser("~/.agents/skills")
SETUP = os.path.join(CODEX, "setup")


def raw(path):
    with open(path, "rb") as f:
        return f.read()


def quoted(text):
    """Point SETUP/ at the installed copy, in quotes when that path has a space."""
    here = SETUP.replace(os.sep, "/")
    return re.sub(r"SETUP/[\w./-]+", lambda m: f'"{here}{m[0][5:]}"' if " " in here else here + m[0][5:], text)


def theirs(path):
    """The skill folder this file belongs to, when a skill of that name is already there and is not this one."""
    if not path.startswith(SKILLS + os.sep):
        return None
    name = os.path.relpath(path, SKILLS).split(os.sep)[0]
    main = os.path.join(SKILLS, name, "SKILL.md")
    return main if os.path.exists(main) and raw(main) != quoted(read(f"{HERE}/skills/{name}/SKILL.md")).encode() else None


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def tree(name):
    for base, dirs, files in os.walk(os.path.join(HERE, name)):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            path = os.path.join(base, f)
            yield os.path.relpath(path, os.path.join(HERE, name)), read(path)


def hooks():
    config = json.loads(read(f"{HERE}/codex/hooks.json"))
    for groups in config["hooks"].values():
        for hook in (h for g in groups for h in g["hooks"]):
            script = os.path.join(SETUP, *hook["command"].split("SETUP/")[1].split("/"))
            hook["command"] = f'"{sys.executable}" "{script}"'
    config["description"] = "Checks from coding-agent-setup. Trust them in /hooks."
    return json.dumps(config, indent=2) + "\n"


def wanted():
    files = {os.path.join(SETUP, part, rel): text for part in ("checks", "vault") for rel, text in tree(part) if not rel.startswith("test_")}
    files |= {os.path.join(CODEX, "agents", rel): text for rel, text in tree("codex/agents")}
    files |= {os.path.join(SKILLS, rel): quoted(text) for rel, text in tree("skills")}
    files[os.path.join(SETUP, "ROUTING.md")] = read(f"{HERE}/ROUTING.md")
    files[os.path.join(CODEX, "AGENTS.md")] = read(f"{HERE}/HOW-I-WORK.md") + "\n" + quoted(read(f"{HERE}/codex/AGENTS.global.md"))
    files[os.path.join(CODEX, "hooks.json")] = hooks()
    return files


def main():
    write = "--write" in sys.argv[1:]
    kept = 0
    for path, text in sorted(wanted().items()):
        if os.path.exists(path) or theirs(path):
            same = os.path.exists(path) and raw(path) == text.encode()
            kept += not same
            print(f"{'SAME' if same else 'KEPT'}  {path}")
            continue
        print(f"{'WROTE' if write else 'WOULD WRITE'}  {path}")
        if write:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            if os.path.basename(path) == "pre-push" or path.endswith(".sh"):
                os.chmod(path, 0o755)
    print(f"{kept} existing files differ and were left alone: merge them by hand." if kept else "Nothing existing was in the way.")
    if os.path.exists(os.path.join(CODEX, "AGENTS.override.md")):
        print("AGENTS.override.md exists, so Codex ignores AGENTS.md: merge the rules into the override file, or remove it.")
    if not write:
        print("Nothing was changed. Run again with --write.")


if __name__ == "__main__":
    main()
