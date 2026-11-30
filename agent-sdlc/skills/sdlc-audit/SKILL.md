---
name: sdlc-audit
description: Audit stage. Read-only security, a11y, design and (when has_phi) HIPAA auditors in parallel; results stored with record_summary.py. Triggers on sdlc stage `audits`.
---

# sdlc-audit

1. Auditors to run: security always; a11y + design if `has_ui`; hipaa if `has_phi`.
2. `python "${CLAUDE_PLUGIN_ROOT}/scripts/make_diff.py" --key <KEY>`, then launch them in one message (they have no Bash; they read `docs/<KEY>/.raw/change.diff`). Each returns JSON.
3. Store each: `echo '<json>' | python "${CLAUDE_PLUGIN_ROOT}/scripts/record_summary.py" --key <KEY> --kind audit --name <security|a11y|design|hipaa>`;
   write each `report_markdown` to `docs/<KEY>/<name>-report.md`.
4. P0 → fix via `implementer`, re-run the affected auditor. `gates.py --table` → AUDITS_PASSED.

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage audits`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id audits --status done`, otherwise `--status failed --note "<why>"` and stop.
