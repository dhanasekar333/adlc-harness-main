---
name: sdlc-mockup
description: Mockup stage for UI tickets. Launches mockup-builder to produce docs/<KEY>/mockup.html. Skipped when has_ui is false. Triggers on sdlc stage `mockup`.
---

# sdlc-mockup

## Launch contract
Every launch uses the Agent tool with the `subagent_type` shown. The prompt must include the inputs listed, as plain `NAME: value` lines. Agents cannot read this skill, so pass paths, not summaries.
- `subagent_type: mockup-builder`. Inputs: `KEY: <KEY>`, `PLAN: docs/<KEY>/plan.md`, `STATE: docs/<KEY>/state.json`,
  `OUT: docs/<KEY>/mockup.html`. Expected: writes `OUT`; returns `{"file": "docs/<KEY>/mockup.html"}`.


Skip when state fact `has_ui` is false (`state.py next` does this automatically).
Launch `mockup-builder`; verify `docs/<KEY>/mockup.html` exists and contains no remote assets
(`grep -E 'src="https?:' mockup.html` must be empty). Mark stage done. Do not edit source files.

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage mockup`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id mockup --status done`, otherwise `--status failed --note "<why>"` and stop.
