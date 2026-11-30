# Parallel execution (`--all --parallel`)

Rule: parallelize thinking, serialize side effects. Subagents cannot spawn subagents, so the main thread runs waves.

- Phase A (interactive, main thread): context + plan + decision for every ticket; human approvals happen here.
- Phase B (unattended): `ticket_graph.py` gives waves; `worktree_setup.py` makes one worktree per ticket
  (own ports, test DB). Per stage, launch one agent per ticket in a single message (max `worktrees.max_concurrency`),
  wait for all, verify artifacts, advance the stage. Stages: implement → checks → review → tests → audits.
- Phase C (main thread): gates, PRs, Jira transitions, Confluence, one ticket at a time.
- Dependent ticket: base branch = its dependency's branch; extra dependencies go in `merge_from`.
- A failed ticket stops only itself (`--continue-on-fail` lets the rest finish).
- Agents in Phase B never ask questions; missing info is a finding returned to the orchestrator.
