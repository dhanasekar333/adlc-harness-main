#!/usr/bin/env python3
"""PreToolUse hook (Bash): block dangerous commands. Exit 2 + stderr = block."""
import json
import re
import sys

ENV_TARGET = r"(?:^|[\s/])\.env(?:\.(?!example|sample|template|dist)[\w.-]+)?(?=\s|$|[;&|)])"
RULES = [
    (r"\brm\s+-[a-zA-Z]*[rR][a-zA-Z]*f?[a-zA-Z]*\s+(?:/|~|\*|\$HOME|\.\.?)(?:\s|$)", "recursive delete of root/home/cwd"),
    (r"\bgit\s+push\b[^|;&]*\s(?:--force(?!-with-lease)|-f)\b", "force push (use --force-with-lease after asking)"),
    (r"\bgit\s+reset\s+--hard\b", "git reset --hard discards work"),
    (r"\bgit\s+add\s+(?:-A|--all|\.)(?:\s|$)", "git add -A/. stages unrelated or secret files; add files by name"),
    (r"\b(?:drop|truncate)\s+(?:table|database|schema)\b", "destructive SQL"),
    (r"\b(?:curl|wget)\b[^|;&]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b", "piping a download into a shell"),
    (r"(?:>>?|\btee\b(?:\s+-a)?)\s*\S*" + ENV_TARGET, "writing to an .env file"),
    (r"\b(?:cp|mv)\b[^|;&]*\s\S*" + ENV_TARGET + r"\s*$", "overwriting an .env file"),
    (r"\bsed\s+-i\b[^|;&]*" + ENV_TARGET, "editing an .env file in place"),
    (r"\b(?:cat|less|more|head|tail|type)\b[^|;&]*" + ENV_TARGET, "reading an .env file (secrets would enter the transcript)"),
]


def check(cmd: str):
    for pat, why in RULES:
        if re.search(pat, cmd, re.I):
            return why
    return None


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    cmd = (data.get("tool_input") or {}).get("command", "")
    why = check(cmd)
    if why:
        print(f"BLOCKED: {why}. Command: {cmd[:120]}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
