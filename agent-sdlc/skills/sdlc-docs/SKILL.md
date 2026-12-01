---
name: sdlc-docs
description: Docs stage (Jira mode). The skill drafts the documentation locally (no agent), creates the Confluence page, uploads evidence, and posts the link to Jira. Triggers on sdlc stage `docs`.
---

# sdlc-docs

This stage launches no agent. The draft is a small writing job from files that already exist, so it runs in the main thread.

1. Draft locally. Read `docs/<KEY>/` (`plan.md`, `traceability-report.md`, `evidence/manifest.json`, `state.json`) and write
   `docs/<KEY>/confluence-draft.md` from `${CLAUDE_PLUGIN_ROOT}/templates/confluence-page.md`. Use only facts present in those files.
   Reference screenshots by filename from the manifest. Write nothing else.
2. Create the Confluence page with skill `confluence` (Jira mode; it owns the MCP calls, page creation, then attachments from `docs/<KEY>/evidence/`).
3. Record the result: `echo '{"status":"pass","url":"..."}' | python "${CLAUDE_PLUGIN_ROOT}/scripts/record_summary.py" --key <KEY> --kind docs` (status `fail` plus `reason` on error). Writes `docs-summary.json`.
4. Comment on the Jira ticket with a real link mark (`adf.py` + `jira_lint.py --require-link <page url>`).
   Same posting rules: `${CLAUDE_PLUGIN_ROOT}/references/jira-adf.md`.
Chat mode: skip; the local draft is the deliverable.

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage docs`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id docs --status done`, otherwise `--status failed --note "<why>"` and stop.
