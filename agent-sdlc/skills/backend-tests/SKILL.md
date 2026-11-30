---
name: backend-tests
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Run pytest unit and integration tests for a Jira ticket's backend artifacts. Invoked by jira-story-executor STEP 6 or directly. Triggers on \"run the backend tests for PCAT-8\", \"test the backend / FastAPI services\", \"do the Python/backend tests pass for this ticket?\"."
---

# backend-tests

Run pytest unit and integration tests for backend artifacts of a Jira ticket.

**Invoked by:** `jira-story-executor` STEP 6, or directly by the user.

## When this runs — user phrasing

| User says… | Action |
|------------|--------|
| "run the backend tests for PCAT-8" | invoke this skill scoped to that ticket |
| "test the backend / FastAPI services" | run pytest unit + integration here |
| "do the Python/backend tests pass for this ticket?" | run this skill and report results |

---

## Input

Requires:
- `TICKET_KEY`, `STORY_ID`
- `CODE_ARTIFACTS[]`, `LINKED_REQUIREMENTS[]` — from ticket context

---

## STEP 1 — Identify backend artifacts

Check `CODE_ARTIFACTS[]`. Any path outside `frontend/` requires pytest coverage.

If no backend artifacts exist, skip to STEP 4 and return `BACKEND_SKIPPED=true`.

---

## STEP 2 — Determine required test types

From `LINKED_REQUIREMENTS[]` and issue type:

| Story type | Required tests |
| ---------- | -------------- |
| UI / frontend feature | Skip — no backend tests needed |
| API / backend action | pytest unit + pytest integration |
| Audit / compliance | pytest unit + pytest integration |
| Immutability / guard | pytest unit |
| Full acceptance (all ACs) | All types |

---

## STEP 3 — Check and create missing tests

```bash
find backend/tests -name "test_*.py" 2>/dev/null | xargs grep -l "$STORY_ID" 2>/dev/null
```

If tests for this story are missing, invoke `pytest-unit-tests` skill for relevant modules.

---

## STEP 4 — Run pytest

```bash
cd backend && python -m pytest tests/ -v --tb=short 2>&1 | tee /tmp/pytest_results.txt
PYTEST_EXIT=$?
PASSED=$(grep -E " passed" /tmp/pytest_results.txt | tail -1)
FAILED=$(grep -E " failed" /tmp/pytest_results.txt | tail -1)
```

Fix any failures. Re-run until all pass or after 2 attempts stop and report.

---

## STEP 5 — Save report

```bash
mkdir -p docs/$TICKET_KEY
```

Write `docs/$TICKET_KEY/backend-test-report.md`:

```markdown
# Backend Test Report: $TICKET_KEY

**Date:** [date]
**Story:** $STORY_ID
**Tool:** pytest

## Summary

| Total | Passed | Failed | Skipped |
| ----- | ------ | ------ | ------- |
| [N]   | [N]    | [N]    | [N]     |

## Test Results

| Test | TC | Status | Notes |
| ---- | -- | ------ | ----- |
| test_TC_001_... | TC-001 | ✅ PASS | — |
| test_TC_002_... | TC-002 | ❌ FAIL | [reason] |

## Coverage

Modules tested:
- [list of backend files covered]
```

---

## STEP 6 — Gate and return

**If failures that cannot be fixed:**

Return failure summary to caller — caller posts to Jira and stops.

**If all pass (or skipped):**

Return:
```
Backend tests : $PASSED ✅  (or SKIPPED — no backend artifacts)
Report        : docs/$TICKET_KEY/backend-test-report.md
```

---

## Next Step

Backend tests passing. Suggest to the user:

> **Step 9 of 12 →** Run `/traceability` to verify every AC, requirement, and test case is covered — posts matrix to Jira and saves `docs/$TICKET_KEY/traceability-report.md`.
