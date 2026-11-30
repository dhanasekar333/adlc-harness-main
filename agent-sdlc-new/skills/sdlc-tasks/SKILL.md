---
name: sdlc-tasks
description: Tasks stage after plan approval. Launches task-breaker, validates tasks.md, and creates the in-session task list. Triggers on sdlc stage `tasks`.
---

# sdlc-tasks

1. Launch `task-breaker`.
2. `python check_tasks.py --key <KEY>`; on errors, send them back to the agent and retry (max 2).
3. Create one TaskCreate item per `T-xxx` (title, files, covers) and note waves from the script output.
4. Mark stage done. Tasks are created only after approval, never before.
