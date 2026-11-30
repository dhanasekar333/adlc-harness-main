---
name: sdlc-audit
description: Audit stage. Read-only security, a11y, design and (when has_phi) HIPAA auditors in parallel; results stored with record_summary.py. Triggers on sdlc stage `audits`.
---

# sdlc-audit

1. Auditors to run: security always; a11y + design if `has_ui`; hipaa if `has_phi`.
2. Launch them in one message with the changed-file list. Each returns JSON.
3. Store each: `echo '<json>' | python record_summary.py --key <KEY> --kind audit --name <security|a11y|design|hipaa>`;
   write each `report_markdown` to `docs/<KEY>/<name>-report.md`.
4. P0 → fix via `implementer`, re-run the affected auditor. `gates.py --table` → AUDITS_PASSED.
