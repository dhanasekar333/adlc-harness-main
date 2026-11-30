---
name: sdlc-multi-ticket
description: Runs several tickets (sequential or parallel waves). Plans order with ticket_graph.py, makes worktrees, runs phases A/B/C. Triggers when /sdlc gets more than one ticket or --all.
---

# sdlc-multi-ticket

Read `references/parallel-waves.md` first.

- **Sequential:** for each ticket in dependency order run the full single-ticket pipeline; stop or continue per `--continue-on-fail`.
- **Parallel:** Phase A: context+plan+decision per ticket with the user. Phase B: `ticket_graph.py --in tickets.json` (each ticket: `key`, `branch` from its state.json, `depends_on`), `worktree_setup.py create`
  per ticket, then per stage launch one agent per ticket in one message (max concurrency from config), verify, advance.
  Phase C: ship tickets one at a time from the main thread; remove worktrees afterward.
Subagents never spawn subagents; you (the main thread) launch every wave.
