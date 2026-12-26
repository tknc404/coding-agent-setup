# Which model, how much effort

Route by two questions: how hard is the work, and what does a mistake cost? Nobody should have to pick a model by hand.

## The table

| Kind of work | Use | Why |
|---|---|---|
| Same answer every time: counting, moving, formatting, validating | A script, no model | Free, and never wrong in a new way |
| Clear, repeated, easy to check, cheap if wrong | The small model, or none | Only if a script can't do it |
| Bulk reading: a repo sweep, long logs, document research | The mid model, medium effort, as a helper | It returns conclusions and the main chat judges them |
| Everyday code and writing | The everyday model at its default effort | This is the main chat |
| Finding bugs, checking risky work, the final call | The strongest model you are allowed, low effort first | A missed bug costs more than the tokens |

Raise effort before moving to a dearer model. When unsure between two rows, take the lower row in the table.

**Never send these down to a cheaper model:** money, sign-ins, permissions, saved data, production, anything that can't be undone.

## How this runs in Codex

- **Helpers route themselves.** Each file in `codex/agents/` sets its own model and effort, and [that value wins](https://learn.chatgpt.com/docs/agent-configuration/subagents) over the main chat's.
- **Codex starts a helper only when told to**, by you or by `AGENTS.md`. `codex/AGENTS.global.md` has the lines that do it.
- **The main chat does not switch by itself.** Set it once in the picker or `config.toml`. The docs suggest [Sol for everyday work](https://learn.chatgpt.com/docs/models).
- **Review size is a script.** `python3 checks/risk.py` reads the change and names the least review it needs: none, low or high. Go higher when a mistake would cost more than its word list knows, never lower. Put your own sensitive places in `DANGER_PATH` and `DANGER_LINE`.

**In another tool:** the table above still holds. Give the `researcher` helper that tool's mid model and the `verifier` helper its strongest one at low effort, and say which names you used. `HARNESSES.md` says where a helper's model is set.

Codex model names on Dec 26, 2026: `gpt-6.3-astra`, `gpt-6.2-sol`, `gpt-6.1-terra`, `gpt-6-luna`. Your picker may show older ones. Use what it shows.

## What was measured, and what wasn't

| Test (Claude models, Dec 25, 2026) | Strong (Opus 5.6) | Mid (Sonnet 5.6) | Small (Haiku 5.5) |
|---|---|---|---|
| Six real, already fixed bugs from [ostack](https://github.com/omaribrahim6/ostack), two runs each: bugs caught | 12 of 12 | 10 of 12 | 5 of 12 |
| Six reading questions on one repo, one run each | all | all | not run |

These are small samples on Claude models. **No Codex model was tested.** The table above is a starting point until you run this:

1. Pick six bugs already fixed in your own repos. Check out the code from just before each fix.
2. Ask each model, twice, to review that code. Don't mention the bug.
3. Count the bugs each one found and the false alarms. Note the tokens.
4. A cheaper model earns a row only when it catches at least as many as the one it replaces. Write the scores and the date here.
5. Do the same with six reading questions whose answers you know, for the `researcher` helper.
