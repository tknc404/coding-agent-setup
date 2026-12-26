# coding-agent-setup

A setup for coding agents, to be read and copied from. To set up an environment with it, follow `START-HERE.md`.

- Nothing from the environment you are setting up comes back here: no code, names, paths, data or notes.
- Changing this repo: `./check.sh` is all that CI runs. New checks go in it, and each script's test goes in `test_setup.py`.

## This repo is public
Write every file, commit message, branch name, pull request and comment for a stranger. Nothing may show who the owner is beyond the GitHub login, where they work or live, or anything about their money, health, plans, other projects or the people around them.

- **Before the first commit in a clone:** `git config core.hooksPath .githooks`, `git config leaks.words FILE` (the owner's private word list, which never comes here), and a GitHub noreply address as the author, with `TZ=UTC`. The hooks then run `checks/leaks.py` on each commit and push, and CI runs it again before a merge.
- **Before posting a title, description or comment:** put the text through `python3 checks/leaks.py --text` first. CI sees it only after it is public. Leave out session and project links.
- **What the script can't see is yours to judge:** a story that identifies someone without naming them, a real figure or date from the owner's life, an example copied from real work, a name missing from the list. Invent examples instead.
- **Ship without a pull request.** Some agent hosts add a private session link to every pull request, and GitHub keeps the first version of its text for anyone to read. Push to the one shared branch, `next` (`git push origin HEAD:next`), wait for its check to pass, then push that same commit to `main` (`git push origin HEAD:main`). The branch rule on `main` needs that check, so keep it switched on.
- **Before the first push of a change, since a pushed branch is already public:** a fresh agent that saw none of the work reads the whole change, and its commit messages for one question only: what would this tell a stranger about the owner, their employer or anyone else? Fix every yes.
- **If something gets out:** treat it as read. Tell the owner at once, change any secret, then remove it. Deleting it does not undo it.
- Never loosen `checks/leaks.py` to get a change through. Reword the change.
