---
name: sdlc-checks
description: Static checks stage. Runs lint, typecheck, format, build and the secret scan through run_checks.py and reports. Triggers on sdlc stage `checks`.
---

# sdlc-checks

`python "${CLAUDE_PLUGIN_ROOT}/scripts/run_checks.py" --key <KEY>` (runs checks in parallel, read-only; applicability by changed file type; writes
`checks-summary.json` including the secret scan). Show failures verbatim. Fixing is done by an `implementer` agent
given the failing output; then re-run. Then `python "${CLAUDE_PLUGIN_ROOT}/scripts/gates.py" --key <KEY> --table` to see CHECKS_PASSED and BUILD_PASSED.
A skipped check (tool missing) is reported as skipped, never as pass. Secret findings: stop, tell the user to rotate.

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage checks`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id checks --status done`, otherwise `--status failed --note "<why>"` and stop.
