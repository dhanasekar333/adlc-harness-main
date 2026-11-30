---
name: sdlc-docs
description: Docs stage (Jira mode). Drafts documentation locally, creates the Confluence page, uploads evidence, posts the link to Jira. Triggers on sdlc stage `docs`.
---

# sdlc-docs

1. Launch `docs-drafter` → `docs/<KEY>/confluence-draft.md`.
2. Create the Confluence page first (images need the page id), then attach files from `docs/<KEY>/evidence/`.
3. Record `{"status":"pass","url":"..."}` via `record_summary.py --kind docs`.
4. Comment on the Jira ticket with a real link mark (`adf.py` + `jira_lint.py --require-link <page url>`).
Chat mode: skip; the local draft is the deliverable.
