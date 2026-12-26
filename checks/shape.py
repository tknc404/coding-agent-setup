#!/usr/bin/env python3
"""UserPromptSubmit: when the user's own words run long, remind the agent to shape them first (HOW-I-WORK rule 1).

While the rule was prose alone, 1 of 8 long asks got a Board (counted Dec 24, 2026).
Silent for short asks, commands and pasted text.
"""
import json, re, sys

LONG = 50
PASTED = re.compile(r"```.*?```|https?://\S+", re.S)
NOTE = """This message is long, so rule 1 applies before any work: open with `Heard:`, then read skill `sharpen` and show its short `Board:`, then start without waiting. Skip the Board only when a direct answer is all it needs."""


def own_words(prompt):
    prompt = prompt.strip()
    return 0 if prompt[:1] in "/$<" else len(PASTED.sub(" ", prompt).split())


def say(event, text):
    """Gemini CLI takes only JSON here; Codex and Claude Code take plain text: https://geminicli.com/docs/hooks/reference"""
    print(json.dumps({"hookSpecificOutput": {"additionalContext": text}}) if event.get("hook_event_name") == "BeforeAgent" else text)


def main():
    event = json.load(sys.stdin)
    if own_words(event.get("prompt") or "") >= LONG:
        say(event, NOTE)


if __name__ == "__main__":
    main()
