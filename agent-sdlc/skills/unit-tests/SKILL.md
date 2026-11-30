---
name: unit-tests
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Write and run unit tests (Vitest frontend / pytest backend) for a Jira ticket, with mandatory TC/AC IDs embedded in every test name. Invoked by jira-story-executor STEP 4 or directly. Triggers on \"run the unit tests for PCAT-8\", \"write Vitest unit tests for this component\", \"do the unit tests pass?\"."
---

# unit-tests

Write and run unit tests for a Jira ticket implementation.

**Invoked by:** `jira-story-executor` STEP 4, or directly by the user.

## When this runs — user phrasing

| User says… | Action |
|------------|--------|
| "run the unit tests for PCAT-8" | invoke this skill scoped to that ticket |
| "write Vitest unit tests for this component" | author and run frontend unit specs |
| "do the unit tests pass?" | run this skill and report results |

---

## Input

Requires:
- `TICKET_KEY` — e.g. `CAT-8`
- `ACCEPTANCE_CRITERIA[]`, `TEST_CASES[]` — from ticket context
- Files already written by `implement-code` skill

---

## STEP 1 — Write tests

Write unit tests for all new functions, hooks, and components.

**TRACEABILITY RULE (MANDATORY):** Every test name must embed TC and AC IDs:

- TypeScript/Vitest: `it('[TC-001] Queue loads with required columns', () => { ... })`
- Python/pytest: `def test_TC_003_inactive_member_triage(): ...`

**Frontend** — write Vitest tests for:
- All new components (render, interaction, edge cases)
- All new hooks and domain functions
- API layer mocks

**Backend** — write pytest tests for:
- All new service functions
- All new repository functions
- API endpoint request/response contracts

If `pytest-unit-tests` skill is available and backend Python files were modified, invoke it via the Skill tool (`skill: "pytest-unit-tests"`).

---

## STEP 2 — Run tests and gate

### Frontend

```bash
cd frontend && npx vitest run --reporter=verbose 2>&1 | tee ../unit-test-results.txt
UNIT_EXIT=${PIPESTATUS[0]}
PASSED=$(grep -E "✓|pass" unit-test-results.txt | wc -l | tr -d ' ')
FAILED=$(grep -E "✗|fail|×" unit-test-results.txt | wc -l | tr -d ' ')
TOTAL=$((PASSED + FAILED))
```

### Backend

```bash
cd backend && python -m pytest tests/ -v --tb=short 2>&1 | tee /tmp/pytest_results.txt
```

---

## STEP 3 — Save report

```bash
mkdir -p docs/$TICKET_KEY
```

Write `docs/$TICKET_KEY/unit-test-report.md`:

```markdown
# Unit Test Report: $TICKET_KEY

**Date:** [date]
**Story:** $STORY_ID

## Summary

| Suite | Total | Passed | Failed |
| ----- | ----- | ------ | ------ |
| Frontend (Vitest) | [N] | [N] | [N] |
| Backend (pytest) | [N] | [N] | [N] |

## Frontend Tests

| Test | TC | AC | Status |
| ---- | -- | -- | ------ |
| [TC-001] ... | TC-001 | AC-001 | ✅ PASS |

## Backend Tests

| Test | TC | Status |
| ---- | -- | ------ |
| test_TC_003_... | TC-003 | ✅ PASS |

## Failures

[list any failures with error messages]
```

---

## STEP 4 — Gate on results

**If any tests fail:**

- Show the failure output
- Fix the failing tests
- Re-run until all pass
- If a test cannot be fixed after 2 attempts, report it and STOP — do not proceed to E2E

**If all tests pass:**

Return to caller with:

```
Unit tests : $PASSED / $TOTAL passed ✅
Report     : docs/$TICKET_KEY/unit-test-report.md
```

---

## Next Step

Unit tests passing. Suggest to the user:

> **Step 7 of 12 →** Run `/e2e-tests` to write and run Playwright browser tests, saving `docs/$TICKET_KEY/e2e-report.md`.
