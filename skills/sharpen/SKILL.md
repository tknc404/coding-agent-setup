---
name: sharpen
description: "Make a task deeper, not bigger, then rewrite the ask. Use before starting any ask that takes several steps or ~20+ minutes (a build, a fix across files, research, a loose brain dump), and for /sharpen. Skip quick, clear asks."
---

I want a deeper version of this task, not a bigger one. Before rewriting it, do four things:

1. Say what a top professional in this field would do here that I'm not asking for.
2. Name the rawest material they would start from instead of what has already been digested for me.
3. Name the specific methods and tools they would use.
4. Say what, other than you or me, would show the result is right.

Then rewrite my prompt to ask for exactly that.

Have the rewritten prompt ask the agent to prototype any choice an experiment can settle and recommend an option based on what it observed. Leave product or preference choices that no experiment can settle for me to make.

Ours (Dec 14, 2026): put any questions for me in one batch, each with your pick first and one line of why. After the rewrite, carry it out, unless I said "just rewrite", or a step can't be undone.

Ours (Dec 16, 2026; board added Dec 19, 2026): when this loads on its own (not /sharpen), work the four points silently and show only a short `Board:` (HOW-I-WORK.md rule 1), one line each, before any code:
- Goal: the outcome, plus the expert addition and the raw material.
- Done when: the outside check that proves it.
- Words: for anything I ask you to build, the terms a professional in that field would use and I didn't. Ask what a plain version of this would lack, and name the technique that supplies each missing thing; only words that serve the goal, often three to six and never more than twelve. One line each: the word, what it is in plain English, what it changes here. Put every word in the rewritten prompt and in any helper's brief, then build it. At the end, show where each one landed (the file, a before and after, or, for something I look at or play with, a switch that turns it on and off) and which you dropped and why.
- Never: the guardrails, each named with what enforces it (test, lint, hook, or "judgment").
- Shape: which folders, modules and existing blocks the work uses, and what the codebase looks like after; reuse a block before adding one.
- References: the mockup, screenshot, clip or existing code to match. If words would stall, ask for one.
- Rollback: the branch, and the point where you'd trash it and restart instead of patching.
- Mode: how much checking this gets, by what a mistake would cost, and which skills you will read for it.
Then the choices you will settle by experiment and only the taste calls left for me. Then start; don't wait.
