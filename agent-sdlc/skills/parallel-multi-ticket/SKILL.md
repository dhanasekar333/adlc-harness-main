---
name: parallel-multi-ticket
description: "DEPRECATED in v2: use /sdlc --all --parallel (skill sdlc-multi-ticket). Legacy multi-ticket parallel via worktree-isolated subagents. Triggers: `--all`, multiple keys (e.g. `ICSCP-11 ICSCP-12`)."
---

> **DEPRECATED (v2).** Use `/sdlc --all --parallel` or `/sdlc <KEY1> <KEY2> --parallel` (skill `sdlc-multi-ticket`). Kept runnable until v2 is proven.

# Parallel Multi-Ticket

## Required inputs

- `JIRA_PROJECT_KEY`, `CLOUD_ID`
- `TARGET_TICKETS` (explicit list) **or** `--all` flag
- `MAX_CONCURRENCY` — default `min(8, cpu_cores - 2)`
- `TICKET_BLACKLIST` — optional skip list

---

## Process

### STEP 1 — Resolve tickets + dependency-sort

**`TARGET_TICKETS` provided:**
```
Tool: mcp__plugin_atlassian_atlassian__searchJiraIssuesUsingJql
jql: "key IN (<TARGET_TICKETS>)"
fields: ["summary","status","priority","assignee","issuelinks"]
```
Halt on any key with no match — do not silently skip.

**`--all` mode:**
```
Tool: mcp__plugin_atlassian_atlassian__searchJiraIssuesUsingJql
jql: "project = <JIRA_PROJECT_KEY> AND statusCategory != Done ORDER BY key ASC"
fields: ["summary","description","status","labels","assignee","priority","issuetype","issuelinks"]
maxResults: 100
```

Extract per ticket: `key`, `summary`, `status`, `priority`, `assignee`, `blockedBy`, `blocks`, `dependsOn`.

Kahn's topological sort → batches:
- Batch 1: no deps
- Batch N: deps all in prior batches

**Cycle detected** → halt, surface cycle, user resolves manually.

**`TARGET_TICKETS` has inter-deps** (e.g. 11 blocks 12) → warn, run 11 first then 12 as sub-batch. Do not refuse.

### STEP 2 — Blocker scan (sync)

```bash
test -d frontend/node_modules && test -d backend/.venv || echo "BLOCK:$TICKET:deps-missing"
test -n "$JIRA_PROJECT_KEY" && test -n "$JIRA_SPACE_URL" || echo "BLOCK:$TICKET:atlassian-config"
test -n "$CONFLUENCE_SPACE_KEY" || echo "BLOCK:$TICKET:confluence-space"
test -n "$(git remote get-url origin 2>/dev/null)" || echo "BLOCK:$TICKET:no-git-remote"
```

Any blocker → defer ticket to sequential mode after parallel batch. Entire batch blocked → halt.

### STEP 3 — Pre-create worktrees (sync)

```bash
SHORT_DESC=$(echo "$SUMMARY" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9]/-/g' | sed 's/--*/-/g' | sed 's/^-//;s/-$//' | cut -c1-40)
BRANCH="feature/${TICKET_KEY}-${SHORT_DESC}"
git fetch origin main:main 2>/dev/null
git worktree add -b "$BRANCH" "../wt-${TICKET_KEY}" main
```

Path: `<repo-parent>/wt-<TICKET_KEY>`. Store in `TICKET_WORKTREES[KEY]=PATH`.

### STEP 4 — Dispatch subagents (ONE message, all concurrent)

One Agent call per ticket in a **single message**, each with `isolation: "worktree"`.

**Per-ticket subagent prompt:**
```
Process Jira ticket $TICKET_KEY end-to-end in worktree $WORKTREE_PATH on branch $BRANCH.

- cd into $WORKTREE_PATH before any commands
- Branch already created — skip branch creation, commit to it directly
- Do NOT switch branches or touch main

SDLC flow (in order):
1. agent-sdlc/skills/jira-context/SKILL.md → fetch $TICKET_KEY
2. agent-sdlc/skills/brainstorm/SKILL.md → docs/$TICKET_KEY/Plan.md
3. agent-sdlc/skills/implement-code/SKILL.md → write code
4. agent-sdlc/skills/parallel-checks/SKILL.md → static checks
5. agent-sdlc/skills/parallel-tests/SKILL.md → unit + API + E2E
6. agent-sdlc/skills/traceability/SKILL.md → coverage matrix
7. agent-sdlc/skills/parallel-audits/SKILL.md → audits
8. agent-sdlc/skills/commit/SKILL.md → commit + push $BRANCH
9. agent-sdlc/skills/pr-review/SKILL.md → pre-merge review
10. Create PR via gh CLI targeting main
11. agent-sdlc/skills/parallel-docs/SKILL.md → Confluence + Jira comment

Return when PR created and Confluence page published:
{
  "ticket": "$TICKET_KEY",
  "branch": "$BRANCH",
  "pr_url": "...",
  "confluence_url": "...",
  "wall_clock_seconds": N,
  "status": "success|failed|blocked",
  "failure_step": "...",
  "failure_message": "..."
}
```

### STEP 5 — Aggregate batch results

```json
{
  "batch": 1,
  "wall_clock_seconds": 2417,
  "tickets": [
    {"key":"ICSCP-15","pr_url":"...","status":"success"},
    {"key":"ICSCP-17","pr_url":"","status":"failed","failure_step":"parallel-tests","failure_message":"E2E: dev server unreachable"}
  ],
  "success_count": 2,
  "failed_count": 1
}
```

### STEP 6 — Cleanup

```bash
git worktree remove "../wt-${TICKET_KEY}" --force  # successful tickets only
```

Failed tickets: keep worktree for investigation.

### STEP 7 — Loop next batch

More batches → return to STEP 3. Repeat until done or hard halt.

---

## Concurrency cap

`MAX_CONCURRENCY = min(8, cpu_cores - 2)`. Batch > cap → split into sub-batches of cap size, run sequentially.

---

## Isolation rules

| Resource | Isolation |
|---|---|
| Git branch | `feature/$TICKET_KEY-<slug>` |
| Working dir | `<repo-parent>/wt-<KEY>/` |
| Docs | `docs/$TICKET_KEY/` |
| Test reports | `docs/$TICKET_KEY/parallel-*-summary.json` |
| Confluence | one page per ticket |
| PR | one PR per ticket |

Jira/Confluence rate limits → subagents backoff + retry on 429. Git push concurrency → safe (server-side sequential).

---

## Failure handling

| Situation | Action |
|---|---|
| Dep cycle in STEP 1 | Halt, surface cycle |
| All tickets blocked in STEP 2 | Halt |
| One subagent fails | Others keep running; re-dispatch failed ticket sequentially |
| Subagent > 90 min | Flag timeout in batch summary |
| `git push` auth failure | Subagent retries; if persistent, halt that ticket |
| Worktree create fails | Mark `status: blocked`, surface to user |

---

## Final output

`docs/parallel-multi-ticket-report.md` + structured JSON:

```json
{
  "run_id": "uuid",
  "total_wall_clock_seconds": 4127,
  "batches": [...],
  "tickets_total": 12,
  "tickets_success": 11,
  "tickets_failed": 1,
  "summary": "11 PRs opened, 1 failed (ICSCP-17 at parallel-tests)"
}
```
