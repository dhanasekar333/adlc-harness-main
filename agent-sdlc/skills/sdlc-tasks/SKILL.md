---
name: sdlc-tasks
description: Tasks stage after plan approval. The skill itself writes tasks.md from the template (no agent), validates it with check_tasks.py, and creates the in-session task list. Triggers on sdlc stage `tasks`.
---

# sdlc-tasks

This stage launches no agent. Task breakdown is a small writing job on an approved plan, so it runs in the main thread.

1. Read `docs/<KEY>/plan.md` and `docs/<KEY>/state.json`. Write `docs/<KEY>/tasks.md` in the exact format of
   `${CLAUDE_PLUGIN_ROOT}/templates/tasks.md`. Write only that file; do not write code or edit source files.
2. Rules for the tasks:
   - Each task touches a small, named set of files. Foundations (types, schema, shared utils) come first.
   - Mark `[P]` only when tasks share no files and no dependency.
   - Every acceptance criterion is covered by at least one task (`Covers:`). Each task has an observable `Acceptance:` line.
   - Place every new file by the structure rules in `${CLAUDE_PLUGIN_ROOT}/references/frontend-structure.md` (frontend) or
     `backend-structure.md` (backend). Shared UI goes under `components/ui/`, module UI under `components/<module>/ui/`, page UI under
     `components/<feature>/`, route entries under the route group, and backend features under `routes/<module>/` with the standard files.
3. `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_tasks.py" --key <KEY>`. On errors, fix `tasks.md` and run it again (max 2 retries, then ask the user).
4. Create one TaskCreate item per `T-xxx` (title, files, covers) and note the waves from the script output.
5. Tasks are created only after plan approval, never before.

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage tasks`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id tasks --status done`, otherwise `--status failed --note "<why>"` and stop.
