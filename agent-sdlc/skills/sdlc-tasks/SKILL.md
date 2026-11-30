---
name: sdlc-tasks
description: Tasks stage after plan approval. Launches task-breaker, validates tasks.md, and creates the in-session task list. Triggers on sdlc stage `tasks`.
---

# sdlc-tasks

1. Launch `task-breaker`.
2. `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_tasks.py" --key <KEY>`; on errors, send them back to the agent and retry (max 2).
3. Create one TaskCreate item per `T-xxx` (title, files, covers) and note waves from the script output.
4. Mark stage done. Tasks are created only after approval, never before.

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage tasks`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id tasks --status done`, otherwise `--status failed --note "<why>"` and stop.
