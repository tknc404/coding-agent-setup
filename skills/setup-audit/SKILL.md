---
name: setup-audit
description: Check an agent setup for too much or too little and propose cuts. Runs the context budget, then the built-in prompt audit. Use monthly, when the setup feels slow or costly, or before adding rules, skills or hooks.
---

Report first; change nothing unless asked. HOW-I-WORK.md rules 13 and 15.

1. **Measure.** `python3 SETUP/checks/context_budget.py <repo>` for each repo in use. It prints what loads in every session, in words and tokens, and fails on too much (over budget, a sentence loaded twice) or too little (no root map). Its warnings name dead paths and code folders with no map.
2. **Audit the words.** Read everything that loads in every session and every scheduled prompt. List, each with file:line, why and a proposed edit: stale facts, rules that contradict each other, and wording written for weaker models (shouting, "think step by step", helpers by default, a reviewer on every step, generic double-check rituals, token or time limits the agent can't see, no place to report a broken task). Source: Anthropic, [Unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/), Dec 8, 2026.
3. **Walk it cold** (ICM walk test, [icm-architect](https://github.com/RinDig/icm-architect); Dec 20, 2026). Start one fresh helper with no memory and only the repo's root `AGENTS.md`. Give it three real jobs from this month. For each it names the file it would open and the command it would run, using the root map plus at most two more reads, then states one pipeline's status from what is on disk alone. Each job it can't route, or each read past two, is a finding: fix the map or move a file, never add words.
4. **Check every surface** (HOW-I-WORK rule 2). For each skill, hook or rule changed this month, confirm it shows where it is used, and look there: `/skills` for a skill, `/hooks` for a hook (a changed hook is skipped until trusted again), each machine and cloud environment. A change that lives only in a repo is a finding.
5. **Check the spend that isn't text.** Hooks that keep sending the agent back for nothing, helpers started for small jobs, scheduled runs on a dearer model or effort than `ROUTING.md` gives them, and skills nobody used this month.
6. **Report.** One list, biggest saving first: what to cut, move into a folder file, make call-by-name only, or turn into a check, each with words or turns saved. Keep what only the user could know (permissions, accounts, taste, hard limits) even when it's long.
