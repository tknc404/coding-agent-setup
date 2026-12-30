# How to work with AI: a page for the person

The rest of this repo tells an agent how to work. This page is for you, the one typing. The way of asking works in any AI tool. Three lines need more than a plain chat, and they are marked with \*, which means it needs a tool that can save rules, read your files or keep working while you are away.

**The short version:** say what you want and how you will know it is done. Leave out how to do it. Ask for proof. When you correct it, say why.

The ideas are Lauren Tan's: her [post on three skills](https://x.com/poteto/status/2137630422595231887) (Dec 28, 2026) and the [prompting page](https://github.com/cursor/plugins/blob/main/pstack/skills/poteto-help/references/prompting.md) of her skill pack, pstack. Several lines are adapted from other pstack skills: `sharpen`, `reframe`, `in-your-own-words` and `principle-attack-the-premise`. The "Your half" column, the examples and the one-week trial are mine.

## The three skills she expects to last
She thinks that in 2027 you will probably need only these three. My addition is the last column: what you have to supply for each one to work.

| Skill | What it is | Your half |
|---|---|---|
| **Design principles** | Lasting rules for making decisions | When you correct something, give the reason |
| **Project goals** | How you measure success, for the whole and for each part | Name the result and the number that would show it |
| **Empirical research** | New ideas checked against your principles, with real tests | Hand over a hunch to test, not an order to follow |

She also says you stay closely involved at first, while you work out the principles and goals. Once you have enough of them, and have tested that they work, agents can decide more on your behalf.

### 1. Principles: correct with a reason
A correction fixes one thing. A reason fixes every later one like it.

- Before: "Make this shorter."
- After: "Make this shorter, because people read it on a phone. Save that as a rule." *

### 2. Goals: name the result, not the activity
- Before: "Improve the newsletter."
- After: "More people should reach the end of the newsletter. Clicks on the last link are a rough sign of that. Today it is 4 in 100."

If you don't know the number, say so and ask the agent to propose one. Watch for measures that only count effort, such as pages written or hours spent.

### 3. Research: turn an opinion into a test
- Before: "Use shorter subject lines, they work better."
- After: "I think shorter subject lines get more opens. Test it on our past issues, and tell me what would prove me wrong." *

## What goes in a prompt
Up to five things, a sentence each:

1. **Goal:** what is wrong, or what you want.
2. **Done means:** a check that can pass or fail. "Make it better" can't.
3. **Show me:** the proof you want, such as the real output, a screenshot, or a number before and after.
4. **What I know:** a symptom, an example, a link, the file.
5. **Limits:** "don't change anything yet", "keep the layout", "ask before you send".

Leave out two things: the steps, because the agent may know a better way, and your guess at why something broke, until the agent has told you what it thinks the problem is. A guess like that narrows the search. A hunch about what might work better is different: hand it over as something to test.

```
The last person on the sign-up list is missing when I export it. It started yesterday.
Find the cause before you change anything, then fix it.
Done means all 200 people are in the file. Show me the count before and after.
```

## Lines worth keeping

| When | Say |
|---|---|
| Your ask is messy | "Tell me in your own words what I want and what problem I'm solving. Don't start yet." |
| You don't know the right words | "What would an expert call this? Give me the terms, and what each would change." |
| The task matters | "What would a top professional do here that I haven't asked for?" |
| There are several ways to do it | "Make two or three rough versions so I can compare them." |
| It says "done" | "Show me the real result, not a summary. What didn't you check?" |
| Two fixes have failed | "What did both fixes assume? Test that first." |
| It drifts | Repeat the goal in one line: "The goal is to find the cause. I didn't ask for a fix yet." |
| You change subject | "New task." Or start a new chat. |
| You are stepping away | "I'm away. Keep going until the check passes, log what you decide, and stop and write it up if you are stuck." * |

Once the chat holds the task, "do it" or "continue" is a full prompt. Small, clear asks need none of this.

## Try it for a week
1. **Every real task:** end with "Done means..." and "Show me...".
2. **Every correction:** add "because...".
3. **Once this week:** pick something you believe about your work and ask for a test of it.

You know it is working when you send fewer follow-ups to get the same result. If a habit doesn't cut them, drop it.
