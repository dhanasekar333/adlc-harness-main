---
name: sdlc-context
description: Load ticket context into state.json. Jira mode fetches the ticket via the Atlassian MCP; chat mode builds context from the user's description. Triggers on "load ticket", "fetch ICSCP-8", sdlc stage `context`.
---

# sdlc-context

Goal: produce `docs/<KEY>/state.json` with `context` filled. Scripts live in `${CLAUDE_PLUGIN_ROOT}/scripts`.

1. Resolve the request: `python "${CLAUDE_PLUGIN_ROOT}/scripts/resolve_mode.py" --args "<args>"` (already done by `/sdlc`; reuse its output).
2. **Jira mode:** fetch the issue with the Atlassian MCP tool (prefix from `sdlc.config.json`). Extract title, persona,
   Shape of a complete ticket (what to look for when fetching): `${CLAUDE_PLUGIN_ROOT}/templates/ticket-template.md`.
   acceptance criteria, test cases, remote links (Figma, related tickets), dependencies. See `references/ticket-format.md`.
   **Chat mode:** derive title/persona/criteria from the description; show the derived criteria to the user and get a yes.
3. Number criteria `AC-001…` and test cases `TC-001…` in the order given. Never invent criteria; if none exist, stop and ask.
4. Compute branch: `python "${CLAUDE_PLUGIN_ROOT}/scripts/slug_branch.py" --mode <jira|chat> --key <KEY> --title "<title>" --check`.
   Naming rules: `${CLAUDE_PLUGIN_ROOT}/references/naming-conventions.md` (slug_branch.py is the single implementation).
5. `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" init --key <KEY> --mode <mode> --branch <branch>` passing the context JSON via `--context` (or `state.py set --path context ...`).
6. `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage context`, then `state.py stage --key <KEY> --id context --status done`.

Output: JSON `{key, title, acs, branch}`. Missing information is a stop-and-ask, never a guess.
