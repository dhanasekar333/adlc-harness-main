#!/usr/bin/env python3
"""PreToolUse hook (Write|Edit|MultiEdit|Bash): the pipeline's own files are written only by the pipeline scripts.

Protected, inside any docs/<KEY>/ folder:
  state.json                       written only by scripts/state.py
  <name>-summary.json              written only by run_checks / run_tier / record_summary / build_traceability
  .raw/**                          raw tool output and the change diff (make_diff, run_tier)
  evidence/manifest.json           written only by evidence_copy.py

Why: gates.py trusts these files. If a model could write them directly it could mark a stage done or a gate green without the check
having run. Exit code 2 + stderr message blocks the action.

Limits (be honest about them): this is deterministic for the Write, Edit and MultiEdit tools and for common shell writes
(redirects, tee, sed -i, cp, mv). It cannot see code that writes the file from inside another program (for example
`python -c "open(...)"`). The docs folder name is the default `docs`.
"""
import json
import re
import sys

PROTECTED = re.compile(
    r"(?:^|/)docs/[^/]+/(?:state\.json|[\w.-]*-summary\.json|\.raw(?:/.*)?|evidence/manifest\.json)$",
    re.I,
)
# a shell write whose target is one of the protected files
SHELL_WRITE = re.compile(
    r"""(?:>>?|\btee\b(?:\s+-a)?|\bsed\s+-i\S*|\bcp\b|\bmv\b)[^|;&\n]*?"""
    r"""docs/[^/\s'"`]+/(?:state\.json|[\w.-]*-summary\.json|\.raw(?:/|\b)|evidence/manifest\.json)""",
    re.I,
)

HELP = ("It is written only by the pipeline scripts. Use `python \"${CLAUDE_PLUGIN_ROOT}/scripts/state.py\" ...` for state, "
        "or run the stage script (run_checks.py, run_tier.py, record_summary.py, build_traceability.py, evidence_copy.py, make_diff.py).")


def check_path(path: str):
    norm = (path or "").replace("\\", "/")
    if PROTECTED.search(norm):
        return f"BLOCKED: {path} is a pipeline file. {HELP}"
    return None


def check_command(command: str):
    norm = (command or "").replace("\\", "/")
    if SHELL_WRITE.search(norm):
        return f"BLOCKED: this command writes a pipeline file (state.json, *-summary.json, .raw/, evidence/manifest.json). {HELP}"
    return None


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    tool_input = data.get("tool_input") or {}
    reason = None
    if "command" in tool_input:
        reason = check_command(tool_input.get("command", ""))
    elif tool_input.get("file_path"):
        reason = check_path(tool_input["file_path"])
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
