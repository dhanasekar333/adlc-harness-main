---
name: sdlc-ship
description: Ship stage. Checks all gates, asks the human to confirm, commits files by name, pushes, opens the PR with a generated body, and posts to Jira (Jira mode). Triggers on sdlc stages `pr_gate` and `ship`.
---

# sdlc-ship

1. `python "${CLAUDE_PLUGIN_ROOT}/scripts/gates.py" --key <KEY> --stage pr --table`. If PR BLOCKED: list unmet flags; the user may `SKIP AND CREATE PR`
   only by waiving each flag with a reason: `state.py waive --key <KEY> --flag X --reason "..."`. Waivers appear in the PR body.
2. Confirm with the user before pushing.
3. Stage files **by name** from `changed_files.py --include-docs` (never `git add -A`); commit; push branch.
4. `python "${CLAUDE_PLUGIN_ROOT}/scripts/pr_body.py" --key <KEY> > docs/<KEY>/pr-body.md`; create the PR with `gh pr create --body-file`.
5. Jira mode: build the comment with `adf.py --humanize`, lint with `jira_lint.py --require-link <PR url>`, then post via MCP.
   Posting rules for Jira (ADF, links, no bare ticket keys): `${CLAUDE_PLUGIN_ROOT}/references/jira-adf.md`.
   Transition the ticket only if the user's project workflow requires it.

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage ship`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id ship --status done`, otherwise `--status failed --note "<why>"` and stop.
