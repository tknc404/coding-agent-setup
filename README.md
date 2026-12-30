# coding-agent-setup

How I set up coding agents: the method, the scripts that enforce it, which model does what, and where the ideas came from. Hand it to any coding agent, and it rebuilds the same way of working in its own tool, changing only what is missing or different.

## Copy this into any agent
The same prompt works the first time, on a half-finished setup, and every time you want the newest version. Run it where the agent can reach your home folder, inside your main repo if you have one.

Before you walk away, check your agent's permission setting. It needs to write to your home folder and reach GitHub. Codex starts out asking first, so either allow both for this one chat, if your company permits it, or stay for the first few approvals.

```
Bring your setup to the state described in https://github.com/tknc404/coding-agent-setup, in one go.

1. Get the newest version: clone it to ~/.agents/coding-agent-setup, or pull if it is already there. If that folder is an unpacked ZIP, use it as it is and say so. Read START-HERE.md and follow every step in order, to the end.
2. Start from whatever is here now: nothing, an older version, or pieces I gave you before from emails or files. Compare first. Add what is missing, replace what is out of date, and leave what already does the job.
3. Before you list or open any of my other files, read my instruction files and skills for folders you must never open, and stay out of them. Keep what is mine: my facts, my company's rules and anything I wrote or changed. Back up a file before you change it.
4. Don't stop to ask me. When something needs my answer, leave it off, carry on with the rest, and put all the questions in one list at the end with your pick first. Never send, publish, merge, spend or delete anything for good.
5. You are done when every step shows its proof, or says "Not verified" and why. End with one table: step, what you found, what you changed, proof. Then list what only I can do.
```

If the agent can't open GitHub, download this repo as a ZIP, unpack it to that folder yourself, and paste the same prompt.

## What is in here

| Look here | For |
|---|---|
| [START-HERE.md](START-HERE.md) | The steps, in order |
| [PROMPTING.md](PROMPTING.md) | For you, not the agent: how to ask, and the three habits worth building |
| [HOW-I-WORK.md](HOW-I-WORK.md) | The method: 15 rules, each with what enforces it |
| [HARNESSES.md](HARNESSES.md) | Where each piece goes in Codex, Claude Code, Cursor, Grok Build, Gemini CLI, or a tool that isn't listed |
| [ROUTING.md](ROUTING.md) | Which model and how much effort, and how to test that |
| [checks/](checks) | The scripts behind the rules |
| [skills/](skills) | Seven skills: sharpen, correct, vault, review-link, map-repo, setup-audit, swarm |
| [vault/](vault) | Search over a folder of notes, and saving past sessions as notes |
| [codex/](codex) | Helper agents, hooks and standing lines, written for Codex and the starting point for other tools |
| [SOURCES.md](SOURCES.md) | The people and repos behind it, and what I took from each |
