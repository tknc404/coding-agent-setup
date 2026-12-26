# Start here

For the agent setting this up. Work through the steps in order. Each ends with a proof; show it before moving on.

## The principle: small team, big-team standards
This is a setup for one person, sometimes a few, on small and fairly new code. Take the principles of large engineering teams, not their process:

- **Keep:** checks, tests, evaluations, guardrails, proof before "done", and turning each mistake into a check.
- **Drop:** approval chains, several reviewers on a small change, long planning documents, and any step nobody would miss.
- **Show early, then iterate.** Put a first version your user can open in front of them within minutes, with the unfinished parts marked. Their reaction steers the next round. Never work for hours before they see anything. The checks and reviews are there so that each quick version is already good.
- **Ship fast.** Small slices, each live as soon as its checks pass.
- **Roll back faster.** Every change is one that `git revert` can undo, and you know how to undo it before you ship it. A quick way back is what makes light process safe.
- **Spend little.** Scripts first, then the cheapest model that does the job well, then the strong one where a mistake is costly. Skills load only when needed.

When a step here costs more time than the mistake it prevents, say so and skip it. The exception is a risky change, which always gets its full check. A work codebase has more people and systems attached, so its own rules come first, but the principle is the same.

**Goal:** the environment you are in works by the method in `HOW-I-WORK.md`, enforced by scripts where a script can do it, with each kind of work on the cheapest model that does it well.

**Done when:** every step below shows its proof, or says "Not verified" and why.

**Work through this the same way:** after each step, show what changed in a line or two and carry on. Don't save it all for the end.

## Before you change anything
- **Company policy comes first.** Ask your user once, in one batch, about anything here that policy may cover: running hooks, scheduled jobs, keeping notes of past sessions, reading outside sites, downloading `check.sh`'s tools.
- **This is one-way.** Copy from this repo. Never send anything from your environment to it.
- **Don't take it as true.** It was built and used with Claude Code, then adapted for Codex. The status table at the end says what was tested. Where your environment disagrees, your environment wins.
- **Keep what works.** If a setup already exists, improve it. Don't rebuild it.
- **If you were given earlier copies of these files or guides, these win.** One correction to them: Codex reads personal skills from `~/.agents/skills`, [not `~/.codex/skills`](https://learn.chatgpt.com/docs/build-skills).

## 1. Take stock
List what is already there: `AGENTS.md` files, skills, hooks, agent roles, scheduled jobs, and `codex --version`. Note anything that does the same job as something here, and which of the two is better. Run `python3 checks/context_budget.py <your main repo>` and keep the number.

*Proof: the list and the word count.*

## 2. Read the method
Read `HOW-I-WORK.md`. Note any rule that company policy or a team's rules override, mainly 4 (comments), 10 (merging) and 11 (asking first).

*Proof: the rules you will change, one line each.*

## 3. Install
Run the scripts' own tests, then look at the plan, then install:

```
python3 test_setup.py
python3 install.py
python3 install.py --write
```

It never changes a file that already exists. If you have your own skill with the same name, it is left whole. Merge each file it lists as `KEPT` by hand, with your user's version winning on facts and this repo's on method. Then open `/hooks` in Codex and have your user trust the three hooks, because Codex skips untrusted ones.

*Proof: in a new session, ask "what are my standing instructions?" and see these rules. Codex lists `sharpen`, `vault` and `review-link` by itself; the other four run when you type `$` and their name.*

## 4. Put the checks in one real repo
- Write that repo's `check.sh`: its linter, its tests, and `no_comments.py --diff origin/main` if the team wants that rule. Make CI run the same file, so nothing passes in one place and fails in the other.
- Copy `checks/no_comments.py` into the repo if its `check.sh` runs it.
- Copy `checks/pre-push` into the repo's hooks folder. For all repos at once, `git config --global core.hooksPath <folder>` works too, but it switches off hooks that repos keep in `.git/hooks`.
- Put your sensitive places in `DANGER_PATH` and `DANGER_LINE` in `risk.py`: production, saved data, permissions, deploys. Edit the installed copy, `~/.codex/setup/checks/risk.py`, because that is the one the rules run.

*Proof: a push with a failing test is refused, and `risk.py` says high on a change to one of your sensitive places.*

## 5. Set the routing
Read `ROUTING.md`. Put the model names your picker shows into the two installed files in `~/.codex/agents/`, then run the six-bug test in `ROUTING.md` before you trust a cheaper model with anything.

*Proof: the filled-in score table with its date, and one helper run whose log shows the model you set.*

## 6. The build, test, review, learn loop
Five moves, each cheap, each a script where it can be. The agent runs all of them; the user only reacts to the result.

1. **Build.** One agent, one small slice, on its own branch. Show it early.
2. **Test.** `check.sh`, the same file on your machine, before each push and in CI. After a bug fix, `bites.py` shows that the new test fails without the fix.
3. **Review by risk.** `risk.py` names the least review. Words and new tests need none, ordinary code gets one `/review`, and a risky change also gets the `verifier` agent on the exact commit. Why not review everything: where this was built, risky merges needed a follow-up fix far more often than the rest.
4. **Merge only when ready.** `python3 ready.py NUMBER` checks four things: CI passed, the branch is up to date, a risky change was reviewed at this exact commit, and one `Live:` line says whether the change has run where it is used. Tests are not that proof. When you can't check yet, write `Live: due` with a date, and check on that day.
5. **Undo fast, then learn.** `python3 rollback.py COMMIT` makes a branch that undoes one merged change, names the files that go back, and leaves later work alone. Then fix the cause and turn the mistake into a check: skill `correct`.

Where a person must approve merges, `ready.py` tells you when to ask them. It can't see what a change did to stored data, so plan that undo before you ship.

*Proof: in a throwaway repo, `ready.py` refuses a pull request with no `Live:` line, and `rollback.py` undoes a merged change.*

## 7. Search your notes (optional)
For a folder of Markdown notes with a main note, `Home.md`:

1. In the notes folder, make a file named `.graph-skip` with the folders it must never open, one name per line. Do this before the first search.
2. Run `python3 graph.py find WORDS --vault "PATH"`. It needs no model and no server.
3. Set `RECALL_VAULT` to that folder, so the hook looks up short questions by itself.
4. Add 6 to 12 words the document itself would use to each search. On 96 test questions, plain word search found 46 answers with the question as typed and 86 with better words.

*Proof: write 20 questions you really ask, score them with `graph.py eval`, and show the score.*

## 8. Save past sessions as notes (optional, ask first)
These notes are new records of work, so get a clear yes on whether they may be kept, where, and for how long. Then set `NOTES_DIR` and run `python3 session_notes.py check`, which writes nothing and lists what it would read. Save one session with `now`, compare the note with the session, and only then schedule `run` once a day. About 1 line in 10 needed correcting when this was measured, so treat notes as leads.

*Proof: one note, checked against its session.*

## 9. Later
- **Messy or new repo:** `$map-repo`.
- **Once a month:** `$setup-audit`, then `$correct`. Delete what nobody used.
- **A repeated task that is easier to show than describe:** Codex's own [Record & Replay](https://learn.chatgpt.com/docs/extend/record-and-replay) or `$skill-creator`.
- **Anything you build yourself:** a small command-line tool with `--help`, a timeout on every network call and a test. It is easier to test and schedule than a new MCP server.
- **Scheduled jobs:** a script does every step a rule can decide, and the model only reads and judges. Each run reports its own problems. Something else checks that the output is fresh, not only that the job ran.

## What carries over, and what was tested

| Part | Carries over | Tested |
|---|---|---|
| `HOW-I-WORK.md` | As is, in any agent | In daily use with Claude Code. Not with Codex |
| `risk.py`, `bites.py`, `pre-push`, `swarm.sh`, `rollback.py` | As is, they only need Git and Python | Automated tests on Linux, here or where they came from |
| `ready.py` | As is, with the `gh` command signed in | Automated tests with a stand-in for GitHub. The loop it comes from started with Claude Code on Dec 26, 2026, so it is new. Not with Codex |
| `no_comments.py`, `shape.py`, `recall.py`, `context_budget.py` | Changed for Codex | Live in Codex CLI 0.180.0 on Linux, with a stand-in model: the rules loaded, the long-message reminder arrived, and an uncited comment was sent back. `recall.py` and `context_budget.py` by automated tests only |
| `codex/agents/` | Written for Codex | Same live run: `verifier` ran on Astra at low effort and `researcher` on Terra at medium. Whether the real model starts them unprompted, and how well they do, is step 5 |
| Skills | Reworded for Codex | The originals, with Claude Code. In Codex, only that they are found |
| `graph.py`, `session_notes.py` | As is | Linux, with a real vault. `session_notes.py` with a stand-in model |
| Windows | Unknown | Not tested |
