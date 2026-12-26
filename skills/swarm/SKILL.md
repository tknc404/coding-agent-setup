---
name: swarm
description: Run a swarm of subagents on one goal, each writer on its own branch and worktree from the same commit, merged back into one PR. Picks the shape, budgets and verifies. Use when the user says swarm, fan out, parallel agents, use a workflow, or a task is many separate items that don't depend on each other.
---

# Swarm

A swarm is subagents working toward one goal: they fan out, or focus on one hard thing, then come back together as one result. It works the same in any harness (Claude Code, Codex, Cursor, a shell), because the backbone is plain Git. `swarm.sh` is the Git side; for the agent side see `swarm` and `arena` in [pstack](https://github.com/cursor/plugins/tree/main/pstack).

## 1. Pick the shape (lightest that fits)
The default is one focused agent (HOW-I-WORK.md rule 9; Dec 23, 2026). Swarm only when the user asks for it, or when the work is many separate items and none needs another's result. A big task is not a reason by itself.

| Task | Shape | How |
|---|---|---|
| Everything else: one thread of reasoning, a big task whose parts affect each other, edits to shared files | Solo | Do it in the main session. Most coding is this. |
| 2-8 independent reads (sources, folders, logs, angles) | Fan-out | Several subagent calls in one message, the `researcher` role (it sets its own model), each returns only the conclusion with file:line or links. All read the same pinned commit. |
| Changes in separate areas, or rival takes on one hard change | Parallel writers | Git flow below: one branch and worktree per writer. |
| 8 or more items, or a fan-out you'll repeat | A script that starts one `codex exec` per item, or your tool's own command for a run without a chat | Cap how many run at once. Say the count and rough cost first. |

Two ways to swarm: **fan out** (each agent owns a different slice; merge all) or **race** (several agents attempt the same thing). Before a race starts, write down how the winner is picked: `first pass` (first that passes the check), `rank all`, or `best-of`. For best-of on a hard artifact, use pstack's `arena` method (hidden rubric, rivals on different angles, fresh judge, graft the best ideas onto one base; never average).

## 2. Git flow (every swarm that writes)
`swarm.sh` beside this file does the Git part for any harness; run it from the repo.
1. **Same start.** Commit or stash first. `swarm.sh start <task> <agent>...` pins the current commit as base, makes the integration branch `swarm/<task>`, and one branch `swarm-<task>/<agent>` with its own worktree per agent (paths printed).
2. **Own lane.** Each agent works only in its worktree path, owns named files, commits small with clear messages, runs the tests there, and hands back: branch, what changed, test output, open questions. Never two agents on one file in fan-out mode. An agent can't see its siblings' work, so a task that needs it (docs for new code, wiring the parts together) is a second wave after the merge.
3. **Check.** `swarm.sh status <task>` shows commits and files per agent and flags any file two agents changed.
4. **Come back together.** `swarm.sh merge <task> "<test command>"` merges each branch into `swarm/<task>` one at a time and runs the tests after each. A branch that conflicts or breaks the tests is skipped and named: fix it in its worktree (or send it back to its agent) and run merge again.
5. **One result.** A fresh agent that saw none of the work reviews `git diff <base> swarm/<task>` and tries to disprove it. Push only `swarm/<task>` (or the branch the harness requires) and open one PR whose body lists each agent branch, what it did, and the test output. Merge per the repo's rules.
6. **Tidy.** `swarm.sh clean <task>` removes the worktrees and agent branches; the result branch stays.

## 3. Brief each agent like a stranger
Each subagent starts cold. Give it: the goal, what is already known, its worktree path and the files it owns, the test command, what to hand back (format, length cap), and what not to do (no pushes, no installs, no edits outside its worktree). Same brief shape for each sibling, so they share the prompt cache. Every report opens with `PASS`, `ISSUES` (every provable issue, not just the first) or `BLOCKED`, plus evidence: the commit it checked and the command it ran. A report without evidence is respawned once; a second miss is a gap, and a gap never counts as a pass.

## 4. Budget before you launch
Up to 8 helpers at once: go, and report the count and tokens after. More: say the count and rough cost first. Each helper does its own model work, so a swarm always costs more than one agent. In Codex the cap is `agents.max_concurrent_threads_per_session`.

## 5. Report
The shape used, how many agents, which branches merged or were skipped and why, test output on the merged result, the PR link, and what was not checked. Subagent reports are claims: spot-check the load-bearing ones yourself.
