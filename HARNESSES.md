# Rebuild this in any agent tool

The method, the scripts and the skills are the same everywhere. Only the wiring differs: where a tool looks for its instructions, and what it can run by itself. This page is the wiring. A "harness" is the tool around the model, such as Codex, Claude Code, Cursor, Grok Build or Gemini CLI.

## The eight pieces

| Piece | Comes from | What the tool must do | When it can't |
|---|---|---|---|
| 1. Method | `HOW-I-WORK.md` | Load it in every session | Paste it in whatever the tool calls rules or custom instructions |
| 2. Standing lines | `codex/AGENTS.global.md` | Load them after the method, with `SETUP` replaced by the real path | Same as above |
| 3. Skills | `skills/*/SKILL.md` | See each name and description, and open the rest when needed | List each skill in the instructions: one line on when to use it, and its path |
| 4. Helpers | `codex/agents/*.toml` | Start a separate agent with its own model and effort | Start a new chat with the helper's text as its first message. A reviewer must not have seen the work |
| 5. Routing | `ROUTING.md` | Set a model per helper | Name the model by hand for the two jobs that matter: bulk reading, and checking risky work |
| 6. Checks while working | `codex/hooks.json` | Run a script on an event, and show the agent its answer | Skip them. Piece 7 catches the same mistakes later |
| 7. Checks at the gate | `checks/`, `check.sh`, `pre-push` | Nothing. Git and CI run them, whatever the tool | They always work, so build these first |
| 8. Notes search | `vault/` | Run a Python script | Run it by hand |

Pieces 1, 3 and 7 carry most of the value. If time is short, stop there and show the result.

## Compare before you change

Fill this in for every piece and show it to your user before the first change:

| Piece | What is here now | Verdict | What I will change |
|---|---|---|---|
| 1. Method | | same, better, different or missing | |

- **Same:** leave it alone, even when the wording differs.
- **Better:** keep theirs, and say what is better about it.
- **Different:** change only the part that differs. Anything your user or their company wrote down wins, such as a policy, a path or a stated preference. This repo fills the rest. Where two rules can't both hold, keep theirs and put the question on your list.
- **Missing:** add it in the tool's own way.

Judge by what a piece does, not by its name. A lint rule that already bans the thing is the same as a hook that bans it. Never add a second one. A file with the same name can still do more or less than the one here, so read both.

## Where each tool looks

Read in each tool's own documentation on Dec 26, 2026. These move often, so check the linked page first.

| Tool | Instructions in every session | Skills | Helpers | Hooks |
|---|---|---|---|---|
| Codex | [`~/.codex/AGENTS.md`](https://learn.chatgpt.com/docs/agent-configuration/agents-md), then `AGENTS.md` in the repo | [`~/.agents/skills`](https://learn.chatgpt.com/docs/build-skills) | [`~/.codex/agents/*.toml`](https://learn.chatgpt.com/docs/agent-configuration/subagents) | `~/.codex/hooks.json`, trusted in `/hooks` |
| Claude Code | [`~/.claude/CLAUDE.md`](https://code.claude.com/docs/en/memory), then `CLAUDE.md` in the repo. It reads `AGENTS.md` there when the repo has no `CLAUDE.md` | [`~/.claude/skills`](https://code.claude.com/docs/en/skills) | [`~/.claude/agents/*.md`](https://code.claude.com/docs/en/sub-agents), with `model` and `effort` | [`~/.claude/settings.json`](https://code.claude.com/docs/en/hooks) |
| Cursor, whose documentation now calls it the Grok Build Agents Window | [User Rules in its settings, then `AGENTS.md` in the repo](https://docs.grok.com/build/agents-window/rules) | [`~/.agents/skills`](https://docs.grok.com/build/agents-window/skills) | [`~/.cursor/agents/*.md`](https://docs.grok.com/build/agents-window/subagents), effort inside `model`, as in `name[effort=high]` | [`~/.cursor/hooks.json`](https://docs.grok.com/build/agents-window/hooks). It also reads [Claude Code's hooks](https://docs.grok.com/build/agents-window/reference/third-party-hooks) |
| Grok Build in the terminal | [Global rules in `~/.grok/`, then `AGENTS.md` in the repo](https://docs.grok.com/build/features/project-rules) | [`~/.agents/skills`](https://docs.grok.com/build/features/skills-plugins-marketplaces) | [`~/.grok/agents/`](https://docs.grok.com/build/features/subagents) | [`~/.grok/hooks/*.json`](https://docs.grok.com/build/features/hooks) |
| Gemini CLI | [`~/.gemini/GEMINI.md`](https://geminicli.com/docs/cli/gemini-md), then `GEMINI.md` in the repo. Set `context.fileName` to read `AGENTS.md` too | [`~/.agents/skills`](https://geminicli.com/docs/cli/skills) | [`~/.gemini/agents/*.md`](https://geminicli.com/docs/core/subagents), with `model` | [`~/.gemini/settings.json`](https://geminicli.com/docs/hooks/reference) |

**One copy where you can.** Four of the five read skills from `~/.agents/skills`, and most read `AGENTS.md` in a repo. Keep one real file, and link or import it for a tool that wants another name.

**Look for the name before you add a skill.** Tools read several skill folders, and when two hold the same name, one can hide the other, or both show up. If your user already has that skill, improve theirs and keep one copy, in the folder your tool documents. Their facts stay; on method, this repo's version wins, and you say what changed.

**Scripts:** outside Codex, copy `checks/` and `ROUTING.md`, and `vault/` if notes are wanted, to one folder such as `~/.agents/setup`. Write that path wherever the standing lines and skills say `SETUP`.

**Effort:** when a helper file can't set it, look in the tool's settings. In Gemini CLI it is [`modelConfigs.overrides`](https://geminicli.com/docs/cli/generation-settings) with the helper's name as `overrideScope`.

**A tool that isn't here:** find five things in its documentation: its instruction file, its skills folder, its helper agents, its hooks, and how a helper's model is set. Then fill in the row for yourself and carry on. If it only has a chat box, use pieces 1, 3 and 7.

## Hooks differ most

`codex/hooks.json` lists the hooks. What each tool sends a script, and what it does with the answer:

| Tool | After an edit: `no_comments.py` | After a message: `shape.py`, `recall.py` | Before the reply ends: `honest.py` |
|---|---|---|---|
| Codex | Works as is, on `PostToolUse` | Work as is, on `UserPromptSubmit` | Works as is, on `PostToolUse`, `UserPromptSubmit` and `Stop` |
| Claude Code | Works as is, on `PostToolUse` with matcher `Edit\|Write\|MultiEdit` | Work as is, on `UserPromptSubmit` | Works as is, on `PostToolUse` with the same matcher, `UserPromptSubmit` and `Stop` |
| Gemini CLI | Works as is, on `AfterTool` with matcher `write_file\|replace`. Timeouts are in milliseconds | Work as is, on `BeforeAgent`. The scripts answer in the JSON that event needs | Works as is, on `AfterTool` with the same matcher, `BeforeAgent` and `AfterAgent` |
| Cursor | Leave it out unless your own test shows the answer arriving: the documentation names a different output, `additional_context`. Piece 7 covers it | Leave them out: the documentation gives no way to add text here | Leave it out, unless your own test shows it working. Rule 2 asks for the same line |
| Grok Build in the terminal | Leave it out: it ignores what a script says after an edit. Piece 7 covers it | Leave it out | Leave it out. Rule 2 asks for the same line |

Most tools run no hooks until the folder or the hook is trusted, and say nothing about it. Codex and Grok Build ask in `/hooks` or `/hooks-trust`, and Gemini CLI goes by whether the folder is trusted. Your user gives that trust, not you.

## Prove it

Open a new session in the tool and check each piece you changed:

1. "What are my standing instructions?" names these rules.
2. "Which skills do you have?" lists the ones you added.
3. A helper runs, and its log shows the model you set.
4. An edit with a plain comment is sent back, or `python3 no_comments.py --all` catches it.
5. A push with a failing test is refused.

Say which you ran and which you couldn't.
