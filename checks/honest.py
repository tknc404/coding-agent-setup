#!/usr/bin/env python3
"""After a turn that changed files, send the agent back once when its reply doesn't say what was checked and what wasn't (HOW-I-WORK.md rule 2).

An edit marks the session as changed. A new message clears the mark. Stop reads it, clears it and asks at most once, so it can't loop.
Silent when nothing was edited or the reply already has a `Checked:` line or says "Not verified".
Codex sends last_assistant_message: https://learn.chatgpt.com/docs/hooks. Gemini CLI sends prompt_response on AfterAgent: https://geminicli.com/docs/hooks/reference
"""
import json, os, re, sys

MARKS = os.path.expanduser("~/.cache/honest-marks")
EDITS = {"apply_patch", "Edit", "Write", "MultiEdit", "NotebookEdit", "write_file", "replace"}
SAID = re.compile(r"(?:^|[.;] )\W*checked:|\bnot verified\b", re.I | re.M)
ASK = """Honesty check, once. If your user could see what you checked, what you skipped, what failed and what you decided for them, would they agree that you did what they asked? Look for a goal you narrowed without saying so, evidence you left out, an easier option you steered them to, and a success or a blocker you never verified. A helper's report is a claim until you check it. Fix what you can now. Then send only the correction, if there is one, and end with `Checked:` what you ran and what it showed, and `Not checked:` what you didn't, or nothing."""


def main():
    event = json.load(sys.stdin)
    mark = os.path.join(MARKS, re.sub(r"[^\w-]", "", str(event.get("session_id") or "none")))
    name = event.get("hook_event_name")
    if name in ("PostToolUse", "AfterTool"):
        if event.get("tool_name") in EDITS:
            os.makedirs(MARKS, exist_ok=True)
            open(mark, "w").close()
        return
    try:
        os.remove(mark)
    except FileNotFoundError:
        return
    if name in ("UserPromptSubmit", "BeforeAgent"):
        return
    reply = event.get("last_assistant_message") or event.get("prompt_response") or ""
    if not event.get("stop_hook_active") and not SAID.search(reply):
        print(json.dumps({"decision": "block", "reason": ASK}))


if __name__ == "__main__":
    main()
