---
name: sdlc-audit
description: Audit stage. Launches the auditor agent once per audit type (security always; a11y and design when has_ui; hipaa when has_phi), read-only and in parallel; results stored with record_summary.py. Triggers on sdlc stage `audits`.
---

# sdlc-audit

## Launch contract
Every launch uses the Agent tool with the `subagent_type` shown. The prompt must include the inputs listed, as plain `NAME: value` lines. Agents cannot read this skill, so pass paths, not summaries.
- Launch all chosen audits in one message, all read-only, same agent with a different `AUDIT`:
  - `subagent_type: auditor` with `AUDIT: security`, always.
  - `subagent_type: auditor` with `AUDIT: a11y` and again with `AUDIT: design`, only if `has_ui` is true.
  - `subagent_type: auditor` with `AUDIT: hipaa`, only if `has_phi` is true.
  Inputs for each: `AUDIT`, `KEY`, `STATE: docs/<KEY>/state.json`, `DIFF: docs/<KEY>/.raw/change.diff`, `FILES: docs/<KEY>/.raw/change-files.txt`.
  Expected: JSON `{"audit", "verdict", "findings", "report_markdown"}`.

1. Choose the audits from facts: security always; a11y and design if `has_ui`; hipaa if `has_phi`.
2. `python "${CLAUDE_PLUGIN_ROOT}/scripts/make_diff.py" --key <KEY>`, then launch the chosen audits in one message (the auditor has no Bash; it reads `docs/<KEY>/.raw/change.diff`). Each returns JSON.
3. Store each: `echo '<json>' | python "${CLAUDE_PLUGIN_ROOT}/scripts/record_summary.py" --key <KEY> --kind audit --name <security|a11y|design|hipaa>` (the name matches the `AUDIT` input);
   write each `report_markdown` to `docs/<KEY>/<name>-report.md`.
4. P0 → fix via `implementer`, re-run the affected audit. `gates.py --table` → AUDITS_PASSED.

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage audits`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id audits --status done`, otherwise `--status failed --note "<why>"` and stop.
