---
name: sdlc-context
description: Load ticket context into state.json. Jira mode fetches the ticket via the Atlassian MCP; chat mode builds context from the user's description. Triggers on "load ticket", "fetch ICSCP-8", sdlc stage `context`.
---

# sdlc-context

Goal: produce `docs/<KEY>/state.json` with `context` filled (title, persona, numbered acceptance criteria, test cases).
Scripts live in `${CLAUDE_PLUGIN_ROOT}/scripts`.

1. The request is already resolved by `/sdlc` (mode, tickets, description); reuse its output.
2. **Jira mode:** fetch the issue with the Atlassian MCP tool (prefix from `sdlc.config.json`). Extract title, persona, acceptance criteria,
   test cases, remote links (Figma, related tickets) and dependencies. See `references/ticket-format.md`; the shape of a complete ticket is
   `${CLAUDE_PLUGIN_ROOT}/templates/ticket-template.md`.
   **Chat mode:** derive title, persona, criteria and test cases from the description. Show them to the user and get a yes.
   Do nothing else, and run no `state.py` command, until the user has confirmed.
3. Number criteria `AC-001...` and test cases `TC-001...` in the order given. Never invent criteria; if none exist, stop and ask.
4. Compute the branch: `python "${CLAUDE_PLUGIN_ROOT}/scripts/slug_branch.py" --mode <jira|chat> --key <KEY> --title "<title>" --check`.
   Naming rules: `${CLAUDE_PLUGIN_ROOT}/references/naming-conventions.md` (slug_branch.py is the single implementation).
5. Record the context. Do not run `state.py init` before this point.
   a. Write the confirmed context to `docs/<KEY>/context.json` with the Write tool, in the shape from `references/state-schema.md`:
      `{"TICKET_KEY": "<KEY>", "STORY_TITLE": "...", "STORY_PERSONA": "...", "ACCEPTANCE_CRITERIA": [{"id": "AC-001", "text": "...", "requirement": ""}], "TEST_CASES": [{"id": "TC-001", "text": "..."}], "REMOTE_LINKS": []}`
   b. `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" init --key <KEY> --mode <mode> --branch <branch> --context @docs/<KEY>/context.json`
6. `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage context`, then
   `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id context --status done`. Both refuse when `STORY_TITLE` or
   `ACCEPTANCE_CRITERIA` is empty.

Output: JSON `{key, title, acs, branch}`. Missing information is a stop-and-ask, never a guess.
