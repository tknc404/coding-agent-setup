#!/usr/bin/env python3
"""UserPromptSubmit: when the user's own words run long, remind the agent to shape them first (HOW-I-WORK rule 1).

While the rule was prose alone, 1 of 8 long asks got a Board (counted Dec 24, 2026).
A short ask to build something gets the rule's expert words alone: 2 of 4 build sessions showed none (counted Dec 30, 2026).
Silent for other short asks, commands and pasted text.
"""
import json, re, sys

LONG = 50
PASTED = re.compile(r"```.*?```|https?://\S+", re.S)
BUILD = re.compile(r"\b(?:build|create|design|redesign|improve|add|include|change|write me|make (?!sure\b|sense\b)\w+)\b", re.I)
WORDS = """If this asks for something to be built or changed, rule 1 applies however short it is: before the work, tell your user, in a message they see, the few expert words they didn't use, each with what it is in plain English and what it changes here, then build from them and say where each landed. Skip this for a question, a fact or an errand."""
NOTE = """This message is long, so rule 1 applies before any work: open with `Heard:`, then read skill `sharpen` and show its short `Board:` with its `Words:` line, both in a message your user sees, then start without waiting. Skip the Board only when a direct answer is all it needs."""


def own_words(prompt):
    prompt = prompt.strip()
    return "" if prompt[:1] in "/$<" else PASTED.sub(" ", prompt)


def say(event, text):
    """Gemini CLI takes only JSON here; Codex and Claude Code take plain text: https://geminicli.com/docs/hooks/reference"""
    print(json.dumps({"hookSpecificOutput": {"additionalContext": text}}) if event.get("hook_event_name") == "BeforeAgent" else text)


def main():
    event = json.load(sys.stdin)
    text = own_words(event.get("prompt") or "")
    if len(text.split()) >= LONG:
        say(event, NOTE)
    elif BUILD.search(text):
        say(event, WORDS)


if __name__ == "__main__":
    main()
