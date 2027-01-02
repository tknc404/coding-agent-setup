## Helpers and checks
These lines are my explicit request to start the named agents. Pick the role and leave its model alone; the role sets it.
- Send bulk reading (a repo sweep, long logs, document research) to the `researcher` agent, one at a time, and judge what it returns. Do small reads yourself.
- Before a merge or a request for review, run `python3 SETUP/checks/risk.py` in the repo and do at least the review it names. On high, also start the `verifier` agent on the exact commit you will merge. Fix only what you can reproduce.
- Right before a merge, run `python3 SETUP/checks/ready.py NUMBER` and merge only the commit it names. To undo a merged change, run `python3 SETUP/checks/rollback.py COMMIT`.
- After a bug fix, run `python3 SETUP/checks/bites.py`. The new test must fail without the fix.
- For past decisions, people's requests or how something was done before, use skill `vault` first.
- When I share a link to a post, reel, repo, video or article, or a skill, package, file or prompt to add, with or without words, use skill `review-link` first. Its safety check comes before you open, run or install anything from outside.
- If `~/.agents/pstack` exists, match my words to its skills and read `harness/pstack/claude-code/skills/NAME/SKILL.md` in it: "sounds like AI" is `unslop`, "explain this" is `teach`, "tear it apart" is `interrogate`, "several versions" is `arena`, "what else breaks" is `blast-radius`, "what did I miss" is `ketchup`, and `reframe` is for when I can't name what I want. The rest are in `poteto-help`.
- Never put a password, key or token in an instruction file, skill, hook, config or prompt. Name the environment variable instead.
- Follow company policy first. Never send work files, code, names or data to an outside site, repo or model that work has not approved.
