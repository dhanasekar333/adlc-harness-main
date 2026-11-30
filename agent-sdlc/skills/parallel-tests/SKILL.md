---
name: parallel-tests
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Use when the SDLC testing phase needs to run all test tiers concurrently instead of sequentially. Triggered by the testing step of `jira-story-executor` (replaces sequential STEP 4 / STEP 5 / STEP 6), or by requests like \"run all tests in parallel\", \"run unit + api + playwright together\", \"parallelize the test suite\", \"speed up testing\". Dispatches one subagent per tier — unit (Vitest + pytest), API (Jest + supertest), E2E (Playwright) — in a single message so they execute concurrently, then aggregates results into a single pass/fail summary. Generic across projects; each subagent reads its own tier skill (`unit-tests`, `api-tests`, `e2e-tests` / `playwright-tests`) so per-tier rules and traceability stay unchanged."
---

# Parallel Tests — Concurrent Tier Orchestration

## Purpose

Run all test tiers at once instead of one-after-another. Three independent tiers run as parallel subagents in a single Agent batch:

| Tier | Subagent reads | Output |
|---|---|---|
| **Unit** (Vitest frontend + pytest backend) | `skills/unit-tests/SKILL.md` | `docs/$TICKET_KEY/unit-test-report.md` |
| **API** (Jest + supertest) | `skills/api-tests/SKILL.md` | `docs/$TICKET_KEY/api-test-report.md` |
| **E2E** (Playwright) | `skills/e2e-tests/SKILL.md` | `docs/$TICKET_KEY/e2e-report.md` |

Wall-clock = slowest single tier, not the sum. A 4 min unit + 6 min API + 8 min E2E run completes in ~8 min instead of ~18 min.

## When to invoke

- From `jira-story-executor` testing step (replaces the sequential STEP 4 → STEP 5 → STEP 6 chain).
- Directly by the user: `/parallel-tests $TICKET_KEY` or "run all tests in parallel for ICSCP-10".
- Skip if any tier has known environmental blockers (e.g., Supabase not provisioned → backend tier will hang). Detect blockers first; fall back to sequential only on confirmed blockers.

## Required inputs

- `TICKET_KEY` — e.g. `ICSCP-10`
- `TASK_FILES` — paths touched by this ticket (from `git diff main...HEAD --name-only`)
- `ACCEPTANCE_CRITERIA[]` — from `docs/$TICKET_KEY/tasks.md`

If any input missing, fall back to sequential mode and report why.

---

## Process

### STEP 1 — Detect blockers (sync, fast)

Before dispatching, scan for known blockers. ~30s budget:

```bash
# E2E blocker: is the dev server / preview URL reachable?
curl -fsS --max-time 5 "${PREVIEW_URL:-http://localhost:3000}/api/health" >/dev/null 2>&1 || echo "BLOCK:E2E:no-server"

# API blocker: is the backend running?
curl -fsS --max-time 5 "${API_URL:-http://localhost:8000}/health" >/dev/null 2>&1 || echo "BLOCK:API:no-server"

# Unit blocker: do test deps exist?
test -d frontend/node_modules && test -d backend/.venv || echo "BLOCK:UNIT:deps-missing"
```

If a tier is blocked, mark it `SKIPPED: <reason>` and dispatch only the unblocked tiers. Never let one blocker stall the others.

### STEP 2 — Dispatch three subagents in parallel

Issue all three Agent tool calls in **one single message** so they execute concurrently. Each agent receives the same `TICKET_KEY` + `TASK_FILES` + `ACCEPTANCE_CRITERIA`, and a directive to read its own skill.

**Agent 1 — Unit tier:**
```
Run the unit-test tier for $TICKET_KEY.

1. Read agent-sdlc/skills/unit-tests/SKILL.md completely and follow it.
2. Files in scope: $TASK_FILES
3. Acceptance criteria: $ACCEPTANCE_CRITERIA
4. Write Vitest specs (frontend) + pytest specs (backend) with TC/AC traceability IDs.
5. Run both suites, fix what you can, return a pass/fail summary.
6. Save docs/$TICKET_KEY/unit-test-report.md.

Return ONLY: {"tier":"unit","passed":N,"failed":N,"skipped":N,"report_path":"..."}
```

**Agent 2 — API tier:**
```
Run the API-test tier for $TICKET_KEY.

1. Read agent-sdlc/skills/api-tests/SKILL.md completely and follow it.
2. Files in scope: $TASK_FILES
3. Acceptance criteria: $ACCEPTANCE_CRITERIA
4. Write Jest + supertest specs for every new/changed REST endpoint with TC/AC traceability IDs.
5. Run the suite, fix what you can, return a pass/fail summary.
6. Save docs/$TICKET_KEY/api-test-report.md.

Return ONLY: {"tier":"api","passed":N,"failed":N,"skipped":N,"report_path":"..."}
```

**Agent 3 — E2E tier:**
```
Run the E2E (Playwright) tier for $TICKET_KEY.

1. Read agent-sdlc/skills/e2e-tests/SKILL.md completely and follow it.
2. Files in scope: $TASK_FILES
3. Acceptance criteria: $ACCEPTANCE_CRITERIA
4. Write Playwright specs covering each AC visible behavior.
5. Run the suite against $PREVIEW_URL (fallback: http://localhost:3000), commit screenshots, return a pass/fail summary.
6. Save docs/$TICKET_KEY/e2e-report.md.

Return ONLY: {"tier":"e2e","passed":N,"failed":N,"skipped":N,"report_path":"..."}
```

Each agent is fully self-contained — they read their own skill, follow its rules, return structured output. No cross-agent coordination needed because the tiers are isolated by directory + tooling (see isolation rules below).

### STEP 3 — Aggregate results

After all three agents return (or after `isolation: worktree` cleanup if used), build the summary:

```json
{
  "ticket": "$TICKET_KEY",
  "wall_clock_seconds": 482,
  "tiers": {
    "unit": {"passed": 66, "failed": 0, "skipped": 0, "report": "docs/$TICKET_KEY/unit-test-report.md"},
    "api":  {"passed": 12, "failed": 0, "skipped": 0, "report": "docs/$TICKET_KEY/api-test-report.md"},
    "e2e":  {"passed":  8, "failed": 0, "skipped": 0, "report": "docs/$TICKET_KEY/e2e-report.md"}
  },
  "all_passed": true
}
```

### STEP 4 — Set gate flags

Map tier results to the executor's gate flags so STEP 8 (PR gate) works unchanged:

| Flag | Source tier | Set true when |
|---|---|---|
| `UNIT_TESTS_PASSED` | unit | `failed === 0 && skipped === 0` |
| `PLAYWRIGHT_PASSED` | e2e | `failed === 0 && skipped === 0` |
| `API_TESTS_PASSED` (new) | api | `failed === 0 && skipped === 0` |

If a tier was `SKIPPED` due to STEP 1 blocker, leave its flag `false` and surface the blocker in the report. PR gate in the executor must read all three flags.

---

## Isolation rules (parallel-safe)

The tiers write only into disjoint output paths and touch disjoint test roots. Enforce these so parallel execution never collides:

| Tier | Test root | Output dir | Owns |
|---|---|---|---|
| Unit | `frontend/src/**/*.test.{ts,tsx}` · `backend/**/test_*.py` | `docs/$TICKET_KEY/unit-test-report.md` | Vitest config + pytest config |
| API | `frontend/api_tests/specs/**/*.api.test.{ts,js}` + `frontend/api_tests/jest.config.js` | `docs/$TICKET_KEY/api-test-report.md` | `frontend/api_tests/jest.config.js` |
| E2E | `frontend/playwright_tests/e2e/**/*.spec.ts` + `frontend/playwright_tests/playwright.config.ts` | `docs/$TICKET_KEY/e2e-report.md` + `frontend/playwright_tests/screenshots/` | `playwright.config.ts` |

**Working directory for the API + E2E tiers is `frontend/`** — run them with `cd frontend && npm run test:api` / `cd frontend && npm run test:e2e`. All three test infra dirs (`api_tests/`, `playwright_tests/`, Vitest's `src/`) live under `frontend/`, never at the git repo root. Never let one tier's config sweep up another tier's specs: the Jest config stays in `frontend/api_tests/`, never at the `frontend/` root or the git repo root (it would grab Vitest's `src/**/*.test.ts`). That isolation rule is the load-bearing piece.

If parallel agents must edit the same file (rare — e.g., `package.json` for new deps), use `isolation: "worktree"` per Agent call so each agent works on its own copy. The worktree is auto-cleaned on success.

---

## Failure handling

| Situation | Action |
|---|---|
| One tier fails, others pass | Report per-tier; let executor decide (default: fix the failing tier, re-run only that tier) |
| All tiers pass | Set all flags `true`; executor proceeds to STEP 7 (traceability) |
| Two tiers fail with same root cause (e.g., shared dep missing) | Stop; surface the shared cause; do not double-fix |
| Subagent returns malformed JSON | Re-prompt once; if still malformed, treat as `failed: -1` and surface in report |
| Wall clock > 30 min for any tier | Send a no-op interrupt (agent finishes its current test); flag timeout in report |

---

## Outputs

Per tier: a structured JSON return + a markdown report at the agreed path.
Aggregate: the JSON shape above, written to `docs/$TICKET_KEY/parallel-test-summary.json` and embedded in the executor's handoff.

The traceability skill (STEP 7) reads the three reports unchanged — same as sequential mode. No format changes propagate downstream.

---

## Common Mistakes

| Mistake | Fix |
|---|---|
| Dispatching agents sequentially across multiple messages | Issue all Agent calls in **one** message so they run concurrently |
| Sharing a worktree across tiers | Use `isolation: "worktree"` per agent, or rely on disjoint test roots |
| One agent's Jest config sweeping up another tier's specs | Enforce the isolation table above; configs live in tier-specific subdirs |
| Re-running all three when only one fails | Re-dispatch only the failing tier; aggregate the new result into the existing summary |
| Treating a skipped tier as passed | Skip ≠ pass; PR gate stays `false`; surface the blocker |
| Aggregating results before all three agents return | Wait for the full Agent batch; partial aggregation causes race in flag state |

---

## Quick Reference

```
Invoke: from jira-story-executor (replaces sequential STEP 4-6)
        or /parallel-tests $TICKET_KEY

Dispatch (single message, three Agent calls):
  Agent 1 → reads skills/unit-tests/SKILL.md     → unit-test-report.md
  Agent 2 → reads skills/api-tests/SKILL.md      → api-test-report.md
  Agent 3 → reads skills/e2e-tests/SKILL.md      → e2e-report.md

Aggregate → parallel-test-summary.json + gate flags
Traceability (STEP 7) reads reports unchanged
```