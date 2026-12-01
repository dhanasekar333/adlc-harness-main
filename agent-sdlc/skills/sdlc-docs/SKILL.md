---
name: sdlc-docs
description: Docs stage (Jira mode). Drafts documentation locally, creates the Confluence page, uploads evidence, posts the link to Jira. Triggers on sdlc stage `docs`.
---

# sdlc-docs

## Launch contract
Every launch uses the Agent tool with the `subagent_type` shown. The prompt must include the inputs listed, as plain `NAME: value` lines. Agents cannot read this skill, so pass paths, not summaries.
- `subagent_type: docs-drafter`. Inputs: `KEY`, `STATE: docs/<KEY>/state.json`, `PLAN: docs/<KEY>/plan.md`,
  `TRACEABILITY: docs/<KEY>/traceability-report.md`, `EVIDENCE: docs/<KEY>/evidence/manifest.json`,
  `OUT: docs/<KEY>/confluence-draft.md`. Expected: writes `OUT`; returns `{"file": ...}`.


1. Launch `docs-drafter` → `docs/<KEY>/confluence-draft.md`.
2. Create the Confluence page with skill `confluence` (Jira mode; it owns the MCP calls, page creation, then attachments from `docs/<KEY>/evidence/`).
3. Record the result: `echo '{"status":"pass","url":"..."}' | python "${CLAUDE_PLUGIN_ROOT}/scripts/record_summary.py" --key <KEY> --kind docs` (status `fail` plus `reason` on error). Writes `docs-summary.json`.
4. Comment on the Jira ticket with a real link mark (`adf.py` + `jira_lint.py --require-link <page url>`).
   Same posting rules: `${CLAUDE_PLUGIN_ROOT}/references/jira-adf.md`.
Chat mode: skip; the local draft is the deliverable.

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage docs`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id docs --status done`, otherwise `--status failed --note "<why>"` and stop.
