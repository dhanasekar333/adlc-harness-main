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

**Bootstrap:** the `context` stage is what creates the state file, so it runs before the loop. Invoke skill `sdlc-context` first (in chat mode it shows
the derived criteria and waits for the user's yes, then runs `state.py init`). Use the KEY it reports, then enter the loop below at `state.py next`.

## 2. Single-ticket loop
Repeat until `state.py next --key <KEY>` returns no stage:
1. Read the next stage (owner, produces, gates, human_gate) — conditional stages are skipped automatically by state.py.
2. Mark it running: `state.py stage --key <KEY> --id <stage> --status running`.
3. Invoke the owner skill (or run the script / do the `branch` step: create/switch to the branch from `slug_branch.py`).
4. Verify: `verify_artifacts.py --key <KEY> --stage <stage>`. Missing/empty artifact = the stage failed.
5. Compute gates: `gates.py --key <KEY> --table`. A failed gate stops the loop with the reason (never advance past it).
6. Mark the stage done: `state.py stage --key <KEY> --id <stage> --status done`. state.py refuses (exit 1, JSON `errors`) unless every check passes: required stages done, no writes outside `docs/` in a docs-only stage, the stage's human gate recorded, and the stage's gate flags satisfied. Read the refusal, fix it, and retry. Do not work around it.
7. A stage that is refused, failed or killed stays `running` or `failed`, so `--resume <KEY>` returns it. Nothing downstream of it can start, because `state.py next` returns the required stage first.

**Human gates** (asked in this main thread only): after you ask and get the answer, record it, then mark the stage done:
- `clarifying-questions` (plan): after the user answers, `state.py approve --key <KEY> --gate clarifying-questions --note "answers received"`.
  If the planner returned no questions there is no human answer to wait for: record it yourself with `--note "no questions asked"` and do not ask the user to confirm anything.
- `plan-approval` (decision): `state.py approve --key <KEY> --gate plan-approval --note "APPROVED"` only after the user typed APPROVED.
- `APPLY` (migrate): only after the user approves the migration.
- `pr-gate` (pr_gate): only after `gates.py --table` shows PR READY and the user confirms the push and PR.
`approve` records that a human said yes. It cannot check that they did, so never call it on your own judgement.

## 3. Finish
Print one summary: stages, gate table, PR link, waivers, anything skipped and why.
On failure of one ticket in a multi-ticket run: stop it, report, and continue only with `--continue-on-fail`.

## Rules
- Never decide a gate yourself; only `gates.py` does.
- Never mark a stage done without the artifact on disk.
- Pass state by file path to subagents (they do not inherit variables).
- Tasks are created after plan approval (skill `sdlc-tasks`).
- Chat mode: no Jira or Confluence calls; branch `feature/<slug>`; lenient gates.
