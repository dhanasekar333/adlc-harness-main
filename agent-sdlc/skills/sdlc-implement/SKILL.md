---
name: sdlc-implement
description: Implement stage. Runs one fresh implementer agent per task, in dependency waves, parallel only for [P] tasks that share no files. Triggers on sdlc stage `implement`.
---

# sdlc-implement

## Launch contract
Every launch uses the Agent tool with the `subagent_type` shown. The prompt must include the inputs listed, as plain `NAME: value` lines. Agents cannot read this skill, so pass paths, not summaries.
- One launch per task, in the wave order from `check_tasks.py`. `subagent_type: implementer`.
  Inputs: `KEY`, `TASK: <T-id>`, `TASKS: docs/<KEY>/tasks.md`, `PLAN: docs/<KEY>/plan.md`.
  Expected: source edits limited to that task's `Files:`; returns `{"task", "status", "files_changed", "notes"}`.


1. `check_tasks.py` gives `waves`. For each wave: launch one `implementer` per task in a SINGLE message
   (only tasks marked `[P]` run together; others run one at a time).
2. After each wave: check each return (`status`), then `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_scope.py" --key <KEY> --tasks <ids finished so far>`. A non-empty `out_of_scope` means an implementer edited files outside its `Files:` list: report it to the user and do not advance.
   Blocked task → stop the wave, report to user.
3. Write `docs/<KEY>/implementation-report.md` (one line per task: id, status, files changed, notes from the agent return). Do not commit per task. Mark each task complete (TaskUpdate). Run `state.py stage --key <KEY> --id implement --status done`.
4. The implementer never reviews or tests its own work; `sdlc-review` and `sdlc-test` do that.

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage implement`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id implement --status done`, otherwise `--status failed --note "<why>"` and stop.
