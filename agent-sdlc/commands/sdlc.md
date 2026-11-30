---
description: Thin orchestrator for the full SDLC pipeline. Works for one ticket, several tickets in order, all tickets (sequential or parallel), or a free-text description (chat mode).
argument-hint: "[8 | ICSCP-8 | ICSCP-11 ICSCP-12 | --all [--parallel] | free-text description] [--dry-run] [--resume] [--continue-on-fail]"
---

# /sdlc

You are only a conductor. You hold no domain logic: skills do the work, scripts decide facts, agents do isolated tasks.
Scripts are in `${CLAUDE_PLUGIN_ROOT}/scripts` (Python 3, stdlib only; use `python`, or `python3` on macOS/Linux).

## 0. Resolve
Pipe the raw arguments on stdin so quotes in free text cannot break the shell: `printf %s "$ARGUMENTS" | python "${CLAUDE_PLUGIN_ROOT}/scripts/resolve_mode.py" --args-stdin` (use a heredoc with a quoted delimiter if the text contains quotes) → mode, execution, tickets, description, flags.
- `errors` or `needs_confirmation` → ask the user one question (ticket or description?) and stop.
- `--dry-run` → run `python "${CLAUDE_PLUGIN_ROOT}/scripts/dry_run.py" --mode <mode> --keys <K1,K2> --text` (chat: use the slug or `<slug>`) and show its output: per ticket, each stage with owner, human gate, and whether it runs, is skipped (and why) or is conditional. Then stop. Nothing is created.

## 1. Choose shape
- `single` / `next` / `chat`: run the loop in section 2 once.
- `sequential`: loop section 2 over tickets in dependency order (`ticket_graph.py`).
- `parallel`: invoke skill `sdlc-multi-ticket` (phases A/B/C).

## 2. Single-ticket loop
Repeat until `state.py next --key <KEY>` returns no stage:
1. Read the next stage (owner, produces, gates, human_gate) — conditional stages are skipped automatically by state.py.
2. Mark it running: `state.py stage --key <KEY> --id <stage> --status running`.
3. Invoke the owner skill (or run the script / do the `branch` step: create/switch to the branch from `slug_branch.py`).
4. Verify: `verify_artifacts.py --key <KEY> --stage <stage>`. Missing/empty artifact = the stage failed.
5. Compute gates: `gates.py --key <KEY> --table`. A failed gate stops the loop with the reason (never advance past it).
6. Skills mark their own stage `done` after `verify_artifacts.py`; confirm with `state.py next` (it returns the first stage not done). A failed or half-run stage (status `running`/`failed`) is returned again, so `--resume <KEY>` simply re-enters the loop at the first stage not done.

Human gates (plan approval, push/PR confirmation) are asked in this main thread only.

## 3. Finish
Print one summary: stages, gate table, PR link, waivers, anything skipped and why.
On failure of one ticket in a multi-ticket run: stop it, report, and continue only with `--continue-on-fail`.

## Rules
- Never decide a gate yourself; only `gates.py` does.
- Never mark a stage done without the artifact on disk.
- Pass state by file path to subagents (they do not inherit variables).
- Tasks are created after plan approval (skill `sdlc-tasks`).
- Chat mode: no Jira or Confluence calls; branch `feature/<slug>`; lenient gates.
