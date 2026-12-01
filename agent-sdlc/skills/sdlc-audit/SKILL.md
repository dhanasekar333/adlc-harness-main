---
name: sdlc-audit
description: Audit stage. Read-only security, a11y, design and (when has_phi) HIPAA auditors in parallel; results stored with record_summary.py. Triggers on sdlc stage `audits`.
---

# sdlc-audit

## Launch contract
Every launch uses the Agent tool with the `subagent_type` shown. The prompt must include the inputs listed, as plain `NAME: value` lines. Agents cannot read this skill, so pass paths, not summaries.
- Launch in one message, all read-only:
  - `subagent_type: security-auditor` always.
  - `subagent_type: a11y-auditor` and `subagent_type: design-auditor` only if `has_ui` is true.
  - `subagent_type: hipaa-auditor` only if `has_phi` is true.
  Inputs for each: `KEY`, `STATE: docs/<KEY>/state.json`, `DIFF: docs/<KEY>/.raw/change.diff`, `FILES: docs/<KEY>/.raw/change-files.txt`.
  Expected: JSON `{"audit", "verdict", "findings", "report_markdown"}`.


1. Choose the auditors from facts: launch `security-auditor` always; `a11y-auditor` and `design-auditor` if `has_ui`; `hipaa-auditor` if `has_phi`.
2. `python "${CLAUDE_PLUGIN_ROOT}/scripts/make_diff.py" --key <KEY>`, then launch the chosen agents in one message, each by its agent name (they have no Bash; they read `docs/<KEY>/.raw/change.diff`). Each returns JSON.
3. Store each: `echo '<json>' | python "${CLAUDE_PLUGIN_ROOT}/scripts/record_summary.py" --key <KEY> --kind audit --name <security|a11y|design|hipaa>` (use the name that matches the agent);
   write each `report_markdown` to `docs/<KEY>/<name>-report.md`.
4. P0 → fix via `implementer`, re-run the affected auditor. `gates.py --table` → AUDITS_PASSED.

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage audits`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id audits --status done`, otherwise `--status failed --note "<why>"` and stop.
