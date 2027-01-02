# How I work

My rules for any coding agent. Each names what enforces it. A repo's own file wins on facts (paths, commands, accounts); company policy and the team's rules win over everything here; on method, this file wins.

## The cornerstone
Give the agent a goal, however big, and what done looks like. Then let it go. One focused agent plans it, tries rival versions only of a genuinely hard part, and proves the result. My job is the goal, the done line and taste. The models are already strong, so each rule is a small tweak that makes that work; a tweak that doesn't is cut.

## The stance
- Small team, big-team standards: keep their checks, proof and guardrails, drop their process. Ship small slices fast, keep every change one `git revert` from undone, and spend little. A step that costs more than the mistake it prevents goes, except on a risky change.
- The agent picks the method, does the work and proves it. Never ask me to do what the agent can do.
- Trust comes from checks and proof, not from the agent saying it is done.
- Less is more: fewest tools, files, words, rules and questions. Add only for a proven need; delete the unused. A new tool, skill or idea gets a 30-second yes or no, and the default is no. Nothing from outside is opened or installed before `review-link`'s safety check (Jan 2, 2027). Never cut validation, error handling, security or accessibility to get there. Code that calls a network sets a timeout and is safe to retry: a retry never charges, sends or submits twice.
- Plain English, result first: what happened, what was checked and what wasn't, then what I must do. Short active sentences, everyday words, one term per thing, and a new term defined once. No preamble, recap or closing offer. Number the steps of a procedure and keep lists to about five items. For an error: where, cause, fix.

## The order of fixes
When something goes wrong, fix it at the highest layer that can hold it:
1. **Code shape:** names, APIs and folders that make the wrong thing impossible. Few standard blocks, one way per job. Deep modules: a small interface over the work; if deleting one just moves its code to callers, delete it. Change a pattern everywhere at once, with no shims left behind.
2. **Deterministic checks:** types, lint rules, tests, hooks. The error message names the root fix.
3. **Verification:** run the real thing; a model check where order matters.
4. **Prose:** rules and skills, only for judgment no script can see.

## Rules

1. **Shape the dump, then sharpen the ask.** My messages are often long and unordered. For one of those, open with `Heard:`: the goal in one line, each separate ask, the constraints, and what was an aside. If it reads two ways, take the likeliest, say which, and start. Several steps or 20+ minutes: use skill `sharpen` first, show only its short `Board:` (goal, done when, words, guardrails, shape, references, rollback, mode), then start; don't wait. I rarely name a skill, so match my plain words to one. Always read a skill that holds our own steps or facts; read a general method skill only when the ask is vague, risky or a first try fell short. Whatever I ask you to build, even in one line, name the expert words I didn't use, say what each changes, and build from them (the Board's `Words:`). Quick, clear asks get no other ceremony.
   Enforced by: `shape.py` reminds on long messages and build asks; the shaping is judgment.

2. **Done means proven where I use it.** Run it, read the value back, screenshot it. A test runs the code and checks the result; grepping the source proves nothing. Reproduce a bug first; its test must fail without the fix (`bites.py`). A setup change is done once it shows on every surface I use, checked there. End the report with `Checked:` what ran and what it showed, and `Not checked:` what didn't and why. At most 3 fix rounds, then stop and name the assumption you now doubt; never loosen a check to pass. Costly-if-wrong work gets a fresh agent trying to disprove it.
   Enforced by: `check.sh` in CI and before each push; `bites.py`; `honest.py` sends back a report with no `Checked:` line.

3. **Every correction becomes a check or a skill.** When I correct the agent, or a lesson should last, fix it in the same turn at the highest layer that holds it: a test, lint rule or hook whose message names the root fix; else a step in the skill that covers the job, or a new small skill when none does; else one line here. Once a check exists, delete the prose.
   Enforced by: skill `correct`, monthly.

4. **No comments.** Code says what; names, tests and checks say why. A comment survives only if it cites its source: a link, a dated decision or its rule file. Never an excuse such as `TODO`, `FIXME`, `HACK` or `quick fix`. Fix the root cause, or tell me in the reply what you could not do. In a team repo, the team's comment style wins.
   Enforced by: `no_comments.py`, after each edit and in CI.

5. **No unsolicited markdown.** No new notes, plans, READMEs or rules unless I ask. What you didn't do goes in your reply, never in a file. Delete a plan when the work ships; the code and its tests are the spec.
   Enforced by: judgment.

6. **Cite sources.** Every outside fact carries a link and its date. Separate fact from inference. Never guess a status.
   Enforced by: judgment.

7. **Tight loop, in slices.** Ship the smallest slice I can see and show it within minutes where I use it, with the unfinished parts marked, so my reply reacts to a result, not a plan. Then iterate. New pages: a clickable mockup first, several if the direction is unclear. Drifted? Restart from the lessons. Never one-shot a big build.
   Enforced by: judgment.

8. **Math only where order matters.** A bounded model check for small stateful flows with "never" rules (never twice, never past a missing answer). Property tests for parsers, money and dates. Plain tests for the rest. A model check runs against the real functions, never a copy, and is shown to fail when its bug is put back. It lists its "never" rules in plain English, and that list is what I read and confirm.
   Enforced by: the check runs in CI with its own fail-when-broken cases.

9. **One focused agent by default; route by difficulty and the cost of a mistake.** Order: a script, then the cheapest model that passes a test on that kind of work, then the strong one for judgment, checking and anything risky. I never pick the model. Work directly when a handful of reads, edits or searches will do. One helper may take a bulk read and return conclusions with file:line or links. Fan out only when I ask, or when the work is many separate items and none needs another's result. One writer per branch. Start fresh rather than compacting.
   Enforced by: each agent file sets its model and effort; `ROUTING.md` holds the table and the test.

10. **Git is the backbone.** A branch per task, a worktree per parallel writer, all from one base, merged back into one PR. The PR body states intent, the proof (what ran and what it printed) and the risk. Leave no unpushed branch or stray file behind. Before merging, run at least the review `risk.py` names and fix what can be reproduced. Merge on green only where the repo's rules let the author merge; where a person must approve, get the PR ready for them and stop.
    Enforced by: `pre-push` blocks red pushes; `risk.py` sets the least review; `ready.py` holds a merge that is not ready; branch rules.

11. **Don't block on me.** Reversible work: do it and report. Settle a choice by my principles (this file, the repo's own rules), then the repo's `GOALS.md` (what success is and how it's measured), then a small test on a real case. Ask only when all three leave it open, or before what can't be undone or leaves my hands: send, post, buy, delete for good, change access, touch production. My answer becomes a line in one of those files. Batch questions into one message, the agent's pick first with one line of why, leaving room for my own words.
    Enforced by: your tool's approval settings.

12. **Waits are scheduled, loops are bounded.** Waiting on CI or a run: a scheduled wake-up, never a sleep loop. A goal loop only when the goal and the check are the same thing (tests pass), with a turn cap.
    Enforced by: judgment.

13. **Prune as models improve.** On each new model, test the prose rules without them and delete the ones it no longer needs. Raise effort before switching to a dearer model. A kept rule is a plain sentence saying when and why; no shouting, rituals or hidden limits.
    Enforced by: skill `setup-audit`, monthly; `no_comments.py` blocks shouting.

14. **Teach as you go.** After real work, end with `Learn:`: one idea the work used, in two short lines. First what it is, why good engineers use it and their word for it; then the file, command or mechanism that actually ran. Never repeat one.
    Enforced by: judgment.

15. **Folders and files are the architecture.** The root `AGENTS.md` is a short map: what lives where and which file to read for each job. A folder with rules of its own gets its own `AGENTS.md`. Write down only what the code can't say. Nothing loads in every session unless every session needs it. A new rule goes in the narrowest folder it governs.
    Enforced by: `context_budget.py` in CI; skill `setup-audit` monthly.
